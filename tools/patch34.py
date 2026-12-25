#!/usr/bin/env python3
"""patch34: three fixes + full marks for the run that froze at "game.init...".

Run A on the patch32 APK froze with the trail cut at "game.init..." - before
the first "compile P_BASE" mark - so the stall sits in Game::init's opening
(ink.init / R.makeNoise) or in the first loading draw (pump/build/swap).
Three concrete defects found while reviewing that path:

  1. ANativeActivity_setWindowFlags(FLAG, 0) was a NO-OP: Window.setFlags
     computes (flags & mask), so mask must equal flags.  The screen could
     still time out mid-load.
  2. progress.log/crash.log lived on /sdcard/Android/data - FUSE-backed
     shared storage whose stalls freeze a write mid-trail (exactly the
     observed cut, right before the next milestone would land).  Both files
     move to the app's internalDataPath (== getFilesDir, plain app storage,
     no FUSE, no scoped-storage weirdness; the in-app report reads them back
     from the same place).
  3. pumpBootEvents(): null-source now returns instead of continuing (a
     ready fd with no source would re-poll forever) and the loop is capped.

Marks added so the next report is conclusive: "noise ok" between
R.makeNoise and the first loading draw (Android-only ifdef in Game::init),
and "pumped"/"built"/"swapped" inside the boot loading path.

Asserts single exact matches, rejects NULs, checks the line delta.
"""
import sys

PATH = "gridlock.cpp"

E = []


def edit(old, new):
    E.append((old, new))


# 1. Log directory + the real KEEP_SCREEN_ON call (mask = flags).
edit(
    """extern "C" void android_main(android_app *app) {
  gridlockInstallCrashHandler();
  androidWindow.capturePreviousRun();  // before any progress.log write
  // Hold the screen on: a loader that outlives the screen timeout kept
  // swapping into a queue nothing drained - the hang behind every
  // "LOADING NN%" report.  A game keeps the display on anyway.
  ANativeActivity_setWindowFlags(app->activity, 0x00000080 /* AWINDOW_FLAG_KEEP_SCREEN_ON */, 0);
  gridlockProgress("android_main entered");""",
    """extern "C" void android_main(android_app *app) {
  // Private app storage first: /sdcard/Android/data is served by FUSE and a
  // FUSE stall froze progress.log mid-write (the report cut at
  // "game.init...", right before the next milestone would land).
  // internalDataPath is the same directory getFilesDir() returns - plain
  // app storage, no FUSE.
  if (app->activity->internalDataPath && *app->activity->internalDataPath)
    gridlockLogDir = app->activity->internalDataPath;
  gridlockInstallCrashHandler();
  androidWindow.capturePreviousRun();  // before any progress.log write
  // Hold the screen on: a loader that outlives the screen timeout kept
  // swapping into a queue nothing drained - the hang behind every
  // "LOADING NN%" report.  A game keeps the display on anyway.
  // mask must equal flags: Window.setFlags(flags, 0) changes nothing.
  ANativeActivity_setWindowFlags(app->activity, 0x00000080 /* AWINDOW_FLAG_KEEP_SCREEN_ON */,
                                 0x00000080 /* mask = flags: add the flag */);
  gridlockProgress("android_main entered");""",
)

# 2. The shared log directory, next to the existing forward declaration.
edit(
    "static void gridlockProgress(const char *msg);",
    """static void gridlockProgress(const char *msg);
// Where progress.log and crash.log live.  android_main points this at the
// app's internalDataPath before the first call; the default keeps old
// builds' path for anything that runs even earlier.
static std::string gridlockLogDir = "/sdcard/Android/data/com.gridlock02/files";""",
)

# 3. gridlockProgress writes to the private directory.
edit(
    '  const char *path = "/sdcard/Android/data/com.gridlock02/files/progress.log";',
    """  std::string pathS = gridlockLogDir + "/progress.log";
  const char *path = pathS.c_str();""",
)

# 4. The crash handler writes to the private directory.
edit(
    '  const char *path = "/sdcard/Android/data/com.gridlock02/files/crash.log";',
    """  std::string pathS = gridlockLogDir + "/crash.log";
  const char *path = pathS.c_str();""",
)

# 5. capturePreviousRun reads the private directory.
edit(
    """    const char *crashPath = "/sdcard/Android/data/com.gridlock02/files/crash.log";
    const char *progPath = "/sdcard/Android/data/com.gridlock02/files/progress.log";""",
    """    std::string crashPathS = gridlockLogDir + "/crash.log";
    std::string progPathS = gridlockLogDir + "/progress.log";
    const char *crashPath = crashPathS.c_str();
    const char *progPath = progPathS.c_str();""",
)

# 6. clearDebugLogs removes from the private directory.
edit(
    """    remove("/sdcard/Android/data/com.gridlock02/files/crash.log");
    remove("/sdcard/Android/data/com.gridlock02/files/progress.log");""",
    """    remove((gridlockLogDir + "/crash.log").c_str());
    remove((gridlockLogDir + "/progress.log").c_str());""",
)

# 7. pumpBootEvents: no null-source spin, bounded work.
edit(
    """  void pumpBootEvents() {
    for (;;) {
      int fd = -1, events = 0;
      android_poll_source *source = nullptr;
      int id = ALooper_pollOnce(0, &fd, &events, (void **)&source);
      if (id < 0) return;  // nothing pending
      if (!source || !source->process) continue;
      if (source->id != 1) return;  // LOOPER_ID_MAIN = 1; leave input queued
      source->process(app, source);
    }
  }""",
    """  void pumpBootEvents() {
    int pumped = 0;
    for (;;) {
      int fd = -1, events = 0;
      android_poll_source *source = nullptr;
      int id = ALooper_pollOnce(0, &fd, &events, (void **)&source);
      if (id < 0) return;  // nothing pending
      // The glue always hands back a non-null source (cmdPollSource /
      // inputPollSource); anything else would re-poll a ready fd forever,
      // and a flood of commands must not spin here either.
      if (!source || !source->process || ++pumped > 64) return;
      if (source->id != 1) return;  // LOOPER_ID_MAIN = 1; leave input queued
      source->process(app, source);
    }
  }""",
)

# 8. loading(): trail marks around pump / build / swap.
edit(
    """    pumpBootEvents();  // may rebuild the surface (resume) or set windowLost
    if (windowLost || paused) return;
    if (bootMode) {""",
    """    pumpBootEvents();  // may rebuild the surface (resume) or set windowLost
    gridlockProgress("pumped");
    if (windowLost || paused) return;
    if (bootMode) {""",
)
edit(
    """      buildTextScreen(std::string("GRIDLOCK 02\\n\\n") + buf);
      drawDebug();
      eglSwapBuffers(dpy, surf);
      return;""",
    """      buildTextScreen(std::string("GRIDLOCK 02\\n\\n") + buf);
      gridlockProgress("built");
      drawDebug();
      eglSwapBuffers(dpy, surf);
      gridlockProgress("swapped");
      return;""",
)
edit(
    """    front.loading(k, 0, pw, ph);
    eglSwapBuffers(dpy, surf);
  }""",
    """    front.loading(k, 0, pw, ph);
    eglSwapBuffers(dpy, surf);
    gridlockProgress("swapped");
  }""",
)

# 9. Game::init: mark the stretch before the first loading draw.
edit(
    """    ink.init();
    R.makeNoise();
    show(.1f);""",
    """    ink.init();
    R.makeNoise();
#ifdef __ANDROID__
    gridlockProgress("noise ok");  // next line is the first loading draw
#endif
    show(.1f);""",
)


def main():
    with open(PATH, "rb") as f:
        data = f.read()
    assert b"\x00" not in data, "NUL byte found - aborting"
    text = data.decode("utf-8")
    before = text.count("\n") + (0 if text.endswith("\n") else 1)
    expect_delta = sum(n.count("\n") - o.count("\n") for o, n in E)
    for i, (old, new) in enumerate(E, 1):
        c = text.count(old)
        assert c == 1, "edit %d matched %d times:\n%s" % (i, c, old[:200])
        text = text.replace(old, new, 1)
    with open(PATH, "w", encoding="utf-8") as f:
        f.write(text)
    after = text.count("\n") + (0 if text.endswith("\n") else 1)
    assert after == before + expect_delta, (
        "delta %d != expected %d" % (after - before, expect_delta))
    for marker in (
        "gridlockLogDir = app->activity->internalDataPath",
        "mask = flags: add the flag",
        "static std::string gridlockLogDir",
        'gridlockLogDir + "/progress.log"',
        'gridlockLogDir + "/crash.log"',
        "++pumped > 64",
        'gridlockProgress("pumped");',
        'gridlockProgress("built");',
        'gridlockProgress("swapped");',
        'gridlockProgress("noise ok");',
    ):
        assert text.count(marker) >= 1, "missing marker: " + marker
    assert "/sdcard/Android/data/com.gridlock02/files/progress.log\"" not in text.replace(
        'static std::string gridlockLogDir = "/sdcard/Android/data/com.gridlock02/files";', ""
    ), "a hardcoded progress.log path survived"
    print("OK: %d -> %d lines, %d edits, delta %+d" % (before, after, len(E), expect_delta))


if __name__ == "__main__":
    sys.exit(main())
