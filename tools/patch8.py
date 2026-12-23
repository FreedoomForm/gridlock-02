p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# TouchUI: add releaseAll()
rep('''  void pump(Input &in) {
    rebuildButtons();''',
    '''  void releaseAll() {
    for (auto &b : btns) b.down = false, b.ptr = -1;
    leftPtr = lookPtr = steerPtr = gasPtr = brakePtr = -1;
    leftAxis = lookAxis = {0, 0};
    leftKnob = leftBase;
    steer = 0; gas = brake = false;
    presses.clear();
  }
  void pump(Input &in) {
    rebuildButtons();''')

# Store the chosen EGL config and reuse it for window surfaces.
rep('''  EGLDisplay dpy = EGL_NO_DISPLAY;
  EGLSurface surf = EGL_NO_SURFACE;
  EGLContext ctx = EGL_NO_CONTEXT;''',
    '''  EGLDisplay dpy = EGL_NO_DISPLAY;
  EGLSurface surf = EGL_NO_SURFACE;
  EGLContext ctx = EGL_NO_CONTEXT;
  EGLConfig cfg = {};''')
rep('''    EGLConfig cfg;
    EGLint n = 0;
    if (eglChooseConfig(dpy, cfgAttrs, &cfg, 1, &n) != EGL_TRUE || n < 1) return false;''',
    '''    EGLint n = 0;
    if (eglChooseConfig(dpy, cfgAttrs, &cfg, 1, &n) != EGL_TRUE || n < 1) return false;''')
rep('''    surf = eglCreateWindowSurface(dpy, eglGetConfig(dpy, 0), app->window, nullptr);''',
    '''    surf = eglCreateWindowSurface(dpy, cfg, app->window, nullptr);''')
rep('''        if (ready && game.mode == Game::PLAY) { game.mode = Game::PAUSE; front.openPause(); }
        touchUI.event(3, -1, 0, 0);''',
    '''        if (ready && game.mode == Game::PLAY) { game.mode = Game::PAUSE; front.openPause(); }
        touchUI.releaseAll();''')
rep('''  void run(android_app *a) {
    app = a;
    app->onAppCmd = [](android_app *a2, int32_t cmd) { ((AndroidWindow *)a2->userData)->onCmd(cmd); };
    app->userData = this;''',
    '''  void run(android_app *a) {
    app = a;
    app->onAppCmd = [](android_app *a2, int32_t cmd) { ((AndroidWindow *)a2->userData)->onCmd(cmd); };
    app->onInputEvent = [](android_app *a2, AInputEvent *ev) { ((AndroidWindow *)a2->userData)->onInput(ev); return 1; };
    app->userData = this;''')

open(p, 'w').write(s)
print('patch8 ok')
