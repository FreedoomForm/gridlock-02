#!/usr/bin/env python3
# Patch 19: two launch bugs found by the CI emulator run 51405435092.
#
# Bug A: buildDebugScreen() read progress.log WHILE this run was already
# appending to it ("android_main entered", "INIT_WINDOW", "initEGL ok"), so
# the last line was never "android_main exited" and the crash screen showed
# on every launch -> the game never initialized -> black screen.
# Fix: snapshot the previous run's logs in capturePreviousRun(), called in
# android_main BEFORE the first gridlockProgress(), then truncate both logs.
# buildDebugScreen() now only uses the snapshot.
#
# Bug B: AndroidWindow is a static global. When the activity is destroyed and
# recreated (rotation on the emulator, config change on the phone) the second
# android_main sees quit==true (and a terminated EGL display) and exits within
# the same millisecond -> nothing ever renders -> black screen forever.
# Fix: resetState() at the top of run().

import sys

path = 'gridlock.cpp'
src = open(path).read()

def rep(old, new, n=1):
    global src
    c = src.count(old)
    assert c == n, 'anchor count %d != %d for: %r' % (c, n, old[:80])
    src = src.replace(old, new, n)

# --- fields: snapshot of the previous run ---
rep(
    '''  bool es3Ok = false;  // false only when falling back to ES 2.0 for diagnostics
  GLuint debugTex = 0, debugProg = 0, debugVao = 0;
''',
    '''  bool es3Ok = false;  // false only when falling back to ES 2.0 for diagnostics
  GLuint debugTex = 0, debugProg = 0, debugVao = 0;
  // Snapshot of the PREVIOUS run's logs, taken in capturePreviousRun()
  // before this run appends anything. buildDebugScreen() reads only these.
  std::string prevCrash, prevProg;
  bool prevValid = false;
''')

# --- capture + buildDebugScreen rewrite ---
rep(
    r'''  bool buildDebugScreen() {
    const std::string crash = readTail("/sdcard/Android/data/com.gridlock02/files/crash.log", 1200);
    const std::string prog = readTail("/sdcard/Android/data/com.gridlock02/files/progress.log", 2400);
    if (crash.empty() && prog.empty()) return false;
    // A clean exit ends progress.log with "android_main exited"; anything
    // else means the previous run died somewhere.
    size_t lastNl = prog.rfind('\n');
    std::string lastLine = prog.substr(lastNl == std::string::npos ? 0 : lastNl + 1);
    while (!lastLine.empty() && (lastLine.back() == '\n' || lastLine.back() == '\r')) lastLine.pop_back();
    if (crash.empty() && lastLine == "android_main exited") return false;
    // Compose the report as plain ASCII lines.
    std::string text = "GRIDLOCK 02 - CRASH REPORT\n\n";
    if (!crash.empty()) text += "crash.log:\n" + crash + "\n";
    text += "progress.log:\n" + prog;
    return buildTextScreen(text);
  }
''',
    r'''  // MUST run before the first gridlockProgress() of a new android_main:
  // reads the previous run's logs, decides whether it ended badly, then
  // truncates both files so this run starts with a clean progress trail.
  void capturePreviousRun() {
    const char *crashPath = "/sdcard/Android/data/com.gridlock02/files/crash.log";
    const char *progPath = "/sdcard/Android/data/com.gridlock02/files/progress.log";
    prevCrash = readTail(crashPath, 1200);
    prevProg = readTail(progPath, 2400);
    std::string lastLine;
    size_t lastNl = prevProg.rfind('\n');
    lastLine = prevProg.substr(lastNl == std::string::npos ? 0 : lastNl + 1);
    while (!lastLine.empty() && (lastLine.back() == '\n' || lastLine.back() == '\r')) lastLine.pop_back();
    // Fresh install (both empty) or a clean exit -> no report.
    prevValid = !prevCrash.empty() || (!prevProg.empty() && lastLine != "android_main exited");
    remove(crashPath);
    int fd = open(progPath, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd >= 0) close(fd);
    __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02",
                        "prev run: valid=%d crash=%zu prog=%zu last='%s'",
                        (int)prevValid, prevCrash.size(), prevProg.size(), lastLine.c_str());
  }
  bool buildDebugScreen() {
    if (!prevValid) return false;
    // Compose the report as plain ASCII lines.
    std::string text = "GRIDLOCK 02 - CRASH REPORT\n\n";
    if (!prevCrash.empty()) text += "crash.log:\n" + prevCrash + "\n";
    text += "progress.log:\n" + prevProg;
    return buildTextScreen(text);
  }
''')

# --- resetState + call in run() ---
rep(
    '''  void run(android_app *a) {
    app = a;
''',
    '''  // AndroidWindow is static but the activity can be destroyed and recreated
  // (rotation / config change). Without this the new android_main sees the
  // old quit==true and a terminated EGL display and exits instantly.
  void resetState() {
    quit = false;
    dpy = EGL_NO_DISPLAY;
    surf = EGL_NO_SURFACE;
    ctx = EGL_NO_CONTEXT;
    ready = paused = initDone = false;
    debugMode = bootMode = false;
    es3Ok = false;
    debugTex = debugProg = debugVao = 0;
    pw = ph = 1;
  }
  void run(android_app *a) {
    app = a;
    resetState();
''')

# --- android_main: capture before first write ---
rep(
    '''extern "C" void android_main(android_app *app) {
  gridlockInstallCrashHandler();
  gridlockProgress("android_main entered");
''',
    '''extern "C" void android_main(android_app *app) {
  gridlockInstallCrashHandler();
  androidWindow.capturePreviousRun();  // before any progress.log write
  gridlockProgress("android_main entered");
''')

open(path, 'w').write(src)
print('patch19 applied')
