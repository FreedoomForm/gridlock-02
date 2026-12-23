p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# Cocoa section becomes Apple-only; Android gets its own below.
rep('#ifndef GAME_TEST\n// ---- Cocoa, spoken through the Objective-C runtime --------------------------',
    '#if defined(__APPLE__) && !defined(GAME_TEST)\n// ---- Cocoa, spoken through the Objective-C runtime --------------------------')

android_section = r'''
#elif defined(__ANDROID__)
// ---- Android: ANativeActivity + EGL + OpenGL ES 3.0 -------------------------
static double androidNow() {
  return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
static std::string g_android_files_dir;
std::string gridlock_android_files_dir() { return g_android_files_dir; }

struct AndroidWindow {
  android_app *app = nullptr;
  EGLDisplay dpy = EGL_NO_DISPLAY;
  EGLSurface surf = EGL_NO_SURFACE;
  EGLContext ctx = EGL_NO_CONTEXT;
  Pacer pace;
  bool ready = false, paused = false, initDone = false;
  int pw = 1, ph = 1;
  float scale = 1;
  std::string filesDir;

  void log(const char *m) { __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02", "%s", m); }

  bool initEGL() {
    dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if (dpy == EGL_NO_DISPLAY || eglInitialize(dpy, nullptr, nullptr) != EGL_TRUE) return false;
    const EGLint cfgAttrs[] = {EGL_SURFACE_TYPE, EGL_WINDOW_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT,
                               EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8,
                               EGL_DEPTH_SIZE, 24, EGL_STENCIL_SIZE, 0, EGL_NONE};
    EGLConfig cfg;
    EGLint n = 0;
    if (eglChooseConfig(dpy, cfgAttrs, &cfg, 1, &n) != EGL_TRUE || n < 1) return false;
    const EGLint ctxAttrs[] = {EGL_CONTEXT_CLIENT_VERSION, 3, EGL_NONE};
    ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, ctxAttrs);
    if (ctx == EGL_NO_CONTEXT) return false;
    return true;
  }
  bool makeSurface() {
    if (!app->window) return false;
    pw = ANativeWindow_getWidth(app->window);
    ph = ANativeWindow_getHeight(app->window);
    if (pw < 1 || ph < 1) return false;
    if (surf != EGL_NO_SURFACE) eglDestroySurface(dpy, surf);
    surf = eglCreateWindowSurface(dpy, eglGetConfig(dpy, 0), app->window, nullptr);
    if (surf == EGL_NO_SURFACE) return false;
    if (eglMakeCurrent(dpy, surf, surf, ctx) != EGL_TRUE) return false;
    scale = std::min(1.f, 1400.f / (float)pw);
    R.budget = 13.5f;
    return true;
  }
  void destroySurface() {
    if (surf != EGL_NO_SURFACE) {
      eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
      eglDestroySurface(dpy, surf);
      surf = EGL_NO_SURFACE;
    }
  }
  void loading(float k) {
    if (surf == EGL_NO_SURFACE) return;
    front.loading(k, 0, pw, ph);
    eglSwapBuffers(dpy, surf);
  }
  void initGame() {
    filesDir = getFilesDir();
    saves.open(Saves::folder());
    game.init([this](float k) { loading(k); });
    game.warm(0, pw, ph, scale, [this](float k) { loading(.95f + .05f * k); });
    game.in = Input();
    ready = true;
    snd.start();
  }
  std::string getFilesDir() {
    if (!filesDir.empty()) return filesDir;
    JNIEnv *env = app->activity->env;
    jclass cls = env->GetObjectClass(app->activity->clazz);
    jmethodID mid = env->GetMethodID(cls, "getFilesDir", "()Ljava/io/File;");
    if (!mid) return filesDir;
    jobject file = env->CallObjectMethod(app->activity->clazz, mid);
    if (!file) return filesDir;
    jmethodID gid = env->GetMethodID(env->GetObjectClass(file), "getAbsolutePath", "()Ljava/lang/String;");
    jstring js = (jstring)env->CallObjectMethod(file, gid);
    if (!js) return filesDir;
    const char *utf = env->GetStringUTFChars(js, nullptr);
    filesDir = utf ? utf : "";
    if (utf) env->ReleaseStringUTFChars(js, utf);
    env->DeleteLocalRef(js);
    env->DeleteLocalRef(file);
    return filesDir;
  }
  // One motion event, dispatched by the input queue. Menu taps go through
  // front.point/click (the same path mouse clicks took); gameplay touches go
  // to the TouchUI schemes.
  void onMotion(AInputEvent *ev) {
    const int32_t action = AMotionEvent_getAction(ev);
    const int32_t type = action & AMOTION_EVENT_ACTION_MASK;
    const int32_t idx = (action & AMOTION_EVENT_ACTION_POINTER_INDEX_MASK) >> AMOTION_EVENT_ACTION_POINTER_INDEX_SHIFT;
    const size_t n = AMotionEvent_getPointerCount(ev);
    if (n == 0) return;
    int id = idx;
    if (type == AMOTION_EVENT_ACTION_DOWN || type == AMOTION_EVENT_ACTION_POINTER_DOWN) {
      if (id < 0) id = AMotionEvent_getPointerId(ev, 0);
    }
    float x = AMotionEvent_getX(ev, idx), y = AMotionEvent_getY(ev, idx);
    if (game.mode == Game::TITLE || game.mode == Game::PAUSE) {
      front.point(x / pw, y / ph);
      if (type == AMOTION_EVENT_ACTION_DOWN) front.press = true;
      if (type == AMOTION_EVENT_ACTION_UP) { front.click = front.press; front.press = false; }
      return;
    }
    int act = type == AMOTION_EVENT_ACTION_DOWN || type == AMOTION_EVENT_ACTION_POINTER_DOWN ? 0
              : type == AMOTION_EVENT_ACTION_UP || type == AMOTION_EVENT_ACTION_POINTER_UP ? 1
              : type == AMOTION_EVENT_ACTION_MOVE ? 2
              : 3;
    touchUI.event(act, id, x / pw * ink.W, y / ph * ink.H);
  }
  void onInput(AInputEvent *ev) {
    if (AInputEvent_getType(ev) == AINPUT_SOURCE_TOUCHSCREEN) onMotion(ev);
  }
  void onCmd(int32_t cmd) {
    switch (cmd) {
      case APP_CMD_INIT_WINDOW:
        if (dpy == EGL_NO_DISPLAY) initEGL();
        if (makeSurface() && !initDone) { initDone = true; initGame(); }
        paused = false;
        break;
      case APP_CMD_TERM_WINDOW: destroySurface(); break;
      case APP_CMD_LOSE_FOCUS:
      case APP_CMD_PAUSE:
        paused = true;
        if (ready && game.mode == Game::PLAY) { game.mode = Game::PAUSE; front.openPause(); }
        touchUI.event(3, -1, 0, 0);
        break;
      case APP_CMD_GAINED_FOCUS:
      case APP_CMD_RESUME: paused = false; break;
      case APP_CMD_DESTROY: quit = true; break;
      default: break;
    }
  }
  bool quit = false;
  void frame() {
    if (surf == EGL_NO_SURFACE || !ready || paused) return;
    int w = ANativeWindow_getWidth(app->window), h = ANativeWindow_getHeight(app->window);
    if (w != pw || h != ph) {
      if (!makeSurface()) return;
    }
    const double t = androidNow();
    const float dt = pace.step(t);
    touchUI.scheme = front.touch;
    touchUI.screenScale = (float)ph / 720.f;
    touchUI.pump(game.in);
    game.frame(dt, 0, pw, ph, scale * R.scale);
    eglSwapBuffers(dpy, surf);
  }
  void run(android_app *a) {
    app = a;
    app->onAppCmd = [](android_app *a2, int32_t cmd) { ((AndroidWindow *)a2->userData)->onCmd(cmd); };
    app->userData = this;
    while (!quit && app->destroyRequested == 0) {
      int id;
      int events;
      android_poll_source *source = nullptr;
      // Poll with a short timeout so rendering stays continuous; the queue
      // still wakes immediately on input or lifecycle changes.
      id = ALooper_pollOnce(16, &events, &source);
      if (id >= 0 && source && source->process) source->process(source, events);
      if (initDone) frame();
    }
    if (surf != EGL_NO_SURFACE) destroySurface();
    if (ctx != EGL_NO_CONTEXT) eglDestroyContext(dpy, ctx);
    if (dpy != EGL_NO_DISPLAY) eglTerminate(dpy);
    saves.quit();
    snd.stop();
  }
};
static AndroidWindow androidWindow;

extern "C" void android_main(android_app *app) {
  androidWindow.run(app);
}
'''
# Insert before the final #endif of the file.
assert s.rstrip().endswith('#endif')
s = s.rstrip()[:-len('#endif')].rstrip() + '\n' + android_section + '\n#endif\n'
open(p, 'w').write(s)
print('AndroidWindow inserted')
