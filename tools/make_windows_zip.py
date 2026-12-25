"""Pack the Windows app and its installer into one download.

    python tools/make_windows_zip.py dist/vikno-windows.zip

The app's files are the ones that install-tray.ps1 copies.
"""
from pathlib import Path
import re
import sys
import zipfile

TOOLS = Path(__file__).resolve().parent


def names():
    installer = (TOOLS / "install-tray.ps1").read_text(encoding="utf-8-sig")
    copied = re.search(r"foreach \(\$file in ([^)]+)\)", installer)
    app = re.findall(r"'([^']+)'", copied[1]) if copied else []
    if "metertray.py" not in app:
        sys.exit("The list of files in install-tray.ps1 was not found.")
    return ["install-tray.cmd", "install-tray.ps1", *app]


def main():
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    files = {name: TOOLS / name for name in names()}
    files["LICENSE.txt"] = TOOLS.parent / "LICENSE"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as pack:
        for name, source in files.items():
            # Windows line endings, whatever the checkout has. A fixed date, so
            # that the same files always give the same checksum.
            data = source.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            entry = zipfile.ZipInfo("Vikno/" + name, (2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            pack.writestr(entry, data)
    print(f"{target}: {len(files)} files")


if __name__ == "__main__":
    main()
