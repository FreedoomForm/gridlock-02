#!/usr/bin/env python3
"""patch30: log the frame's light count at render entry (Android only).

The scene shader loops over uN lights per pixel; warm runs with a single
R.light while the game frame can push many more, and run 51578041114
died mid-warm with no visibility into that number.  Logged once per
render, right after the phase lambda.

Asserts a single exact match, rejects NULs, expects 75714 -> 75717 lines.
Run from the repo root.
"""
import sys

P = "gridlock.cpp"
s = open(P, "r", encoding="utf-8", newline="").read()
orig_lines = s.count("\n")

EDITS = [
    (
        "#else\n"
        "    auto ph = [](const char *) {};\n"
        "#endif\n"
        "    mat4 P = mPersp(v.fov, (float)W / H, nearZ, farZ);\n",
        "#else\n"
        "    auto ph = [](const char *) {};\n"
        "#endif\n"
        "#ifdef __ANDROID__\n"
        "    __android_log_print(ANDROID_LOG_INFO, \"GRIDLOCK02\", \"  frame lights=%zu\", lights.size());\n"
        "#endif\n"
        "    mat4 P = mPersp(v.fov, (float)W / H, nearZ, farZ);\n",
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
if new_lines != orig_lines + 3:
    sys.exit(f"line delta wrong: {orig_lines} -> {new_lines} (expected +3)")

open(P, "w", encoding="utf-8", newline="").write(s)
print(f"OK: {orig_lines} -> {new_lines} lines, {len(EDITS)} edits")
