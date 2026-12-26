#!/usr/bin/env python3
"""patch33: explicit includes for APIs patch32 added.

android_native_app_glue.h is expected to pull in <android/looper.h> (the
standard sample calls ALooper_pollOnce with only the glue header) and
<android/native_activity.h> (the glue holds an ANativeActivity*), but the
exact include set varies across NDK versions - name both directly so the
build cannot depend on it.  Header include guards make this idempotent.

Asserts single exact matches, rejects NULs, checks the line delta.
"""
import sys

PATH = "gridlock.cpp"

EDITS = [
    (
        "#include <android/log.h>\n#include <android_native_app_glue.h>",
        "#include <android/log.h>\n#include <android/looper.h>  // ALooper_pollOnce: pumpBootEvents in AndroidWindow\n#include <android_native_app_glue.h>",
    ),
    (
        "#include <android/native_window.h>",
        "#include <android/native_window.h>\n#include <android/native_activity.h>  // ANativeActivity_setWindowFlags: keep the screen on",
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
    print("OK: %d -> %d lines, %d edits, delta %+d" % (before, after, len(EDITS), expect_delta))


if __name__ == "__main__":
    sys.exit(main())
