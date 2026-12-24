"""Claude usage, as Claude Code on this computer reports it.

Claude Code answers /usage itself, without a prompt or a cost. It uses its own
sign-in: this module never reads or stores it, because Anthropic does not allow
other software to use it. The report is described, as experimental, at
https://code.claude.com/docs/en/agent-sdk/typescript#sdkusagereport
"""

from datetime import datetime
import json
from pathlib import Path
import shutil
import time

from helpers import run_program


ASK_INTERVAL = 300      # seconds; each reading starts Claude Code for a few seconds
RETRY_INTERVAL = 120    # seconds; after a failure
KEEP = 900              # seconds to go on showing the last usage after a failure
WINDOWS = {"session": ("s", "sr"), "weekly_all": ("w", "wr")}
# Without tools, hooks, plugins, MCP servers or a saved session.
COMMAND = ("-p", "/usage", "--output-format", "stream-json", "--verbose", "--safe-mode",
           "--strict-mcp-config", "--tools", "", "--no-session-persistence")


class PromptSent(RuntimeError):
    """This Claude Code took /usage for a prompt, which counts against the limits."""


def find_claude():
    program = shutil.which("claude.exe") or shutil.which("claude")
    if program:
        return program
    installed = Path.home() / ".local" / "bin" / "claude.exe"
    if installed.is_file():
        return installed
    raise FileNotFoundError("No Claude Code")


def ask():
    """The usage limits that Claude Code reports."""
    output, _ = run_program(find_claude(), *COMMAND, timeout=60, cwd=Path.home())
    report = None
    for line in output.decode("utf-8", "replace").splitlines():
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if message.get("type") == "result" and message.get("num_turns"):
            raise PromptSent
        report = message.get("usage_report") or report
    limits = ((report or {}).get("rate_limits") or {}).get("limits")
    if not limits:
        raise RuntimeError("Claude Code gave no usage")
    return limits


def build_payload(limits, now):
    payload = {"s": 0, "sr": 0, "w": 0, "wr": 0, "st": "allowed", "ok": True}
    for limit in limits:
        if limit.get("kind") not in WINDOWS:
            continue
        used, reset = WINDOWS[limit["kind"]]
        payload[used] = round(limit.get("percent") or 0)
        if limit.get("resets_at"):
            seconds = datetime.fromisoformat(limit["resets_at"].replace("Z", "+00:00")).timestamp() - now
            payload[reset] = max(0, round(seconds / 60))
        if limit["kind"] == "session":
            payload["st"] = limit.get("severity") or "allowed"
    return payload


class ClaudeUsage:
    def __init__(self):
        self.next_ask = float("-inf")
        self.limits = None
        self.asked_at = 0

    def read(self):
        """One reading for the clock, which needs one every minute. Raises when there is none."""
        now = time.monotonic()
        if now >= self.next_ask:
            self.next_ask = now + RETRY_INTERVAL
            try:
                self.limits, self.asked_at = ask(), now
                self.next_ask = now + ASK_INTERVAL
            except PromptSent:
                self.next_ask = float("inf")    # until the app starts again
                raise
            except Exception:
                if self.limits is None:
                    raise
        if self.limits is None or now - self.asked_at > KEEP:
            raise RuntimeError("No recent Claude usage")
        return build_payload(self.limits, time.time())
