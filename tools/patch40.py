#!/usr/bin/env python3
"""patch40: bind the default framebuffer before the ink loading screen,
matching the desktop loading path.

front.loading draws into the default framebuffer (fb=0).  The macOS loading
path makes that explicit (glBindFramebuffer(GL_FRAMEBUFFER, 0)) - after a
surface rebuild the Android context can hold a non-default target bound, and
the ink flush would draw into it (black screen behind the loading picture).
The bind is idempotent and costs nothing.

Asserts single exact matches, rejects NULs, checks the line delta.
"""
import sys

PATH = "gridlock.cpp"

EDITS = [
    (
        '''    // The ink-based loading screen - prettier, and cheaper per callback
    // (a small vertex buffer and one cached atlas, no 1 MB texture upload).
    // The boot text screen only shows before ink exists (the pre-init frame).
    front.loading(k, 0, pw, ph);
    eglSwapBuffers(dpy, surf);''',
        '''    // The ink-based loading screen - prettier, and cheaper per callback
    // (a small vertex buffer and one cached atlas, no 1 MB texture upload).
    // The boot text screen only shows before ink exists (the pre-init frame).
    glBindFramebuffer(GL_FRAMEBUFFER, 0);
    front.loading(k, 0, pw, ph);
    eglSwapBuffers(dpy, surf);''',
    ),
]

EXPECT_DELTA = 1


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
