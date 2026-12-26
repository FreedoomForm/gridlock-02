#!/usr/bin/env python3
"""patch38: fix infinite recursion in the Android disableDepthClamp().

android_text.h's shim defines enableDepthClamp()/disableDepthClamp() as
    static inline void enableDepthClamp() {
      if (glHasExt("GL_EXT_depth_clamp")) glEnable(GL_DEPTH_CLAMP);
    }
    static inline void disableDepthClamp() {
      if (glHasExt("GL_EXT_depth_clamp")) disableDepthClamp();   // <-- itself
    }
i.e. the negative case recurses into itself instead of glDisable: a runaway
recursion that burns a thread stack / spins forever whenever a driver reports
the extension.  It is the only Android-only call site (grep: no desktop
counterpart) and sits in the renderer's hot depth path, so a Mali driver that
does advertise GL_EXT_depth_clamp turns every depth pass into an infinite
loop.  Desktop keeps its own copy in gridlock.cpp - untouched.

Asserts single exact matches, rejects NULs, checks the line delta.
"""
import sys

PATH = "gridlock.cpp"

EDITS = [
    (
        """static inline void disableDepthClamp() {
  if (glHasExt("GL_EXT_depth_clamp")) disableDepthClamp();
}""",
        """static inline void disableDepthClamp() {
  if (glHasExt("GL_EXT_depth_clamp")) glDisable(GL_DEPTH_CLAMP);
}""",
    ),
]

EXPECT_DELTA = 0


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
