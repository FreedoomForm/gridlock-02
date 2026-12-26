#!/usr/bin/env python3
"""patch35: drop the /sdcard mkdir calls from gridlockProgress.

patch34 moved progress.log to the app's internalDataPath, so the two mkdir
calls on /sdcard/Android/data no longer create anything useful - but they
still performed a FUSE metadata round-trip on every single milestone write,
which is exactly the stall class the move is meant to remove.

Asserts single exact matches, rejects NULs, checks the line delta.
"""
import sys

PATH = "gridlock.cpp"

EDITS = [
    (
        """  std::string pathS = gridlockLogDir + "/progress.log";
  const char *path = pathS.c_str();
  mkdir("/sdcard/Android/data/com.gridlock02", 0777);  // the Java side creates these lazily;
  mkdir("/sdcard/Android/data/com.gridlock02/files", 0777);  // native code runs way before it
  int fd = open(path, O_WRONLY | O_CREAT | O_APPEND, 0644);""",
        """  std::string pathS = gridlockLogDir + "/progress.log";
  const char *path = pathS.c_str();
  int fd = open(path, O_WRONLY | O_CREAT | O_APPEND, 0644);""",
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
    assert 'mkdir("/sdcard' not in text, "an /sdcard mkdir survived"
    print("OK: %d -> %d lines, %d edits, delta %+d" % (before, after, len(EDITS), expect_delta))


if __name__ == "__main__":
    sys.exit(main())
