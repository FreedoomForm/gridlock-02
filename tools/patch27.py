#!/usr/bin/env python3
"""patch27: strip the trailing newline before reading progress.log's last line.

Run 51563190732 lost the game to an off-by-one: capturePreviousRun took
prevProg.rfind('\\n') on a file that always ends with a newline, so
lastLine was "" for every run, the clean "android_main exited" exit read
as unfinished, prevValid latched true, and the activity relaunch that
happens during the rotation (first android_main destroyed before
INIT_WINDOW) put the second launch on the CRASH REPORT screen forever.

Asserts a single exact match, rejects NULs, expects 75704 -> 75709 lines.
Run from the repo root.
"""
import sys

P = "gridlock.cpp"
s = open(P, "r", encoding="utf-8", newline="").read()
orig_lines = s.count("\n")

EDITS = [
    (
        "    prevProg = readTail(progPath, 2400);\n"
        "    std::string lastLine;\n"
        "    size_t lastNl = prevProg.rfind('\\n');\n"
        "    lastLine = prevProg.substr(lastNl == std::string::npos ? 0 : lastNl + 1);\n"
        "    while (!lastLine.empty() && (lastLine.back() == '\\n' || lastLine.back() == '\\r')) lastLine.pop_back();\n",
        "    prevProg = readTail(progPath, 2400);\n"
        "    // readTail keeps the file's trailing newline; strip it before taking\n"
        "    // the last line, or lastLine is always \"\" and a clean exit reads as\n"
        "    // an unfinished run (run 51563190732's rotation relaunch hit exactly\n"
        "    // that and got stuck on the report screen).\n"
        "    while (!prevProg.empty() && (prevProg.back() == '\\n' || prevProg.back() == '\\r')) prevProg.pop_back();\n"
        "    std::string lastLine;\n"
        "    size_t lastNl = prevProg.rfind('\\n');\n"
        "    lastLine = prevProg.substr(lastNl == std::string::npos ? 0 : lastNl + 1);\n"
        "    while (!lastLine.empty() && (lastLine.back() == '\\n' || lastLine.back() == '\\r')) lastLine.pop_back();\n",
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
