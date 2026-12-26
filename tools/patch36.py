#!/usr/bin/env python3
"""patch36: show the TAIL of the logs on the crash-report screen.

buildTextScreen renders top-down and stops at the bottom edge (y < 30), so
the report showed the FIRST ~9 content lines of prevProg and hid everything
below - including the last line, which is the only one that names where the
run actually died.  Every trail of 9+ lines was therefore inconclusive
("game.init..." may have had pumped/built/swapped/compile lines under the
cut).

Compose the report from the last lines instead: up to 8 progress lines
when there is no crash section, 4 when there is (plus 3 crash lines),
which fits the ~11 usable rows with margin.

Asserts single exact matches, rejects NULs, checks the line delta.
"""
import sys

PATH = "gridlock.cpp"

EDITS = [
    (
        "struct AndroidWindow {",
        """// The report screen fits ~9 content lines and renders top-down, so a long
// trail hid its LAST line - the freeze point - below the cut.  Keep the
// tail: that is the line that names where the run died.
static std::string lastLines(const std::string &s, size_t keep) {
  size_t lines = 0, start = 0;
  for (size_t i = s.size(); i-- > 0;) {
    if (s[i] == '\\n' && ++lines == keep) { start = i + 1; break; }
  }
  return lines < keep ? s : s.substr(start);
}
struct AndroidWindow {""",
    ),
    (
        """    if (!prevCrash.empty()) text += "crash.log:\\n" + prevCrash + "\\n";
    text += "progress.log:\\n" + prevProg;""",
        """    if (!prevCrash.empty()) text += "crash.log:\\n" + lastLines(prevCrash, 3) + "\\n";
    text += "progress.log:\\n" + lastLines(prevProg, prevCrash.empty() ? 8 : 4);""",
    ),
]


def main():
    with open(PATH, "rb") as f:
        data = f.read()
    assert b"\x00" not in data, "NUL byte found - aborting"
    text = data.decode("utf-8")
    before = text.count("\n") + (0 if text.endswith("\n") else 1)
    expect_delta = sum(n.count("\n") - o.count("\n") for o, n in EDITS)
    for i, (old, new) in enumerate(EDITS, 1):
        c = text.count(old)
        assert c == 1, "edit %d matched %d times:\n%s" % (i, c, old[:200])
        text = text.replace(old, new, 1)
    with open(PATH, "w", encoding="utf-8") as f:
        f.write(text)
    after = text.count("\n") + (0 if text.endswith("\n") else 1)
    assert after == before + expect_delta, (
        "delta %d != expected %d" % (after - before, expect_delta))
    for marker in (
        "static std::string lastLines",
        "lastLines(prevCrash, 3)",
        "lastLines(prevProg, prevCrash.empty() ? 8 : 4)",
    ):
        assert text.count(marker) >= 1, "missing marker: " + marker
    print("OK: %d -> %d lines, %d edits, delta %+d" % (before, after, len(EDITS), expect_delta))


if __name__ == "__main__":
    sys.exit(main())
