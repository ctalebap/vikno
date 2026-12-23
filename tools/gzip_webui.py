#!/usr/bin/env python3
"""Regenerate src/webui.h from src/webui.html, src/vikno_html.h from
src/vikno.html, and src/rainmap_js.h from src/rainmap.js (the rain map
builder, served on its own at /rainmap.js).

The dashboard page vikno.html reuses parts of the upstream page. A line
`/*@webui START @@ END*/` in it stands for the text of webui.html from START
up to END, so those parts have one source.

The web UI ships as a gzip-compressed byte array in PROGMEM and is served with
`Content-Encoding: gzip` (see handleRoot in src/WebPortal.cpp). src/webui.html
and src/rainmap.js are the source of truth: edit them, then rerun:

    python tools/gzip_webui.py

Python 3 stdlib only. Output is deterministic (gzip header mtime=0), so
re-running without changes leaves the headers untouched on the same machine.
Another zlib build (zlib-ng, say) can compress to other bytes, so CI runs
`python tools/gzip_webui.py --check`, which compares what each header
decompresses to with its source instead.
"""
import gzip
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# source, generated header, array name, what the array is
FILES = [
    ("webui.html", "webui.h", "WEBUI_HTML_GZ",
     "Gzip-compressed single-page config UI, served from PROGMEM with\n"
     "// `Content-Encoding: gzip` by handleRoot in WebPortal.cpp."),
    ("vikno.html", "vikno_html.h", "VIKNO_HTML_GZ",
     "Gzip-compressed settings page of the dashboard-only build\n"
     "// (DASHBOARD_ONLY), served by handleRoot in WebPortal.cpp."),
    ("rainmap.js", "rainmap_js.h", "RAINMAP_JS_GZ",
     "Gzip-compressed rain map builder, served at /rainmap.js by\n"
     "// rainMapWebScript() in features/rain/RainMapWeb.cpp, only on a board with\n"
     "// the map, so the others do not carry it."),
]

HEADER = """\
// GENERATED FILE -- do not edit by hand.
// Produced by tools/gzip_webui.py from src/{src} (the source of truth).
// Regenerate after editing it:  python tools/gzip_webui.py
//
// {what}
#pragma once
#include <Arduino.h>

static const uint8_t {name}[] PROGMEM = {{
"""


def source(src: str) -> bytes:
    # The repo stores LF; a Windows checkout with core.autocrlf has CRLF.
    raw = (ROOT / "src" / src).read_bytes().replace(b"\r\n", b"\n")
    if src != "vikno.html":
        return raw
    page = source("webui.html").decode()

    def shared(match) -> str:
        first, last = match.group(1), match.group(2)
        if page.count(first) != 1 or last not in page[page.index(first):]:
            raise SystemExit(f"webui.html no longer has the shared part {first!r} .. {last!r}")
        start = page.index(first)
        return page[start:page.index(last, start)]

    return re.sub(r"/\*@webui (.+?) @@ (.+?)\*/\n", shared, raw.decode()).encode()


def unpack_header(path: pathlib.Path) -> bytes:
    body = path.read_text(encoding="utf-8").split("PROGMEM = {", 1)[1]
    return gzip.decompress(bytes(int(b, 16) for b in re.findall(r"0x([0-9a-f]{2})", body)))


def check() -> int:
    bad = 0
    for src, out, _, _ in FILES:
        if unpack_header(ROOT / "src" / out) == source(src):
            print(f"{out} matches {src}")
        else:
            print(f"{out} is out of date: run python tools/gzip_webui.py")
            bad = 1
    return bad


def main() -> None:
    for src, out, name, what in FILES:
        raw = source(src)
        path = ROOT / "src" / out
        if path.exists() and unpack_header(path) == raw:
            continue
        blob = gzip.compress(raw, compresslevel=9, mtime=0)
        lines = [HEADER.format(src=src, what=what, name=name)]
        for i in range(0, len(blob), 16):
            chunk = blob[i:i + 16]
            lines.append("  " + ", ".join(f"0x{b:02x}" for b in chunk) + ",\n")
        lines.append("};\n")
        lines.append(f"static const size_t {name}_LEN = sizeof({name});\n")
        path.write_text("".join(lines), encoding="utf-8", newline="\n")
        print(f"{src}: {len(raw)} B -> gzip {len(blob)} B "
              f"({100 * len(blob) / len(raw):.1f}%) -> {out}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        sys.exit(check())
    if len(sys.argv) == 3 and sys.argv[1] == "--print":   # the assembled page, for tests
        sys.stdout.buffer.write(source(sys.argv[2]))
        sys.exit(0)
    main()
