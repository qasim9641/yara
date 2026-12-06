"""Tests for the Yara activity log and Console. Standard library only:

    python3 -m unittest discover -s tests
"""
from __future__ import annotations

import datetime as dt
import http.client
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGGER = ROOT / "scripts" / "yara_log.py"
sys.path.insert(0, str(ROOT / "scripts"))
import console  # noqa: E402
import yara_log  # noqa: E402

SECRET = "SECRET-7f3a-do-not-log"


def run_hook(home: Path, payload: dict) -> subprocess.CompletedProcess:
    env = {**os.environ, "YARA_HOME": str(home)}
    return subprocess.run([sys.executable, str(LOGGER)], input=json.dumps(payload),
                          text=True, capture_output=True, env=env, timeout=30)


def write_transcript(path: Path, messages: list[tuple[str, str, dict]]) -> None:
    """messages: (message id, model, usage). Each written twice, like a multi-block message."""
    with open(path, "a") as f:
        for mid, model, usage in messages:
            line = {"type": "assistant", "message": {"id": mid, "model": model, "usage": usage,
                                                     "content": [{"type": "text", "text": SECRET}]}}
            f.write(json.dumps(line) + "\n")
            f.write(json.dumps(line) + "\n")


def usage(i=0, o=0, cr=0, cc=0) -> dict:
    return {"input_tokens": i, "output_tokens": o, "cache_read_input_tokens": cr, "cache_creation_input_tokens": cc}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "yara-home"
        self.home.mkdir()
        self.events = self.home / "events"
        self._old = os.environ.get("YARA_HOME")
        os.environ["YARA_HOME"] = str(self.home)

    def tearDown(self):
        if self._old is None:
            os.environ.pop("YARA_HOME", None)
        else:
            os.environ["YARA_HOME"] = self._old
        self.tmp.cleanup()

    def all_logged_text(self) -> str:
        return "".join(p.read_text() for p in self.events.rglob("*") if p.is_file())

    def records(self) -> list[dict]:
        return [json.loads(l) for f in sorted(self.events.glob("*.jsonl")) for l in f.read_text().splitlines()]


class OptIn(Base):
    def test_does_nothing_without_events_folder(self):
        r = run_hook(self.home, {"hook_event_name": "SessionStart", "session_id": "s1", "cwd": "/tmp/proj"})
        self.assertEqual(r.returncode, 0)
        self.assertFalse(self.events.exists())

    def test_bad_input_never_fails(self):
        self.events.mkdir()
        env = {**os.environ, "YARA_HOME": str(self.home)}
        r = subprocess.run([sys.executable, str(LOGGER)], input="not json", text=True, capture_output=True, env=env)
        self.assertEqual(r.returncode, 0)


class Privacy(Base):
    def test_no_content_reaches_disk(self):
        self.events.mkdir()
        tx = Path(self.tmp.name) / "main.jsonl"
        sub = Path(self.tmp.name) / "agent-1.jsonl"
        write_transcript(tx, [("m1", "claude-x", usage(10, 5, 100, 20))])
        write_transcript(sub, [("a1", "claude-small", usage(3, 2))])
        common = {"session_id": "s1", "cwd": f"/tmp/{SECRET}-dir/proj", "transcript_path": str(tx),
                  "agent_type": "yara:yara", "permission_mode": "default", "prompt_id": SECRET}
        payloads = [
            {"hook_event_name": "SessionStart", "source": "startup", "model": "claude-x", "session_title": SECRET},
            {"hook_event_name": "UserPromptSubmit", "prompt": SECRET},
            {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": SECRET}},
            {"hook_event_name": "PostToolUse", "tool_name": "Bash", "duration_ms": 42,
             "tool_input": {"command": SECRET}, "tool_response": {"stdout": SECRET}},
            {"hook_event_name": "PostToolUse", "tool_name": "Agent", "duration_ms": 900,
             "tool_input": {"subagent_type": "yara:researcher", "prompt": SECRET, "description": SECRET},
             "tool_response": {"totalDurationMs": 900, "content": SECRET}},
            {"hook_event_name": "PostToolUse", "tool_name": SECRET + "\nline2"},
            {"hook_event_name": "SubagentStop", "agent_type": "yara:researcher", "agent_id": "a-1",
             "agent_transcript_path": str(sub), "last_assistant_message": SECRET},
            {"hook_event_name": "Stop", "last_assistant_message": SECRET},
            {"hook_event_name": "SessionEnd", "reason": "other"},
        ]
        for p in payloads:
            self.assertEqual(run_hook(self.home, {**common, **p}).returncode, 0)
        text = self.all_logged_text()
        self.assertTrue(text, "expected something to be logged")
        self.assertNotIn(SECRET, text)
        self.assertNotIn("/tmp", text)  # no paths, only the folder name
        events = [r["event"] for r in self.records()]
        self.assertNotIn("UserPromptSubmit", events)
        self.assertNotIn("PreToolUse", events)
        agent_call = next(r for r in self.records() if r.get("tool") == "Agent")
        self.assertEqual(agent_call["subagent"], "yara:researcher")
        self.assertEqual(agent_call["project"], "proj")

    def test_only_allowlisted_keys(self):
        allowed = {"ts", "event", "session", "project", "agent", "source", "model", "tool", "duration_ms",
                   "mcp_server", "subagent", "subagent_ms", "tokens", "reason"}
        self.events.mkdir()
        run_hook(self.home, {"hook_event_name": "PostToolUse", "tool_name": "Read", "session_id": "s",
                             "extra_field": SECRET, "tool_input": {"file_path": SECRET}})
        for r in self.records():
            self.assertLessEqual(set(r), allowed)


class Tokens(Base):
    def test_dedupes_and_resumes_incrementally(self):
        self.events.mkdir()
        tx = Path(self.tmp.name) / "t.jsonl"
        write_transcript(tx, [("m1", "claude-x", usage(10, 5, 100, 20))])
        run_hook(self.home, {"hook_event_name": "Stop", "session_id": "s1", "transcript_path": str(tx)})
        write_transcript(tx, [("m2", "claude-x", usage(1, 1, 50, 0))])
        run_hook(self.home, {"hook_event_name": "Stop", "session_id": "s1", "transcript_path": str(tx)})
        stops = [r for r in self.records() if r["event"] == "Stop"]
        self.assertEqual(stops[0]["tokens"]["claude-x"], usage(10, 5, 100, 20))
        self.assertEqual(stops[1]["tokens"]["claude-x"], usage(11, 6, 150, 20))  # running total, no double count

    def test_session_end_catches_tokens_when_stop_was_cancelled(self):
        self.events.mkdir()
        tx = Path(self.tmp.name) / "p.jsonl"
        write_transcript(tx, [("m1", "claude-x", usage(10, 5, 100, 20))])
        # claude -p: Stop is cancelled, only SessionEnd runs
        run_hook(self.home, {"hook_event_name": "SessionEnd", "session_id": "s2", "reason": "other",
                             "transcript_path": str(tx)})
        end = self.records()[-1]
        self.assertEqual(end["tokens"]["claude-x"], usage(10, 5, 100, 20))
        self.assertEqual(end["reason"], "other")

    def test_stop_then_session_end_counts_once(self):
        now = dt.datetime(2026, 1, 10, 12, tzinfo=dt.timezone.utc)
        total = {"m": usage(10, 5, 0, 0)}
        ev = [{"ts": "2026-01-10T10:00:00+00:00", "event": "Stop", "session": "s", "tokens": total},
              {"ts": "2026-01-10T10:00:01+00:00", "event": "SessionEnd", "session": "s", "tokens": total}]
        self.assertEqual(console.summarize(ev, 1, now=now)["totals"]["tokens"], 15)

    def test_resume_does_not_recount_earlier_tokens(self):
        self.events.mkdir()
        tx = Path(self.tmp.name) / "r.jsonl"
        write_transcript(tx, [("old", "claude-x", usage(100, 100))])  # copied history
        run_hook(self.home, {"hook_event_name": "SessionStart", "session_id": "r1", "source": "resume",
                             "transcript_path": str(tx)})
        write_transcript(tx, [("new", "claude-x", usage(1, 2))])
        run_hook(self.home, {"hook_event_name": "Stop", "session_id": "r1", "transcript_path": str(tx)})
        self.assertEqual(self.records()[-1]["tokens"]["claude-x"], usage(1, 2))

    def test_non_adjacent_repeats_counted_once(self):
        tx = Path(self.tmp.name) / "n.jsonl"
        lines = [("a", usage(1)), ("b", usage(2)), ("a", usage(1))]
        with open(tx, "w") as f:
            for mid, u in lines:
                f.write(json.dumps({"message": {"id": mid, "model": "m", "usage": u}}) + "\n")
        self.assertEqual(yara_log.read_usage(str(tx))["models"]["m"]["input_tokens"], 3)

    def test_bad_numbers_and_state_never_break_counting(self):
        tx = Path(self.tmp.name) / "b.jsonl"
        tx.write_text('{"message": {"id": "x", "model": "m", "usage": {"input_tokens": 1e999, "output_tokens": 4}}}\n')
        self.assertEqual(yara_log.read_usage(str(tx), [])["models"]["m"]["output_tokens"], 4)
        self.assertEqual(yara_log.read_usage(str(tx), {"models": [], "offset": "x"})["models"]["m"]["output_tokens"], 4)

    def test_lower_total_out_of_order_does_not_recount(self):
        now = dt.datetime(2026, 1, 10, 12, tzinfo=dt.timezone.utc)
        ev = [{"ts": "2026-01-10T10:00:00+00:00", "event": "Stop", "session": "s", "tokens": {"m": usage(10)}},
              {"ts": "2026-01-10T10:00:01+00:00", "event": "Stop", "session": "s", "tokens": {"m": usage(4)}},
              {"ts": "2026-01-10T10:00:02+00:00", "event": "SessionEnd", "session": "s", "tokens": {"m": usage(12)}}]
        self.assertEqual(console.summarize(ev, 1, now=now)["totals"]["tokens"], 12)

    def test_summary_turns_running_totals_into_deltas(self):
        now = dt.datetime(2026, 1, 10, 12, tzinfo=dt.timezone.utc)
        ev = [
            {"ts": "2026-01-10T10:00:00+00:00", "event": "Stop", "session": "s1", "project": "p",
             "tokens": {"m": usage(10, 5, 100, 20)}},
            {"ts": "2026-01-10T11:00:00+00:00", "event": "Stop", "session": "s1", "project": "p",
             "tokens": {"m": usage(11, 6, 150, 20)}},
            {"ts": "2026-01-10T11:30:00+00:00", "event": "SubagentStop", "session": "s1", "project": "p",
             "agent": "yara:researcher", "tokens": {"small": usage(3, 2)}},
            {"ts": "2026-01-10T11:40:00+00:00", "event": "PostToolUse", "session": "s1", "project": "p",
             "tool": "Bash", "duration_ms": 100},
        ]
        s = console.summarize(ev, 1, now=now)
        self.assertEqual(s["totals"]["tokens"], (11 + 6 + 20) + (3 + 2))
        self.assertEqual(s["totals"]["cache_reads"], 150)
        self.assertEqual(s["totals"]["agent_runs"], 1)
        self.assertEqual(s["tools"][0], {"tool": "Bash", "calls": 1, "avg_ms": 100})
        self.assertEqual({a["agent"] for a in s["agents"]}, {"main session", "yara:researcher"})


class HookWiring(Base):
    """Runs the exact command from hooks/hooks.json through the shell, as Claude Code does."""

    def command(self) -> str:
        cfg = json.loads((ROOT / "hooks" / "hooks.json").read_text())
        cmds = {h["command"] for groups in cfg["hooks"].values() for g in groups for h in g["hooks"]}
        self.assertEqual(len(cmds), 1)
        for groups in cfg["hooks"].values():
            for g in groups:
                for h in g["hooks"]:
                    self.assertTrue(h.get("async"), "logging hooks must be async so they never block")
        return cmds.pop()

    def run_cmd(self, payload: dict) -> subprocess.CompletedProcess:
        env = {**os.environ, "YARA_HOME": str(self.home), "CLAUDE_PLUGIN_ROOT": str(ROOT)}
        return subprocess.run(["/bin/sh", "-c", self.command()], input=json.dumps(payload), text=True,
                              capture_output=True, env=env, timeout=30)

    def test_off_by_default_and_exits_zero(self):
        r = self.run_cmd({"hook_event_name": "SessionStart", "session_id": "s1"})
        self.assertEqual(r.returncode, 0)
        self.assertFalse(self.events.exists())

    def test_logs_once_opted_in(self):
        self.events.mkdir()
        r = self.run_cmd({"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Read", "duration_ms": 5})
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.records()[0]["tool"], "Read")


class Retention(Base):
    def test_prune_removes_old_days_only(self):
        self.events.mkdir()
        old = dt.date.today() - dt.timedelta(days=yara_log.RETENTION_DAYS + 1)
        (self.events / f"{old}.jsonl").write_text("{}\n")
        (self.events / f"{dt.date.today()}.jsonl").write_text("{}\n")
        self.assertEqual(yara_log.prune(), 1)
        self.assertEqual([f.stem for f in self.events.glob("*.jsonl")], [str(dt.date.today())])


class Server(Base):
    def setUp(self):
        super().setUp()
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), console.Handler)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def get(self, path: str, host: str, method: str = "GET"):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.putrequest(method, path, skip_host=True)
        c.putheader("Host", host)
        c.endheaders()
        r = c.getresponse()
        body = r.read()
        c.close()
        return r.status, body

    def test_serves_localhost(self):
        status, body = self.get("/", f"127.0.0.1:{self.port}")
        self.assertEqual(status, 200)
        self.assertIn(b"Yara Console", body)
        status, body = self.get("/api/summary?days=7", f"localhost:{self.port}")
        self.assertEqual(status, 200)
        self.assertIn("totals", json.loads(body))

    def test_rejects_foreign_host(self):  # DNS-rebinding guard
        status, _ = self.get("/api/summary", f"evil.example:{self.port}")
        self.assertEqual(status, 403)

    def test_rejects_writes(self):
        status, _ = self.get("/", f"127.0.0.1:{self.port}", method="POST")
        self.assertEqual(status, 501)

    def test_bound_to_loopback_only(self):
        self.assertEqual(self.srv.server_address[0], "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
