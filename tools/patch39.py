#!/usr/bin/env python3
"""patch39: tap reliability on the title, prettier loading, no report on clean second launch.

Three fixes:

1/ The title-screen menu swallowed taps whose matching DOWN never arrived (an
   event dropped while the renderer was busy): front.click was set to
   `front.press`, which was false after the missed press, so the UP became a
   no-op and the menus looked dead.  An UP now registers a click, and a
   CANCEL clears any held press.

2/ The loading screen was the boot text rasterizer ('GRIDLOCK 02 / LOADING NN%')
   because ink was unavailable early in boot - but ink is initialized before
   the first show() callback fires, so the text screen was needlessly the
   default.  loading() now always uses the prettier ink-based front.loading()
   (a small vertex buffer + one cached atlas, no 1 MB texture upload per
   callback).  The text screen remains as the one pre-init frame, before the
   ink atlas exists.  bootMode is removed: it existed only to force the text
   screen.

3/ The crash report appeared on every second launch that did not end the
   previous run with a clean 'android_main exited' line - including a clean
   exit that left a progress trail (e.g. after a rotational relaunch).  The
   report now shows only when the previous run left a crash trail, which is
   the case it exists to explain.

Asserts single exact matches, rejects NULs, checks the line delta.
"""
import sys

PATH = "gridlock.cpp"

EDITS = [
    (
        '''    if (game.mode == Game::TITLE || game.mode == Game::PAUSE) {
      front.point(x / pw, y / ph);
      if (type == AMOTION_EVENT_ACTION_DOWN) front.press = true;
      if (type == AMOTION_EVENT_ACTION_UP) { front.click = front.press; front.press = false; }
      return;
    }''',
        '''    if (game.mode == Game::TITLE || game.mode == Game::PAUSE) {
      front.point(x / pw, y / ph);
      // A tap registers as a click on release, even if the matching press
      // never arrived (an event dropped while the renderer was busy) - a
      // missed DOWN must not turn a menu tap into a no-op.
      if (type == AMOTION_EVENT_ACTION_DOWN || type == AMOTION_EVENT_ACTION_POINTER_DOWN) front.press = true;
      if (type == AMOTION_EVENT_ACTION_UP || type == AMOTION_EVENT_ACTION_POINTER_UP) {
        front.click = true;
        front.press = false;
      }
      if (type == AMOTION_EVENT_ACTION_CANCEL) front.press = false;
      return;
    }''',
    ),
    (
        '''    if (windowLost || paused) return;
    if (bootMode) {
      char buf[48];
      std::snprintf(buf, sizeof buf, "LOADING %d%%", (int)(k * 100));
      buildTextScreen(std::string("GRIDLOCK 02\\n\\n") + buf);
      gridlockProgress("built");
      drawDebug();
      eglSwapBuffers(dpy, surf);
      gridlockProgress("swapped");
      return;
    }
    front.loading(k, 0, pw, ph);
    eglSwapBuffers(dpy, surf);
    gridlockProgress("swapped");''',
        '''    if (windowLost || paused) return;
    // The ink-based loading screen - prettier, and cheaper per callback
    // (a small vertex buffer and one cached atlas, no 1 MB texture upload).
    // The boot text screen only shows before ink exists (the pre-init frame).
    front.loading(k, 0, pw, ph);
    eglSwapBuffers(dpy, surf);
    gridlockProgress("swapped");''',
    ),
    (
        '''  bool debugMode = false;
  bool bootMode = false;
  bool es3Ok = false;''',
        '''  bool debugMode = false;
  bool es3Ok = false;''',
    ),
    (
        '''            initDone = true;
            bootMode = true;
            buildTextScreen("GRIDLOCK 02\\n\\nLOADING...");
            drawDebug();
            eglSwapBuffers(dpy, surf);
            gridlockProgress("makeSurface ok, initGame...");
            initGame();
            bootMode = false;
            gridlockProgress("initGame done");''',
        '''            initDone = true;
            buildTextScreen("GRIDLOCK 02\\n\\nLOADING...");
            drawDebug();
            eglSwapBuffers(dpy, surf);
            gridlockProgress("makeSurface ok, initGame...");
            initGame();
            gridlockProgress("initGame done");''',
    ),
    (
        '''    debugMode = bootMode = false;
''',
        '''    debugMode = false;
''',
    ),
    (
        '''            initDone = true;
            bootMode = true;
            buildTextScreen("GRIDLOCK 02\\n\\nLOADING...");
            drawDebug();
            eglSwapBuffers(dpy, surf);
            gridlockProgress("makeSurface ok (retry), initGame...");
            initGame();
            bootMode = false;
            gridlockProgress("initGame done");''',
        '''            initDone = true;
            buildTextScreen("GRIDLOCK 02\\n\\nLOADING...");
            drawDebug();
            eglSwapBuffers(dpy, surf);
            gridlockProgress("makeSurface ok (retry), initGame...");
            initGame();
            gridlockProgress("initGame done");''',
    ),
    (
        '''    // Fresh install (both empty) or a clean exit -> no report.
    prevValid = !prevCrash.empty() || (!prevProg.empty() && lastLine != "android_main exited");''',
        '''    // Only an actual crash earns the report screen: a clean exit, a
    // force-quit or a run that died without a crash trail must not re-show
    // one on the next launch.
    prevValid = !prevCrash.empty();''',
    ),
]

EXPECT_DELTA = -3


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
    if "bootMode" in text:
        sys.exit("bootMode still referenced after patch")
    n1 = text.count("\n")
    d = n1 - n0
    if d != EXPECT_DELTA:
        sys.exit("line delta %d, expected %d" % (d, EXPECT_DELTA))
    with open(PATH, "wb") as f:
        f.write(text.encode("utf-8"))
    print("OK: %d -> %d, %d edits, delta %+d" % (n0, n1, len(EDITS), d))


main()
