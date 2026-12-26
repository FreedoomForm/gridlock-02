p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# --- Debug screen members (inside AndroidWindow) ---
rep('''  bool ready = false, paused = false, initDone = false;
  int pw = 1, ph = 1;
  float scale = 1;
  std::string filesDir;''',
    '''  bool ready = false, paused = false, initDone = false;
  int pw = 1, ph = 1;
  float scale = 1;
  std::string filesDir;
  // On-screen crash report: shown instead of the game when the previous run
  // left a crash/progress trail, so the user can screenshot it instead of
  // hunting for a hidden folder. Built only from the CPU rasterizer + one
  // trivial shader, so it works even if the game code itself is broken.
  bool debugMode = false;
  GLuint debugTex = 0, debugProg = 0, debugVao = 0;''')

# --- buildDebugScreen / drawDebug, before initGame ---
rep('''  void initGame() {''',
    '''  static std::string readTail(const char *path, size_t maxBytes) {
    FILE *f = fopen(path, "rb");
    if (!f) return "";
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    if (sz <= 0) { fclose(f); return ""; }
    size_t want = (size_t)std::min<long>(sz, (long)maxBytes);
    fseek(f, sz - (long)want, SEEK_SET);
    std::string out(want, '\\0');
    if (fread(&out[0], 1, want, f) != want) out.resize(0);
    fclose(f);
    return out;
  }
  bool buildDebugScreen() {
    const std::string crash = readTail("/sdcard/Android/data/com.gridlock02/files/crash.log", 1200);
    const std::string prog = readTail("/sdcard/Android/data/com.gridlock02/files/progress.log", 2400);
    if (crash.empty() && prog.empty()) return false;
    // A clean exit ends progress.log with "android_main exited"; anything
    // else means the previous run died somewhere.
    size_t lastNl = prog.rfind('\\n');
    std::string lastLine = prog.substr(lastNl == std::string::npos ? 0 : lastNl + 1);
    while (!lastLine.empty() && (lastLine.back() == '\\n' || lastLine.back() == '\\r')) lastLine.pop_back();
    if (crash.empty() && lastLine == "android_main exited") return false;
    // Compose the report as plain ASCII lines.
    std::string text = "GRIDLOCK 02 - CRASH REPORT\\n\\n";
    if (!crash.empty()) text += "crash.log:\\n" + crash + "\\n";
    text += "progress.log:\\n" + prog;
    // Render with the CPU rasterizer (no GL fonts needed).
    const int TW = 1024, TH = 512;
    std::vector<uint8_t> px((size_t)TW * TH * 4, 0);
    CgCtx *g = CGBitmapContextCreate(px.data(), TW, TH, 32, TW * 4, nullptr, kCGImageAlphaPremultipliedLast);
    Paint p{g, (float)TW, (float)TH};
    p.all(0x0a0a12);
    float y = TH - 40;
    for (size_t pos = 0; pos < text.size();) {
      size_t nl = text.find('\\n', pos);
      if (nl == std::string::npos) nl = text.size();
      std::string line = text.substr(pos, nl - pos);
      if (!line.empty()) p.text(line.c_str(), F_HELV, 30, 30, y, 0xffffff, 960, -1);
      y -= 38;
      if (y < 30) break;
      pos = nl + 1;
    }
    CGContextRelease(g);
    // Upload and draw with one trivial, always-compiling program.
    glGenTextures(1, &debugTex);
    glBindTexture(GL_TEXTURE_2D, debugTex);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_FLIP_Y_WEBGL, GL_TRUE);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, TW, TH, 0, GL_RGBA, GL_UNSIGNED_BYTE, px.data());
    glPixelStorei(GL_UNPACK_FLIP_Y_WEBGL, GL_FALSE);
    GLuint vs = glCreateShader(GL_VERTEX_SHADER);
    const char *vsrc = "layout(location=0) in vec2 aP; out vec2 vUv; void main(){ vUv=aP*.5+.5; gl_Position=vec4(aP,0.,1.); }";
    glShaderSource(vs, 1, &vsrc, nullptr); glCompileShader(vs);
    GLuint fs = glCreateShader(GL_FRAGMENT_SHADER);
    const char *fsrc = "in vec2 vUv; out vec4 oC; uniform sampler2D uTex; void main(){ oC=texture(uTex,vUv); }";
    glShaderSource(fs, 1, &fsrc, nullptr); glCompileShader(fs);
    debugProg = glCreateProgram();
    glAttachShader(debugProg, vs); glAttachShader(debugProg, fs); glLinkProgram(debugProg);
    glDeleteShader(vs); glDeleteShader(fs);
    glGenVertexArrays(1, &debugVao);
    glBindVertexArray(debugVao);
    float tri[6] = {-1, -1, 3, -1, -1, 3};
    GLuint vb;
    glGenBuffers(1, &vb);
    glBindBuffer(GL_ARRAY_BUFFER, vb);
    glBufferData(GL_ARRAY_BUFFER, sizeof tri, tri, GL_STATIC_DRAW);
    glEnableVertexAttribArray(0);
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, nullptr);
    glBindVertexArray(0);
    return debugProg != 0;
  }
  void drawDebug() {
    if (!debugProg || !debugTex) return;
    glViewport(0, 0, pw, ph);
    glClearColor(0, 0, 0, 1);
    glClear(GL_COLOR_BUFFER_BIT);
    glUseProgram(debugProg);
    glBindTexture(GL_TEXTURE_2D, debugTex);
    glBindVertexArray(debugVao);
    glDrawArrays(GL_TRIANGLES, 0, 3);
    glBindVertexArray(0);
  }
  void clearDebugLogs() {
    remove("/sdcard/Android/data/com.gridlock02/files/crash.log");
    remove("/sdcard/Android/data/com.gridlock02/files/progress.log");
    if (debugTex) { glDeleteTextures(1, &debugTex); debugTex = 0; }
    if (debugProg) { glDeleteProgram(debugProg); debugProg = 0; }
    if (debugVao) { glDeleteVertexArrays(1, &debugVao); debugVao = 0; }
  }
  void initGame() {''')

# --- Route INIT_WINDOW through the debug check ---
rep('''        if (makeSurface() && !initDone) { initDone = true; gridlockProgress("makeSurface ok, initGame..."); initGame(); gridlockProgress("initGame done"); }
        else gridlockProgress("makeSurface FAILED or already init");''',
    '''        if (makeSurface() && !initDone) {
          if (buildDebugScreen()) { debugMode = true; gridlockProgress("debug screen shown"); }
          else { initDone = true; gridlockProgress("makeSurface ok, initGame..."); initGame(); gridlockProgress("initGame done"); }
        }
        else gridlockProgress("makeSurface FAILED or already init");''')

# --- Tap in debug mode clears the report and boots the game ---
rep('''  void onMotion(AInputEvent *ev) {
    const int32_t action = AMotionEvent_getAction(ev);''',
    '''  void onMotion(AInputEvent *ev) {
    if (debugMode) {
      if (AMotionEvent_getAction(ev) == AMOTION_EVENT_ACTION_DOWN) {
        debugMode = false;
        clearDebugLogs();
        gridlockProgress("debug dismissed, booting...");
        initDone = true;
        initGame();
        gridlockProgress("initGame done");
      }
      return;
    }
    const int32_t action = AMotionEvent_getAction(ev);''')

# --- frame(): draw the debug screen instead of the game ---
rep('''  void frame() {
    if (surf == EGL_NO_SURFACE || !ready || paused) return;''',
    '''  void frame() {
    if (debugMode) { drawDebug(); eglSwapBuffers(dpy, surf); return; }
    if (surf == EGL_NO_SURFACE || !ready || paused) return;''')

open(p, 'w').write(s)
print('patch16 ok')
