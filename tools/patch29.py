#!/usr/bin/env python3
"""patch29: warm one iteration per material family (all six scene[f] programs).

Renderer compiles scene[f] once per material family (makeProg, six
programs), and warm's six materials map onto all six families via famOf.
With iters=1 only FM_BASE was compiled during warm; the other five
programs first compiled inside the first game frame, and that JIT storm
is where qemu died in run 51573126558 (healthy guest, no memory
pressure, no host OOM - the process was simply gone).

Six iterations spread the compiles across logged warm k=N lines, so any
future crash names its family.

Asserts a single exact match, rejects NULs, expects 75709 -> 75714 lines.
Run from the repo root.
"""
import sys

P = "gridlock.cpp"
s = open(P, "r", encoding="utf-8", newline="").read()
orig_lines = s.count("\n")

EDITS = [
    (
        "    R.lite = true;\n"
        "    game.warm(0, pw, ph, scale * .45f, [this](float k) {\n"
        "      __android_log_print(ANDROID_LOG_INFO, \"GRIDLOCK02\", \"warm %.0f%%\", k * 100.f);\n"
        "      loading(.95f + .05f * k);\n"
        "    }, 1);\n",
        "    R.lite = true;\n"
        "    // One iteration per material family: scene[f] is a separate program\n"
        "    // per family (makeProg), warm's six materials map onto all six\n"
        "    // families (famOf), and compiling the other five inside the first\n"
        "    // game frame crashed qemu in run 51573126558.  Spreading them\n"
        "    // across iterations also pins any future crash to warm k=N.\n"
        "    game.warm(0, pw, ph, scale * .45f, [this](float k) {\n"
        "      __android_log_print(ANDROID_LOG_INFO, \"GRIDLOCK02\", \"warm %.0f%%\", k * 100.f);\n"
        "      loading(.95f + .05f * k);\n"
        "    }, FM_N);\n",
    ),
]

for i, (old, new) in enumerate(EDITS, 1):
    n = s.count(old)
    if n != 1:
        sys.exit(f"edit {i}: expected 1 match, found {n}")
    s = s.replace(old, new, 1)

if "\x00" in s:
    sys.exit("NUL byte in output - aborting")
new_lines = s.count("\n")
if new_lines != orig_lines + 5:
    sys.exit(f"line delta wrong: {orig_lines} -> {new_lines} (expected +5)")

open(P, "w", encoding="utf-8", newline="").write(s)
print(f"OK: {orig_lines} -> {new_lines} lines, {len(EDITS)} edits")
