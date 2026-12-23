p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# Track whether we got a real ES 3.0 context; ES 2.0 is only for diagnostics.
rep('''  bool debugMode = false;
  bool bootMode = false;
  GLuint debugTex = 0, debugProg = 0, debugVao = 0;''',
    '''  bool debugMode = false;
  bool bootMode = false;
  bool es3Ok = false;  // false only when falling back to ES 2.0 for diagnostics
  GLuint debugTex = 0, debugProg = 0, debugVao = 0;''')

# Try ES3+depth, ES3 plain, then ES2 (diagnostics only).
rep('''  bool initEGL() {
    dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if (dpy == EGL_NO_DISPLAY || eglInitialize(dpy, nullptr, nullptr) != EGL_TRUE) return false;
    const EGLint cfgAttrs[] = {EGL_SURFACE_TYPE, EGL_WINDOW_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT,
                               EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8,
                               EGL_DEPTH_SIZE, 24, EGL_STENCIL_SIZE, 0, EGL_NONE};
    EGLint n = 0;
    if (eglChooseConfig(dpy, cfgAttrs, &cfg, 1, &n) != EGL_TRUE || n < 1) return false;
    const EGLint ctxAttrs[] = {EGL_CONTEXT_CLIENT_VERSION, 3, EGL_NONE};
    ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, ctxAttrs);
    if (ctx == EGL_NO_CONTEXT) return false;
    return true;
  }''',
    '''  bool tryEGL(int version, int depth) {
    const EGLint cfgAttrs[] = {EGL_SURFACE_TYPE, EGL_WINDOW_BIT, EGL_RENDERABLE_TYPE,
                               version == 3 ? EGL_OPENGL_ES3_BIT : EGL_OPENGL_ES2_BIT,
                               EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8,
                               EGL_DEPTH_SIZE, depth, EGL_STENCIL_SIZE, 0, EGL_NONE};
    EGLint n = 0;
    if (eglChooseConfig(dpy, cfgAttrs, &cfg, 1, &n) != EGL_TRUE || n < 1) return false;
    const EGLint ctxAttrs[] = {EGL_CONTEXT_CLIENT_VERSION, version, EGL_NONE};
    ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, ctxAttrs);
    if (ctx == EGL_NO_CONTEXT) return false;
    es3Ok = version == 3;
    return true;
  }
  bool initEGL() {
    dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if (dpy == EGL_NO_DISPLAY || eglInitialize(dpy, nullptr, nullptr) != EGL_TRUE) return false;
    if (tryEGL(3, 24)) return true;
    if (tryEGL(3, 0)) return true;
    return tryEGL(2, 24);  // diagnostics only; the game needs ES 3.0
  }''')

# The trivial diagnostic shader must speak the context's language.
rep('''    if (!debugProg) {
      GLuint vs = glCreateShader(GL_VERTEX_SHADER);
      const char *vsrc = "layout(location=0) in vec2 aP; out vec2 vUv; void main(){ vUv=aP*.5+.5; gl_Position=vec4(aP,0.,1.); }";
      glShaderSource(vs, 1, &vsrc, nullptr); glCompileShader(vs);
      GLuint fs = glCreateShader(GL_FRAGMENT_SHADER);
      const char *fsrc = "in vec2 vUv; out vec4 oC; uniform sampler2D uTex; void main(){ oC=texture(uTex,vUv); }";
      glShaderSource(fs, 1, &fsrc, nullptr); glCompileShader(fs);''',
    '''    if (!debugProg) {
      GLuint vs = glCreateShader(GL_VERTEX_SHADER);
      const char *vsrc = es3Ok
          ? "layout(location=0) in vec2 aP; out vec2 vUv; void main(){ vUv=aP*.5+.5; gl_Position=vec4(aP,0.,1.); }"
          : "attribute vec2 aP; varying vec2 vUv; void main(){ vUv=aP*.5+.5; gl_Position=vec4(aP,0.,1.); }";
      glShaderSource(vs, 1, &vsrc, nullptr); glCompileShader(vs);
      GLuint fs = glCreateShader(GL_FRAGMENT_SHADER);
      const char *fsrc = es3Ok
          ? "in vec2 vUv; out vec4 oC; uniform sampler2D uTex; void main(){ oC=texture(uTex,vUv); }"
          : "varying vec2 vUv; uniform sampler2D uTex; void main(){ gl_FragColor=texture2D(uTex,vUv); }";
      glShaderSource(fs, 1, &fsrc, nullptr); glCompileShader(fs);''')

# If only ES 2.0 is available, say so on screen instead of booting blind.
rep('''          else {
            initDone = true;
            bootMode = true;
            buildTextScreen("GRIDLOCK 02\\n\\nLOADING...");
            drawDebug();
            eglSwapBuffers(dpy, surf);''',
    '''          else if (!es3Ok) {
            debugMode = true;
            buildTextScreen("GRIDLOCK 02\\n\\nES 3.0 NOT AVAILABLE\\nThis phone's GPU cannot\\nrun the game (ES 2.0 only).");
            drawDebug();
            eglSwapBuffers(dpy, surf);
            gridlockProgress("ES 3.0 unavailable; ES 2.0 diagnostics only");
          }
          else {
            initDone = true;
            bootMode = true;
            buildTextScreen("GRIDLOCK 02\\n\\nLOADING...");
            drawDebug();
            eglSwapBuffers(dpy, surf);''')

# Retry surface creation from the main loop if INIT_WINDOW was missed.
rep('''    while (!quit && app->destroyRequested == 0) {
      int id;
      int fd = -1;
      int events;
      android_poll_source *source = nullptr;
      // Poll with a short timeout so rendering stays continuous; the queue
      // still wakes immediately on input or lifecycle changes.
      id = ALooper_pollOnce(16, &fd, &events, (void **)&source);
      if (id >= 0 && source && source->process) source->process(app, source);
      if (initDone || debugMode) frame();
    }''',
    '''    int retryAt = 0;
    while (!quit && app->destroyRequested == 0) {
      int id;
      int fd = -1;
      int events;
      android_poll_source *source = nullptr;
      // Poll with a short timeout so rendering stays continuous; the queue
      // still wakes immediately on input or lifecycle changes.
      id = ALooper_pollOnce(16, &fd, &events, (void **)&source);
      if (id >= 0 && source && source->process) source->process(app, source);
      if (!initDone && !debugMode && app->window && (++retryAt % 30 == 0)) {
        if (dpy == EGL_NO_DISPLAY) initEGL();
        if (makeSurface() && !initDone) {
          if (buildDebugScreen()) { debugMode = true; gridlockProgress("debug screen shown (retry)"); }
          else if (!es3Ok) {
            debugMode = true;
            buildTextScreen("GRIDLOCK 02\\n\\nES 3.0 NOT AVAILABLE\\nThis phone's GPU cannot\\nrun the game (ES 2.0 only).");
            drawDebug();
            eglSwapBuffers(dpy, surf);
            gridlockProgress("ES 3.0 unavailable (retry)");
          }
          else {
            initDone = true;
            bootMode = true;
            buildTextScreen("GRIDLOCK 02\\n\\nLOADING...");
            drawDebug();
            eglSwapBuffers(dpy, surf);
            gridlockProgress("makeSurface ok (retry), initGame...");
            initGame();
            bootMode = false;
            gridlockProgress("initGame done");
          }
        }
      }
      if (initDone || debugMode) frame();
    }''')

open(p, 'w').write(s)
print('patch18 ok')
