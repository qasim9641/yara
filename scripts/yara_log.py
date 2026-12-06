#!/usr/bin/env python3
"""Yara activity log: a Claude Code hook that records METADATA ONLY.

Opt-in: does nothing unless "$YARA_HOME/events/" exists (default ~/.yara/events).
`/yara:console` asks the user before creating it. To stop logging, delete that folder.

Privacy rule: every field written is picked from an explicit allowlist below. Prompts, tool
inputs, tool outputs, file paths and message text are never written. Token counts are read
as numbers from transcripts; nothing else in a transcript is kept.

Writes one JSON line per event to events/YYYY-MM-DD.jsonl (UTC). Always exits 0, so a
logging problem can never block a tool call or a session.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path

RETENTION_DAYS = 30
TOKEN_KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
AGENT_TOOLS = {"Agent", "Task"}
RECENT_IDS = 50  # message ids remembered for de-duplication


def yara_home() -> Path:
    return Path(os.environ.get("YARA_HOME") or Path.home() / ".yara")


def events_dir() -> Path:
    return yara_home() / "events"


def _num(v) -> int | None:
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return None
    try:
        return int(v)
    except (OverflowError, ValueError):  # inf / nan
        return None


def _name(v, limit: int = 120) -> str | None:
    """Short identifier strings only (tool/agent/model names). Never free text."""
    if not isinstance(v, str) or not v or len(v) > limit or "\n" in v:
        return None
    return v


def read_usage(path: str | None, state: dict | None = None) -> dict:
    """Sum token usage per model from a transcript JSONL, reading numbers only.

    Claude Code may write one assistant message as several lines that share a message id and
    usage, so consecutive repeats of the same id are counted once. With `state`, scanning
    resumes from the saved byte offset and totals accumulate.
    """
    state = state if isinstance(state, dict) else {}
    if not isinstance(state.get("models"), dict):
        state["models"] = {}
    totals: dict = state["models"]
    if not path or not os.path.isfile(path):
        return state
    offset = _num(state.get("offset")) or 0
    if offset > os.path.getsize(path):  # file was replaced; start over
        offset, totals = 0, {}
        state["models"] = totals
    recent = [i for i in state.get("recent_ids", []) if isinstance(i, str)][-RECENT_IDS:]
    with open(path, "rb") as f:
        f.seek(offset)
        for raw in f:
            if not raw.endswith(b"\n"):
                break  # partial line still being written; read it next time
            offset += len(raw)
            if b'"usage"' not in raw:
                continue
            try:
                msg = json.loads(raw).get("message")
            except (ValueError, AttributeError):
                continue
            if not isinstance(msg, dict) or not isinstance(msg.get("usage"), dict):
                continue
            mid = msg.get("id") if isinstance(msg.get("id"), str) else None
            if mid:
                if mid in recent:
                    continue
                recent = (recent + [mid])[-RECENT_IDS:]
            model = _name(msg.get("model")) or "unknown"
            bucket = totals.setdefault(model, {k: 0 for k in TOKEN_KEYS})
            for k in TOKEN_KEYS:
                bucket[k] += _num(msg["usage"].get(k)) or 0
    state["offset"], state["recent_ids"] = offset, recent
    return state


def _state_file(session: str) -> Path:
    safe = "".join(c for c in session if c.isalnum() or c in "-_")[:80] or "unknown"
    return events_dir() / ".state" / f"{safe}.json"


def _save_state(sf: Path, state: dict) -> None:
    sf.parent.mkdir(parents=True, exist_ok=True)
    tmp = sf.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(state))
    os.replace(tmp, sf)  # atomic: a cancelled hook can't leave half a file


def build_record(p: dict) -> dict | None:
    """Map a hook payload to a metadata-only record. Returns None for events we don't log."""
    event = p.get("hook_event_name")
    rec = {
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "event": event,
        "session": _name(p.get("session_id")),
        "project": _name(Path(p["cwd"]).name) if isinstance(p.get("cwd"), str) else None,
        "agent": _name(p.get("agent_type")),
    }
    if event == "SessionStart":
        rec["source"] = _name(p.get("source"))
        rec["model"] = _name(p.get("model"))
        tx = p.get("transcript_path")
        sf = _state_file(rec["session"] or "unknown")
        if rec["source"] != "startup" and not sf.exists() and isinstance(tx, str) and os.path.isfile(tx):
            # Resumed or forked: the transcript already holds earlier turns' tokens. Count from here.
            _save_state(sf, {"offset": os.path.getsize(tx), "models": {}, "recent_ids": []})
    elif event == "PostToolUse":
        tool = _name(p.get("tool_name"))
        rec["tool"] = tool
        rec["duration_ms"] = _num(p.get("duration_ms"))
        rec["mcp_server"] = _name(p.get("mcp_server"))
        if tool in AGENT_TOOLS:
            ti = p.get("tool_input") if isinstance(p.get("tool_input"), dict) else {}
            tr = p.get("tool_response") if isinstance(p.get("tool_response"), dict) else {}
            rec["subagent"] = _name(ti.get("subagent_type"))
            rec["subagent_ms"] = _num(tr.get("totalDurationMs"))
    elif event == "SubagentStop":
        rec["tokens"] = read_usage(p.get("agent_transcript_path"))["models"]
    elif event in ("Stop", "SessionEnd"):
        # Running token total for the main thread of this session. SessionEnd repeats the count
        # because scripted `claude -p` runs exit right after the last turn and cancel the Stop hook.
        if event == "SessionEnd":
            rec["reason"] = _name(p.get("reason"))
        sf = _state_file(rec["session"] or "unknown")
        try:
            state = json.loads(sf.read_text())
        except (OSError, ValueError):
            state = {}
        state = read_usage(p.get("transcript_path"), state)
        _save_state(sf, state)
        rec["tokens"] = state["models"]
    else:
        return None
    return {k: v for k, v in rec.items() if v not in (None, {}, "")}


def prune(days: int = RETENTION_DAYS) -> int:
    """Delete daily files (and session state) older than `days`. Returns files removed."""
    d = events_dir()
    if not d.is_dir():
        return 0
    cutoff = dt.date.today() - dt.timedelta(days=days)
    removed = 0
    for f in d.glob("*.jsonl"):
        try:
            if dt.date.fromisoformat(f.stem) < cutoff:
                f.unlink()
                removed += 1
        except ValueError:
            continue
    for f in (d / ".state").glob("*.json"):
        try:
            if dt.date.fromtimestamp(f.stat().st_mtime) < cutoff:
                f.unlink()
        except OSError:
            continue
    return removed


def main() -> int:
    d = events_dir()
    if not d.is_dir():
        return 0  # not opted in
    try:
        payload = json.load(sys.stdin)
        rec = build_record(payload) if isinstance(payload, dict) else None
        if rec is None:
            return 0
        day = rec["ts"][:10]
        with open(d / f"{day}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, separators=(",", ":")) + "\n")
        if rec["event"] == "SessionStart":
            prune()
    except Exception as e:  # never block Claude Code
        print(f"yara-log: {type(e).__name__}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
