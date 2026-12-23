"""Read Claude usage with the Claude Code sign-in on this computer.

The sign-in file is only read. When the sign-in has expired, Claude Code is
started to renew it. The usage request does not count against the quota.

The approach comes from https://github.com/giovi321/clawdmeter-daemon (WTFPL).
"""

from datetime import datetime
import json
from pathlib import Path
import subprocess
import time

import httpx


CREDENTIALS = Path.home() / ".claude" / ".credentials.json"
USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
ASK_INTERVAL = 180      # seconds; asked every minute, Anthropic refuses every second request (429)
KEEP = 900              # seconds to go on showing the last usage while it refuses
EXPIRY_MARGIN = 300     # seconds; renew this long before the sign-in expires
RENEW_INTERVAL = 900    # seconds; each renewal sends Claude Code one short prompt


class SignInExpired(RuntimeError):
    """Claude Code could not renew the sign-in, or was asked too recently."""


def read_token():
    """The access token and whether it is about to expire."""
    oauth = json.loads(CREDENTIALS.read_text(encoding="utf-8"))["claudeAiOauth"]
    return oauth["accessToken"], time.time() >= oauth.get("expiresAt", float("inf")) / 1000 - EXPIRY_MARGIN


def build_payload(usage, now):
    def window(name):
        values = usage.get(name) or {}
        resets_at = values.get("resets_at")
        seconds = datetime.fromisoformat(resets_at).timestamp() - now if resets_at else 0
        return round(values.get("utilization") or 0), max(0, round(seconds / 60))

    session, session_reset = window("five_hour")
    week, week_reset = window("seven_day")
    status = next((limit["severity"] for limit in usage.get("limits") or []
                   if limit.get("kind") == "session" and limit.get("severity")), "allowed")
    return {"s": session, "sr": session_reset, "w": week, "wr": week_reset, "st": status, "ok": True}


class ClaudeUsage:
    def __init__(self):
        self.renewed_at = None
        self.next_ask = float("-inf")
        self.usage = None
        self.usage_at = 0

    def renew(self):
        """Let Claude Code renew its own sign-in, then return the new token."""
        now = time.monotonic()
        if self.renewed_at is not None and now - self.renewed_at < RENEW_INTERVAL:
            raise SignInExpired
        self.renewed_at = now
        subprocess.run(["claude", "-p", "hi", "--max-turns", "1"], timeout=30, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        token, expired = read_token()
        if expired:
            raise SignInExpired
        return token

    def read(self):
        """One reading for the clock, which needs one every minute. Raises when there is none."""
        now = time.monotonic()
        if now >= self.next_ask:
            response = self.ask()
            refused = response.status_code == 429
            if not refused:
                self.usage, self.usage_at = response.raise_for_status().json(), now
            elif self.usage is None or now - self.usage_at > KEEP:
                response.raise_for_status()
            self.next_ask = now + ASK_INTERVAL
        return build_payload(self.usage, time.time())

    def ask(self):
        token, expired = read_token()
        if expired:
            token = self.renew()
        response = self.request(token)
        if response.status_code == 401:
            response = self.request(self.renew())
        return response

    @staticmethod
    def request(token):
        return httpx.get(USAGE_URL, headers={"Authorization": f"Bearer {token}"}, timeout=20)
