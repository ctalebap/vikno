#!/usr/bin/env python3
"""Run the tests that matter for Vikno and need no C++ compiler.

    python tools/test_vikno.py             # tests only, well under a minute
    python tools/test_vikno.py --firmware  # also build and check the clock firmware

Needs node and the packages in tools/requirements-tray.txt; --firmware needs pio.
The theme packing tests are left out: Vikno is built with WITH_THEME=0, and they
need a C++ compiler. .github/workflows/build.yml still runs everything.

The tests run in a temporary copy with LF line endings, because some of them
search the source text and fail on a Windows checkout with CRLF.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def copy_with_lf(dest):
    """Copy tracked and new files as they are on disk, uncommitted edits included."""
    names = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, check=True, capture_output=True).stdout.decode("utf-8").split("\0")
    for name in filter(None, names):
        source = ROOT / name
        if not source.is_file():
            continue  # deleted but not committed yet
        data = source.read_bytes()
        if b"\0" not in data:
            data = data.replace(b"\r\n", b"\n")
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def test_commands(tree):
    commands = [
        [PY, "tools/ci_checks.py", "assets"],
        [PY, "tools/gzip_webui.py", "--check"],
        [PY, "tools/make_windows_zip.py", "dist/vikno-windows.zip"],
        [PY, "tests/dashboard/test_dayplanner.py"],
        [PY, "tests/dashboard/test_claudemeter.py"],
        [PY, "tests/dashboard/test_antigravitymeter.py"],
        [PY, "-m", "unittest", "discover", "-s", "tests/mdns", "-p", "test_check_copy.py"],
        [PY, "-m", "unittest", "discover", "-s", "tests/docs", "-p", "test_check_doc_anchors.py"],
        [PY, "tools/check_doc_anchors.py", "docs/src/content/docs"],
        [PY, "tools/check_doc_anchors.py", "docs/vikno/content/docs"],
    ]
    # The page tests in tests/theme stay in: they cover the shared settings page.
    scripts = sorted((tree / "tests").glob("**/test_*.js"))
    if not scripts:
        sys.exit("No page tests found.")
    return commands + [["node", s.relative_to(tree).as_posix()] for s in scripts]


def run(command, cwd, env):
    label = " ".join("python" if part == PY else part for part in command)
    try:
        done = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=600)
        return label, done.returncode == 0, done.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired) as error:
        return label, False, str(error)


def report(result):
    label, passed, output = result
    print(("ok      " if passed else "FAILED  ") + label, flush=True)
    if not passed:
        print("\n".join("        " + line for line in output.splitlines()[-30:]), flush=True)
    return passed


def main():
    parser = argparse.ArgumentParser(description="Run Vikno's tests on this computer.")
    parser.add_argument("--firmware", action="store_true",
                        help="also build the clock firmware and check its size and memory use")
    args = parser.parse_args()
    if args.firmware and not shutil.which("pio"):
        parser.error("--firmware needs PlatformIO's pio on the PATH")

    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", PYSTRAY_BACKEND="dummy")
    with tempfile.TemporaryDirectory(prefix="vikno-tests-") as folder:
        tree = Path(folder)
        copy_with_lf(tree)
        with ThreadPoolExecutor(max_workers=min(6, os.cpu_count() or 1)) as pool:
            results = [report(r) for r in pool.map(lambda c: run(c, tree, env), test_commands(tree))]

    if args.firmware:
        built = report(run(["pio", "run", "-e", "smalltv_dashboard"], ROOT, env))
        results.append(built)
        if built:
            for check in ("size", "ram", "ycbcr"):
                results.append(report(run(
                    [PY, "tools/ci_checks.py", check, "--envs", "smalltv_dashboard"], ROOT, env)))

    failed = results.count(False)
    print("\n%d passed, %d failed." % (len(results) - failed, failed))
    print("Not run here: theme packing (not in Vikno), the C++ tests and the other firmware versions.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
