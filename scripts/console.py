#!/usr/bin/env python3
"""Yara Console: a local, read-only dashboard over the Yara activity log.

    python3 scripts/console.py             # serve http://127.0.0.1:4747
    python3 scripts/console.py --port 5000
    python3 scripts/console.py --status    # is logging on? how much is logged?
    python3 scripts/console.py --enable    # opt in: create $YARA_HOME/events/

Binds to 127.0.0.1 only, answers GET only, and rejects any Host header that isn't localhost
(blocks DNS-rebinding). Standard library only; no network calls, no telemetry.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yara_log  # noqa: E402

PAGE = Path(__file__).resolve().parent.parent / "console" / "index.html"
TOKEN_KEYS = yara_log.TOKEN_KEYS
RUNNING = ("Stop", "SessionEnd")  # events that carry a running token total


def load_events() -> list[dict]:
    out = []
    d = yara_log.events_dir()
    for f in sorted(d.glob("*.jsonl")) if d.is_dir() else []:
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict) and isinstance(rec.get("ts"), str):
                out.append(rec)
    out.sort(key=lambda r: r["ts"])
    return out


def _add(dst: dict, src: dict, sign: int = 1) -> None:
    for model, t in (src or {}).items():
        b = dst.setdefault(model, {k: 0 for k in TOKEN_KEYS})
        for k in TOKEN_KEYS:
            b[k] += sign * int((t or {}).get(k, 0) or 0)


def _fresh(t: dict) -> int:
    """Tokens that cost full price: input + output + cache writes (cache reads shown apart)."""
    return sum(m["input_tokens"] + m["output_tokens"] + m["cache_creation_input_tokens"] for m in t.values())


def _reads(t: dict) -> int:
    return sum(m["cache_read_input_tokens"] for m in t.values())


def summarize(events: list[dict], days: int, now: dt.datetime | None = None) -> dict:
    now = now or dt.datetime.now(dt.timezone.utc)
    since = (now - dt.timedelta(days=days)).isoformat(timespec="seconds")

    # Stop and SessionEnd records carry a running total per session; turn them into deltas.
    last_total: dict[str, dict] = {}
    for r in events:
        if r.get("event") in RUNNING and isinstance(r.get("tokens"), dict):
            prev = last_total.get(r.get("session"), {})
            delta: dict = {}
            _add(delta, r["tokens"])
            _add(delta, prev, -1)
            r["_delta"] = {m: {k: max(v, 0) for k, v in t.items()} for m, t in delta.items()}
            # Keep the highest total seen per key, so an out-of-order or lower total can't cause recounting.
            high = {m: dict(t) for m, t in prev.items()}
            for m, t in r["tokens"].items():
                b = high.setdefault(m, {k: 0 for k in TOKEN_KEYS})
                for k in TOKEN_KEYS:
                    b[k] = max(b[k], int((t or {}).get(k, 0) or 0))
            last_total[r.get("session")] = high

    rng = [r for r in events if r["ts"] >= since]
    sessions, models = set(), {}
    by_agent = defaultdict(lambda: {"runs": 0, "tokens": {}})
    by_tool = defaultdict(lambda: {"calls": 0, "ms": 0, "timed": 0})
    by_project = defaultdict(lambda: {"sessions": set(), "tools": 0, "tokens": {}})
    by_day = defaultdict(lambda: {"sessions": set(), "tools": 0, "tokens": {}})

    for r in rng:
        s, proj, day = r.get("session"), r.get("project") or "(unknown)", r["ts"][:10]
        if s:
            sessions.add(s)
            by_project[proj]["sessions"].add(s)
            by_day[day]["sessions"].add(s)
        ev = r.get("event")
        toks = r.get("_delta") if ev in RUNNING else r.get("tokens") if ev == "SubagentStop" else None
        if toks:
            agent = r.get("agent") or "main session"
            _add(models, toks)
            _add(by_agent[agent]["tokens"], toks)
            _add(by_project[proj]["tokens"], toks)
            _add(by_day[day]["tokens"], toks)
        if ev == "SubagentStop":
            by_agent[r.get("agent") or "(unnamed)"]["runs"] += 1
        if ev == "PostToolUse" and r.get("tool"):
            t = by_tool[r["tool"]]
            t["calls"] += 1
            by_project[proj]["tools"] += 1
            by_day[day]["tools"] += 1
            if isinstance(r.get("duration_ms"), int):
                t["ms"] += r["duration_ms"]
                t["timed"] += 1

    return {
        "days": days,
        "enabled": yara_log.events_dir().is_dir(),
        "totals": {
            "sessions": len(sessions),
            "tool_calls": sum(t["calls"] for t in by_tool.values()),
            "agent_runs": sum(a["runs"] for a in by_agent.values()),
            "tokens": _fresh(models),
            "cache_reads": _reads(models),
        },
        "models": sorted(({"model": m, "tokens": _fresh({m: t}), "cache_reads": t["cache_read_input_tokens"],
                           "output": t["output_tokens"]} for m, t in models.items()), key=lambda x: -x["tokens"]),
        "agents": sorted(({"agent": a, "runs": v["runs"], "tokens": _fresh(v["tokens"]),
                           "cache_reads": _reads(v["tokens"])} for a, v in by_agent.items()), key=lambda x: -x["tokens"]),
        "tools": sorted(({"tool": k, "calls": v["calls"],
                          "avg_ms": round(v["ms"] / v["timed"]) if v["timed"] else None} for k, v in by_tool.items()),
                        key=lambda x: -x["calls"]),
        "projects": sorted(({"project": k, "sessions": len(v["sessions"]), "tool_calls": v["tools"],
                             "tokens": _fresh(v["tokens"])} for k, v in by_project.items()), key=lambda x: -x["tokens"]),
        "daily": [{"day": k, "sessions": len(v["sessions"]), "tool_calls": v["tools"], "tokens": _fresh(v["tokens"])}
                  for k, v in sorted(by_day.items())],
        "recent": [{k: v for k, v in r.items() if not k.startswith("_") and k != "tokens"}
                   | ({"tokens": _fresh(r["_delta"] if r.get("event") in RUNNING else r["tokens"])} if r.get("tokens") else {})
                   for r in rng[-60:]][::-1],
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "YaraConsole"

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        if host not in ("127.0.0.1", "localhost"):
            return self._send(403, b"forbidden host", "text/plain")
        url = urlparse(self.path)
        if url.path == "/":
            return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        if url.path == "/api/summary":
            try:
                days = max(1, min(int(parse_qs(url.query).get("days", ["7"])[0]), yara_log.RETENTION_DAYS))
            except ValueError:
                days = 7
            body = json.dumps(summarize(load_events(), days)).encode()
            return self._send(200, body, "application/json")
        self._send(404, b"not found", "text/plain")

    def log_message(self, *args) -> None:  # keep the terminal quiet
        pass


def status() -> str:
    d = yara_log.events_dir()
    if not d.is_dir():
        return f"Logging is OFF (no {d}). Opt in with: python3 {Path(__file__).name} --enable"
    files = sorted(d.glob("*.jsonl"))
    n = sum(1 for f in files for _ in open(f, encoding="utf-8"))
    last = files[-1].stem if files else "none yet"
    return f"Logging is ON: {d} ({len(files)} day files, {n} events, latest {last}, kept {yara_log.RETENTION_DAYS} days)"


def main() -> int:
    ap = argparse.ArgumentParser(description="Yara Console (local only)")
    ap.add_argument("--port", type=int, default=4747)
    ap.add_argument("--status", action="store_true", help="show whether logging is on and exit")
    ap.add_argument("--enable", action="store_true", help="opt in: create the events folder and exit")
    a = ap.parse_args()
    if a.enable:
        yara_log.events_dir().mkdir(parents=True, exist_ok=True)
        print(status())
        return 0
    if a.status:
        print(status())
        return 0
    yara_log.prune()
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    except OSError as e:
        print(f"Can't start on port {a.port} ({e.strerror}). Try: --port {a.port + 1}", file=sys.stderr)
        return 1
    print(f"Yara Console: http://127.0.0.1:{a.port}  (Ctrl+C to stop)")
    print(status())
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
