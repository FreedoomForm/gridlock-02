p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# Crash + progress diagnostics, written to the app's own external files dir
# (no permission needed for the app's own directory) so a failure can be
# reported without adb. Also mirrored to logcat under tag GRIDLOCK02.
rep('''static std::string g_android_files_dir;
std::string gridlock_android_files_dir() { return g_android_files_dir; }''',
    '''static std::string g_android_files_dir;
std::string gridlock_android_files_dir() { return g_android_files_dir; }

#include <csignal>
#include <cstring>
#include <execinfo.h>
static void gridlockCrashHandler(int sig, siginfo_t *info, void *) {
  const char *path = "/sdcard/Android/data/com.gridlock02/files/crash.log";
  int fd = open(path, O_WRONLY | O_CREAT | O_APPEND, 0644);
  if (fd >= 0) {
    char buf[256];
    int n = std::snprintf(buf, sizeof buf, "signal %d fault=%p\\n", sig, info ? (void *)info->si_addr : (void *)0);
    if (n > 0) (void)!write(fd, buf, (size_t)n);
    void *frames[16];
    int cnt = backtrace(frames, 16);
    backtrace_symbols_fd(frames, cnt, fd);
    (void)!write(fd, "\\n---\\n", 5);
    close(fd);
  }
  __android_log_print(ANDROID_LOG_FATAL, "GRIDLOCK02", "crash signal %d fault=%p", sig, info ? (void *)info->si_addr : (void *)0);
  std::signal(sig, SIG_DFL);
  std::raise(sig);
}
static void gridlockInstallCrashHandler() {
  struct sigaction sa {};
  sa.sa_sigaction = gridlockCrashHandler;
  sa.sa_flags = SA_SIGINFO;
  for (int sig : {SIGSEGV, SIGABRT, SIGBUS, SIGFPE, SIGILL}) sigaction(sig, &sa, nullptr);
}
static void gridlockProgress(const char *msg) {
  __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02", "%s", msg);
  const char *path = "/sdcard/Android/data/com.gridlock02/files/progress.log";
  int fd = open(path, O_WRONLY | O_CREAT | O_APPEND, 0644);
  if (fd >= 0) { (void)!write(fd, msg, std::strlen(msg)); (void)!write(fd, "\\n", 1); close(fd); }
}''')

# Markers around initEGL / initGame / first frame.
rep('''      case APP_CMD_INIT_WINDOW:
        if (dpy == EGL_NO_DISPLAY) initEGL();
        if (makeSurface() && !initDone) { initDone = true; initGame(); }''',
    '''      case APP_CMD_INIT_WINDOW:
        gridlockProgress("INIT_WINDOW");
        if (dpy == EGL_NO_DISPLAY) { gridlockProgress("initEGL..."); initEGL(); gridlockProgress(dpy != EGL_NO_DISPLAY ? "initEGL ok" : "initEGL FAILED"); }
        if (makeSurface() && !initDone) { initDone = true; gridlockProgress("makeSurface ok, initGame..."); initGame(); gridlockProgress("initGame done"); }
        else gridlockProgress("makeSurface FAILED or already init");''')
rep('''  void initGame() {
    filesDir = getFilesDir();
    saves.open(Saves::folder());
    game.init([this](float k) { loading(k); });
    game.warm(0, pw, ph, scale, [this](float k) { loading(.95f + .05f * k); });
    game.in = Input();
    ready = true;
    snd.start();
  }''',
    '''  void initGame() {
    gridlockProgress("getFilesDir...");
    filesDir = getFilesDir();
    gridlockProgress(filesDir.c_str());
    saves.open(Saves::folder());
    gridlockProgress("game.init...");
    game.init([this](float k) { loading(k); });
    gridlockProgress("game.init ok, warm...");
    game.warm(0, pw, ph, scale, [this](float k) { loading(.95f + .05f * k); });
    gridlockProgress("warm ok, snd.start...");
    game.in = Input();
    ready = true;
    snd.start();
    gridlockProgress("snd.start done");
  }''')
rep('''  void frame() {
    if (surf == EGL_NO_SURFACE || !ready || paused) return;''',
    '''  void frame() {
    if (surf == EGL_NO_SURFACE || !ready || paused) return;
    static bool first = true;
    if (first) { first = false; gridlockProgress("first frame"); }''')

# Install the handler before anything can crash.
rep('''extern "C" void android_main(android_app *app) {
  androidWindow.run(app);
}''',
    '''extern "C" void android_main(android_app *app) {
  gridlockInstallCrashHandler();
  gridlockProgress("android_main entered");
  androidWindow.run(app);
  gridlockProgress("android_main exited");
}''')

open(p, 'w').write(s)
print('patch15 ok')
