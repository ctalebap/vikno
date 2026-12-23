"""Read Google Antigravity usage from its own command-line tool (experimental).

`agy usage --json` is documented for scripts and sends no prompt:
https://antigravity.google/docs/cli/commands/usage
The tool uses its own sign-in. This module never reads or stores it, because
Google's terms do not allow other software to use it.
"""

import ctypes
from datetime import datetime
import json
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time


log = logging.getLogger(__name__)
NAME, COLOR = "Antigravity", "#9b8afb"
MODELS = {"gemini": "gemini", "claude-gpt": "3p"}   # Two groups with limits of their own.
FIRST_VERSION = (1, 5, 22)      # The first with `agy usage`.
READ_INTERVAL = 600             # seconds; each reading starts agy for a few seconds
MAX_BACKOFF = 6 * 3600          # seconds; a failed reading can open Google's sign-in page
KEEP = 1800                     # seconds to go on showing the last reading after a failure
NOT_STARTED = 120               # seconds; an unused limit is reset about one full window from now


def run_agy(program, *arguments, timeout):
    """What agy prints. Ends every process that it started.

    agy starts the user's MCP servers and can leave them running:
    https://github.com/google-antigravity/antigravity-cli/issues/2404
    """
    environment = {**os.environ, "AGY_CLI_DISABLE_AUTO_UPDATE": "true"}
    # A file, not a pipe: a server left running would keep a pipe open.
    with (tempfile.TemporaryDirectory(prefix="vikno-", ignore_cleanup_errors=True) as folder,
          tempfile.TemporaryFile() as output):
        job = Job()
        try:
            process = subprocess.Popen([str(program), *arguments], cwd=folder, env=environment,
                                       stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.DEVNULL,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                job.add(process)
                process.wait(timeout)
            finally:
                process.kill()
                process.wait()
        finally:
            job.close()
        output.seek(0)
        return output.read().decode("utf-8", "replace")


class Job:
    """A Windows job object: closing it ends its processes. Does nothing elsewhere."""

    KILL_ON_CLOSE = 0x2000
    EXTENDED_LIMITS = 9
    LIMITS_SIZE = 144 if ctypes.sizeof(ctypes.c_void_p) == 8 else 112   # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    FLAGS_OFFSET = 16

    def __init__(self):
        self.handle = None
        if os.name != "nt":
            return
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateJobObjectW.restype = ctypes.c_void_p
        self.handle = ctypes.c_void_p(self.kernel.CreateJobObjectW(None, None))
        limits = ctypes.create_string_buffer(self.LIMITS_SIZE)
        ctypes.c_uint32.from_buffer(limits, self.FLAGS_OFFSET).value = self.KILL_ON_CLOSE
        if not self.kernel.SetInformationJobObject(self.handle, self.EXTENDED_LIMITS, limits, self.LIMITS_SIZE):
            error = ctypes.WinError(ctypes.get_last_error())
            self.close()
            raise error

    def add(self, process):
        if self.handle and not self.kernel.AssignProcessToJobObject(self.handle, ctypes.c_void_p(int(process._handle))):
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def find_agy():
    """The first agy that has the usage command.

    Antigravity keeps the copy in .gemini current; the one on PATH can be old.
    """
    candidates = [Path.home() / ".gemini" / "bin" / "agy.exe",
                  Path(os.environ.get("LOCALAPPDATA", "")) / "agy" / "bin" / "agy.exe",
                  shutil.which("agy")]
    for program in candidates:
        if not program or not Path(program).is_file():
            continue
        version = re.search(r"(\d+)\.(\d+)\.(\d+)", run_agy(program, "--version", timeout=10))
        if version and tuple(map(int, version.groups())) >= FIRST_VERSION:
            return program
    raise FileNotFoundError("No agy with the usage command")


def ask():
    """The limits by name, such as gemini-weekly."""
    reply = json.loads(run_agy(find_agy(), "usage", "--json", timeout=30))
    if reply.get("status") != "SUCCESS" or reply["command"]["name"] != "usage":
        raise RuntimeError("agy gave no usage")
    return {bucket.get("id"): bucket for group in reply["command"]["data"]["groups"]
            for bucket in group.get("buckets") or []}


def build_payload(buckets, models, asked_at, now):
    def window(name, minutes):
        """Percent used and minutes to the reset, or None without this limit."""
        bucket = buckets.get(f"{MODELS[models]}-{name}") or {}
        left = bucket.get("remaining_fraction")
        if left is None or bucket.get("disabled"):
            return None
        reset = datetime.fromisoformat((bucket.get("reset_time") or "1970-01-01T00:00:00Z").replace("Z", "+00:00"))
        seconds = reset.timestamp()
        # The window of an unused limit starts with its first use.
        if left >= 1 and not asked_at < seconds < asked_at + minutes * 60 - NOT_STARTED:
            return 0, minutes
        return round(100 * (1 - min(1, max(0, left)))), max(0, round((seconds - now) / 60))

    week = window("weekly", 7 * 24 * 60)
    if week is None:    # The clock needs this one.
        raise RuntimeError("agy gave no weekly limit")
    session = window("5h", 5 * 60) or (-1, 0)
    return {"n": NAME, "c": COLOR.lstrip("#"), "s": session[0], "sr": session[1], "w": week[0], "wr": week[1],
            "st": "allowed_warning" if max(session[0], week[0]) >= 90 else "allowed", "ok": True}


class AntigravityUsage:
    def __init__(self, models="gemini"):
        self.models = models
        self.buckets = None
        self.asked_at = 0
        self.next_ask = 0
        self.failures = 0

    def ask_again(self):
        """Ask agy at the next reading, also after a failure."""
        self.next_ask = 0

    def read(self):
        """One reading for the clock, which needs one every minute. Raises when there is none."""
        now = time.time()
        if now >= self.next_ask:
            # Set before asking, so that every kind of failure waits longer each time.
            self.failures += 1
            self.next_ask = now + min(MAX_BACKOFF, READ_INTERVAL * 2 ** (self.failures - 1))
            try:
                self.buckets, self.asked_at = ask(), now
                self.failures = 0
                self.next_ask = now + READ_INTERVAL
            except Exception as exc:
                log.warning("Antigravity read failed (%s), next try in %d minutes",
                            type(exc).__name__, (self.next_ask - now) / 60)
        if self.buckets is None or (self.failures and now - self.asked_at > KEEP):
            raise RuntimeError("No recent Antigravity reading")
        return build_payload(self.buckets, self.models, self.asked_at, now)
