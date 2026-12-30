"""Probe: how many tokens does an image cost in a Claude Code session?

  python3 image_probe.py

Creates plain PNG images of several sizes (no extra packages), has a session read each one
with the Read tool, and compares the session's input tokens with a baseline that reads a
small text file instead. The difference is roughly what the image adds to the context, and
it is re-sent on every later turn while it stays in the conversation.
"""
import json
import struct
import tempfile
import zlib
from pathlib import Path

import compare_models as c

MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
SIZES = [(400, 300), (1024, 768), (1920, 1080), (3840, 2160)]


def png(path, w, h):
    """A simple colour-gradient PNG, written by hand."""
    rows = b"".join(b"\x00" + bytes(v for x in range(w)
                                    for v in ((x * 255) // w, (y * 255) // h, (x ^ y) & 255))
                    for y in range(h))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def read_cost(model, d, name):
    r = c.call(model, f"Read the file {name} in the current directory, then reply with one "
                      "word describing what it contains.", "low", d, tools="Read")
    raw = r["raw"] or {}
    main = (raw.get("modelUsage") or {}).get(model) or {}
    tokens = (main.get("inputTokens", 0) + main.get("cacheReadInputTokens", 0)
              + main.get("cacheCreationInputTokens", 0))
    return tokens, raw.get("num_turns") or 0, r.get("error"), r["cost_usd"]


def main():
    d = tempfile.mkdtemp(prefix="img-")
    (Path(d) / "note.txt").write_text("blue\n")
    for w, h in SIZES:
        png(Path(d) / f"img_{w}x{h}.png", w, h)
    print("model | file | input tokens over the session | extra vs text baseline | requests")
    for m in MODELS:
        base, turns, err, _ = read_cost(m, d, "note.txt")
        print(f"  {m.replace('claude-', ''):11s} note.txt (baseline) {base:7d}           -   {turns} {err or ''}")
        for w, h in SIZES:
            t, turns, err, cost = read_cost(m, d, f"img_{w}x{h}.png")
            print(f"  {m.replace('claude-', ''):11s} {w}x{h:<5d} {t:7d}   {t - base:+7d}   {turns} "
                  f"${cost:.4f} {err or ''}")
    print("IMAGE PROBE DONE")


if __name__ == "__main__":
    main()
