#!/usr/bin/env python3
"""patch41: log each title/pause menu tap to logcat.

The menu tap path is the one part of the Android port CI cannot exercise
(the emulator runs never reach the title).  A one-line-per-tap log line -
down / up / cancel with coordinates - makes the next dead-tap report
diagnosable at a glance: if the marks appear, the input wiring is delivered
and the click is being consumed; if they never appear, the taps never
reached the app.

Asserts single exact matches, rejects NULs, checks the line delta.
"""
import sys

PATH = "gridlock.cpp"

EDITS = [
    (
        '''      if (type == AMOTION_EVENT_ACTION_CANCEL) front.press = false;
      return;
    }''',
        '''      if (type == AMOTION_EVENT_ACTION_CANCEL) front.press = false;
      if (type != AMOTION_EVENT_ACTION_MOVE) {
        __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02", "menu tap %s x=%.0f y=%.0f",
                            type == AMOTION_EVENT_ACTION_UP || type == AMOTION_EVENT_ACTION_POINTER_UP
                                ? "up"
                                : type == AMOTION_EVENT_ACTION_CANCEL ? "cancel" : "down",
                            x, y);
      }
      return;
    }''',
    ),
]

EXPECT_DELTA = 7


def main():
    with open(PATH, "rb") as f:
        data = f.read()
    if b"\x00" in data:
        sys.exit("NUL byte in source")
    text = data.decode("utf-8")
    n0 = text.count("\n")
    for old, new in EDITS:
        c = text.count(old)
        if c != 1:
            sys.exit("anchor count %d (want 1):\n%s" % (c, old[:120]))
        text = text.replace(old, new)
    n1 = text.count("\n")
    d = n1 - n0
    if d != EXPECT_DELTA:
        sys.exit("line delta %d, expected %d" % (d, EXPECT_DELTA))
    with open(PATH, "wb") as f:
        f.write(text.encode("utf-8"))
    print("OK: %d -> %d, %d edits, delta %+d" % (n0, n1, len(EDITS), d))


main()
