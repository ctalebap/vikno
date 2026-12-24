"""Run another program with a time limit, and end everything that it started."""

import ctypes
import os
import subprocess
import tempfile


def run_program(*arguments, timeout, stdin=b"", cwd=None, env=None):
    """What the program prints, as bytes, with its exit code."""
    # Files, not pipes: a process left running would keep a pipe open.
    with tempfile.TemporaryFile() as given, tempfile.TemporaryFile() as output:
        given.write(stdin)
        given.seek(0)
        job = Job()
        try:
            process = subprocess.Popen([str(part) for part in arguments], cwd=cwd, env=env,
                                       stdin=given, stdout=output, stderr=subprocess.DEVNULL,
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
        return output.read(), process.returncode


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
