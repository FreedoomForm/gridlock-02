p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# Boot/loading screen flag.
rep('''  bool debugMode = false;
  GLuint debugTex = 0, debugProg = 0, debugVao = 0;''',
    '''  bool debugMode = false;
  bool bootMode = false;
  GLuint debugTex = 0, debugProg = 0, debugVao = 0;''')

# loading(): while booting, show the trivial text screen instead of the
# game renderer (which may itself be the thing that is broken).
rep('''  void loading(float k) {
    if (surf == EGL_NO_SURFACE) return;
    front.loading(k, 0, pw, ph);
    eglSwapBuffers(dpy, surf);
  }''',
    '''  void loading(float k) {
    if (surf == EGL_NO_SURFACE) return;
    if (bootMode) {
      char buf[48];
      std::snprintf(buf, sizeof buf, "LOADING %d%%", (int)(k * 100));
      buildTextScreen(std::string("GRIDLOCK 02\\n\\n") + buf);
      drawDebug();
      eglSwapBuffers(dpy, surf);
      return;
    }
    front.loading(k, 0, pw, ph);
    eglSwapBuffers(dpy, surf);
  }''')

# Extract the text renderer from buildDebugScreen into buildTextScreen.
rep('''    // Compose the report as plain ASCII lines.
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
  }''',
    '''    // Compose the report as plain ASCII lines.
    std::string text = "GRIDLOCK 02 - CRASH REPORT\\n\\n";
    if (!crash.empty()) text += "crash.log:\\n" + crash + "\\n";
    text += "progress.log:\\n" + prog;
    return buildTextScreen(text);
  }
  // Renders ASCII text with the CPU rasterizer into a texture and draws it
  // with one trivial, always-compiling program. Reused for the boot screen
  // and the crash report, so it works even when the game renderer is broken.
  bool buildTextScreen(const std::string &text) {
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
    if (!debugProg) {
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
      if (!debugProg) return false;
    }
    if (debugTex) glDeleteTextures(1, &debugTex);
    glGenTextures(1, &debugTex);
    glBindTexture(GL_TEXTURE_2D, debugTex);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_FLIP_Y_WEBGL, GL_TRUE);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, TW, TH, 0, GL_RGBA, GL_UNSIGNED_BYTE, px.data());
    glPixelStorei(GL_UNPACK_FLIP_Y_WEBGL, GL_FALSE);
    return true;
  }''')

# Show the boot screen before initGame, and hide it when done.
rep('''          if (buildDebugScreen()) { debugMode = true; gridlockProgress("debug screen shown"); }
          else { initDone = true; gridlockProgress("makeSurface ok, initGame..."); initGame(); gridlockProgress("initGame done"); }''',
    '''          if (buildDebugScreen()) { debugMode = true; gridlockProgress("debug screen shown"); }
          else {
            initDone = true;
            bootMode = true;
            buildTextScreen("GRIDLOCK 02\\n\\nLOADING...");
            drawDebug();
            eglSwapBuffers(dpy, surf);
            gridlockProgress("makeSurface ok, initGame...");
            initGame();
            bootMode = false;
            gridlockProgress("initGame done");
          }''')

open(p, 'w').write(s)
print('patch17 ok')
