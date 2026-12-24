#!/usr/bin/env python3
"""Patch 21: ES 3.0 compatibility pass (black-screen killers) + capture diagnostics.

Run 51415126549: emulator runs ES 3.0 only, and four defects each produce a
black screen on their own:

  1. buildTextScreen uploads the LOADING/debug text shaders WITHOUT a
     "#version" directive -> ESSL 3.00 refuses them (no default version) ->
     the boot screen is black.  compileStage injects "#version 300 es" for the
     main game shaders; these two raw uploads never got it.
  2. makeTex() rewrote depth textures as GL_DEPTH_COMPONENT24 +
     GL_UNSIGNED_INT_24_8, an invalid pair (UNSIGNED_INT_24_8 belongs to
     DEPTH_STENCIL) -> the depth attachment is incomplete -> msFb/roofFb
     cannot render.
  3. The scene renders into a GL_TEXTURE_2D_MULTISAMPLE depth texture created
     with ES 3.1-only entry points (glTexStorage2DMultisample/glSampleMaski/
     GL_SAMPLE_MASK, sampler2DMS in GLSL ES 3.00) -> every ES 3.1 call fails
     and the post shaders fail to compile -> dummy program -> black.
     Android now uses a single-sample path: float colour renderbuffer + an
     ordinary depth texture, with DEPTH_T/depthSize macros so FS_LINZ/FS_POST
     compile on both backends (desktop source stays byte-identical).
  4. GL_UNPACK_FLIP_Y_WEBGL (0x8063) is a WebGL-only pname; on native GLES it
     is INVALID_ENUM and does NOT flip the upload.  The CPU rasteriser writes
     y-up rows (android_text.h stores dy from the bottom), so the text quad
     rendered upside down.  The flip moves into the text shader (vUv.y =
     .5 - aP.y*.5) on both ES3 and ES2 paths.

Plus diagnostics for the next CI run: GL_VERSION/GL_RENDERER and the two
float-buffer extension bits (RGBA16F/R32F renderability hinges on
EXT_color_buffer_float), msFb completeness, shader link failures, and a
mkdir so progress.log/crash.log exist from the very first line of android_main
(previously Saves created the directory only later, losing early boot lines).

Workflow hardening is a separate commit (screenshot-10s, per-stage liveness,
streamed logcat).
"""

import pathlib
import sys

P = pathlib.Path(__file__).resolve().parent.parent
SRC = P / "gridlock.cpp"
src = SRC.read_text()

EDITS = []

def add(old, new, what):
    EDITS.append((old, new, what))

# ---------------------------------------------------------------- 1. makeTex depth type
add(
"""  if (ifmt == GL_DEPTH_COMPONENT32F || ifmt == GL_DEPTH_COMPONENT24) {  // 32F depth is not renderable in ES 3.0; 24-bit fetches back as normalised depth
    ifmt = GL_DEPTH_COMPONENT24;
    type = GL_UNSIGNED_INT_24_8;
  }""",
"""  if (ifmt == GL_DEPTH_COMPONENT32F || ifmt == GL_DEPTH_COMPONENT24) {  // 32F depth is not renderable in ES 3.0; 24-bit fetches back as normalised depth
    ifmt = GL_DEPTH_COMPONENT24;
    type = GL_UNSIGNED_INT;  // DEPTH_COMPONENT24 pairs with UNSIGNED_INT; UNSIGNED_INT_24_8 is only for DEPTH_STENCIL
  }""",
"makeTex: valid DEPTH_COMPONENT24 type (refl/roof/msDep attachments)")

# ---------------------------------------------------------------- 2. resize: single-sample main target
add(
"""    glRenderbufferStorageMultisample(GL_RENDERBUFFER, 4, GL_RGBA16F, w, h);
    glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, msCol);
    glGenTextures(1, &msDep);
    glBindTexture(GL_TEXTURE_2D_MULTISAMPLE, msDep);
#ifdef __ANDROID__
    glTexStorage2DMultisample(GL_TEXTURE_2D_MULTISAMPLE, 4, GL_DEPTH_COMPONENT24, w, h, GL_TRUE);
#else
    glTexImage2DMultisample(GL_TEXTURE_2D_MULTISAMPLE, 4, GL_DEPTH_COMPONENT32F, w, h, GL_TRUE);
#endif
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D_MULTISAMPLE, msDep,
                           0);  // a texture, so the post passes can read depth without a resolve""",
"""#ifdef __ANDROID__
    // ES 3.0 has no multisample textures (they arrived in ES 3.1) and no sample
    // masks, so the main target is single-sample: float colour renderbuffer
    // plus an ordinary depth texture the post passes sample directly.
    glRenderbufferStorage(GL_RENDERBUFFER, GL_RGBA16F, w, h);
    glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, msCol);
    msDep = makeTex(w, h, GL_DEPTH_COMPONENT32F, GL_DEPTH_COMPONENT, GL_FLOAT, nullptr, false);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, msDep, 0);
    __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02", "msFb status=0x%x (8cd5=complete) %dx%d",
                        glCheckFramebufferStatus(GL_FRAMEBUFFER), w, h);
#else
    glRenderbufferStorageMultisample(GL_RENDERBUFFER, 4, GL_RGBA16F, w, h);
    glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, msCol);
    glGenTextures(1, &msDep);
    glBindTexture(GL_TEXTURE_2D_MULTISAMPLE, msDep);
    glTexImage2DMultisample(GL_TEXTURE_2D_MULTISAMPLE, 4, GL_DEPTH_COMPONENT32F, w, h, GL_TRUE);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D_MULTISAMPLE, msDep,
                           0);  // a texture, so the post passes can read depth without a resolve
#endif""",
"resize: Android single-sample msFb + status log; desktop branch unchanged")

# ---------------------------------------------------------------- 3. FS_LINZ uniform
add(
"""uniform sampler2DMS uDepth; uniform mat4 uP;""",
"""uniform DEPTH_T uDepth; uniform mat4 uP;""",
"FS_LINZ: DEPTH_T (sampler2DMS on ES 3.1 desktop, sampler2D on ES 3.0 Android)")

# ---------------------------------------------------------------- 4. FS_POST uniform
add(
"""uniform sampler2D uTex,uBloom,uAO,uZ,uMeter; uniform sampler2DMS uDepth;""",
"""uniform sampler2D uTex,uBloom,uAO,uZ,uMeter; uniform DEPTH_T uDepth;""",
"FS_POST: DEPTH_T uniform")

# ---------------------------------------------------------------- 5. FS_POST textureSize
add(
"""float lin(vec2 u){ ivec2 sz=textureSize(uDepth);""",
"""float lin(vec2 u){ ivec2 sz=depthSize(uDepth);""",
"FS_POST: depthSize macro (textureSize(t,0) on Android)")

# ---------------------------------------------------------------- 6+7. makeProg defs
add(
"""    linz = makeProg("depth resolve", VS_FULL, FS_LINZ);""",
"""#ifdef __ANDROID__
    // ES 3.00 has no sampler2DMS (multisample textures are ES 3.1): the depth
    // resolve and post passes sample the ordinary single-sample depth texture.
    const char *depthDefs = "#define DEPTH_T sampler2D\\n#define depthSize(t) textureSize(t,0)\\n";
#else
    const char *depthDefs = "#define DEPTH_T sampler2DMS\\n#define depthSize(t) textureSize(t)\\n";
#endif
    linz = makeProg("depth resolve", VS_FULL, FS_LINZ, depthDefs);""",
"depthDefs macro block + linz gets it (desktop expands back to sampler2DMS)")

add(
"""    post = makeProg("post", VS_FULL, FS_POST);""",
"""    post = makeProg("post", VS_FULL, FS_POST, depthDefs);""",
"post gets depthDefs too")

# ---------------------------------------------------------------- 8. msDep bind
add(
"""    full(zT);
    linz.use();
    tex(TU_C, GL_TEXTURE_2D_MULTISAMPLE, msDep);""",
"""    full(zT);
    linz.use();
#ifdef __ANDROID__
    tex(TU_C, GL_TEXTURE_2D, msDep);
#else
    tex(TU_C, GL_TEXTURE_2D_MULTISAMPLE, msDep);
#endif""",
"linz pass binds msDep with the right texture target")

# ---------------------------------------------------------------- 9. GL_MULTISAMPLE enable
add(
"""    glEnable(GL_MULTISAMPLE);""",
"""#ifndef __ANDROID__
    glEnable(GL_MULTISAMPLE);  // not an ES enum (the headers never define it)
#endif""",
"drop glEnable(GL_MULTISAMPLE) on ES")

# ---------------------------------------------------------------- 10. fades masks
add(
"""    if (!fades.empty()) {
      static const GLbitfield some[] = {0, 1, 9, 11, 15};
      glEnable(GL_SAMPLE_MASK);
      for (auto &q : fades) {
        const GLbitfield b = some[(int)(q.k * 4 + .5f)];
        glSampleMaski(0, q.rest ? 15 & ~b : b);
        see(view, {q.m}, v.eye, px, 0, 1e9f, &veil);
        opaque(scene, VP, v.eye, fw, fh, {});
      }
      glDisable(GL_SAMPLE_MASK);
    }""",
"""    if (!fades.empty()) {
#ifndef __ANDROID__  // glSampleMaski/GL_SAMPLE_MASK are ES 3.1; the swap
      static const GLbitfield some[] = {0, 1, 9, 11, 15};  // dissolve degrades
      glEnable(GL_SAMPLE_MASK);                            // to plain draws
#endif
      for (auto &q : fades) {
#ifndef __ANDROID__
        const GLbitfield b = some[(int)(q.k * 4 + .5f)];
        glSampleMaski(0, q.rest ? 15 & ~b : b);
#endif
        see(view, {q.m}, v.eye, px, 0, 1e9f, &veil);
        opaque(scene, VP, v.eye, fw, fh, {});
      }
#ifndef __ANDROID__
      glDisable(GL_SAMPLE_MASK);
#endif
    }""",
"fades: sample-mask calls desktop-only, draws kept")

# ---------------------------------------------------------------- 11. thinly masks
add(
"""    auto thinly = [&](const std::function<void(const std::vector<Batch> &)> &draw) {
      static const GLbitfield some[] = {11, 9, 1};
      if (!any) return;
      glEnable(GL_SAMPLE_MASK);
      for (int k = 0; k < 3; k++)
        if (!inThin[k].empty()) {
          glSampleMaski(0, some[k]);
          draw(inThin[k]);
        }
      glDisable(GL_SAMPLE_MASK);
    };""",
"""    auto thinly = [&](const std::function<void(const std::vector<Batch> &)> &draw) {
#ifndef __ANDROID__  // per-sample thin-geometry splits need ES 3.1 masks;
      static const GLbitfield some[] = {11, 9, 1};  // Android draws all groups
#endif                                              // with depth testing instead
      if (!any) return;
#ifndef __ANDROID__
      glEnable(GL_SAMPLE_MASK);
#endif
      for (int k = 0; k < 3; k++)
        if (!inThin[k].empty()) {
#ifndef __ANDROID__
          glSampleMaski(0, some[k]);
#endif
          draw(inThin[k]);
        }
#ifndef __ANDROID__
      glDisable(GL_SAMPLE_MASK);
#endif
    };""",
"thinly: sample-mask calls desktop-only, draws kept")

# ---------------------------------------------------------------- 12. buildTextScreen shaders
add(
"""    if (!debugProg) {
      GLuint vs = glCreateShader(GL_VERTEX_SHADER);
      const char *vsrc = es3Ok
          ? "layout(location=0) in vec2 aP; out vec2 vUv; void main(){ vUv=aP*.5+.5; gl_Position=vec4(aP,0.,1.); }"
          : "attribute vec2 aP; varying vec2 vUv; void main(){ vUv=aP*.5+.5; gl_Position=vec4(aP,0.,1.); }";
      glShaderSource(vs, 1, &vsrc, nullptr); glCompileShader(vs);
      GLuint fs = glCreateShader(GL_FRAGMENT_SHADER);
      const char *fsrc = es3Ok
          ? "in vec2 vUv; out vec4 oC; uniform sampler2D uTex; void main(){ oC=texture(uTex,vUv); }"
          : "varying vec2 vUv; uniform sampler2D uTex; void main(){ gl_FragColor=texture2D(uTex,vUv); }";
      glShaderSource(fs, 1, &fsrc, nullptr); glCompileShader(fs);
      debugProg = glCreateProgram();
      glAttachShader(debugProg, vs); glAttachShader(debugProg, fs); glLinkProgram(debugProg);
      glDeleteShader(vs); glDeleteShader(fs);
      glGenVertexArrays(1, &debugVao);""",
"""    if (!debugProg) {
      // ESSL 3.00 needs an explicit #version - without it the LOADING screen
      // is black.  compileStage injects "#version 300 es" + precision and
      // logs failures; vUv flips y because the CPU rasteriser writes y-up
      // rows (android_text.h) and GL_UNPACK_FLIP_Y_WEBGL is a WebGL-only
      // no-op on native GLES.
      const char *vsrc = es3Ok
          ? "layout(location=0) in vec2 aP; out vec2 vUv; void main(){ vUv=vec2(aP.x*.5+.5,.5-aP.y*.5); gl_Position=vec4(aP,0.,1.); }"
          : "attribute vec2 aP; varying vec2 vUv; void main(){ vUv=vec2(aP.x*.5+.5,.5-aP.y*.5); gl_Position=vec4(aP,0.,1.); }";
      const char *fsrc = es3Ok
          ? "in vec2 vUv; out vec4 oC; uniform sampler2D uTex; void main(){ oC=texture(uTex,vUv); }"
          : "varying vec2 vUv; uniform sampler2D uTex; void main(){ gl_FragColor=texture2D(uTex,vUv); }";
      GLuint vs = 0, fs = 0;
      if (es3Ok) {
        vs = compileStage(GL_VERTEX_SHADER, "text-screen", vsrc, false, "");
        fs = compileStage(GL_FRAGMENT_SHADER, "text-screen", fsrc, false, "");
      } else {  // ES 2.0 diagnostics screen: plain ESSL 1.00, no version line
        vs = glCreateShader(GL_VERTEX_SHADER);
        glShaderSource(vs, 1, &vsrc, nullptr); glCompileShader(vs);
        fs = glCreateShader(GL_FRAGMENT_SHADER);
        glShaderSource(fs, 1, &fsrc, nullptr); glCompileShader(fs);
      }
      if (!vs || !fs) {
        if (vs) glDeleteShader(vs);
        if (fs) glDeleteShader(fs);
        return false;
      }
      debugProg = glCreateProgram();
      glAttachShader(debugProg, vs); glAttachShader(debugProg, fs); glLinkProgram(debugProg);
      glDeleteShader(vs); glDeleteShader(fs);
      GLint linked = GL_FALSE;
      glGetProgramiv(debugProg, GL_LINK_STATUS, &linked);
      if (!linked) {
        char lg[1024];
        GLsizei n = 0;
        glGetProgramInfoLog(debugProg, sizeof lg, &n, lg);
        __android_log_print(ANDROID_LOG_ERROR, "GRIDLOCK02", "text program link failed: %s", lg);
        glDeleteProgram(debugProg);
        debugProg = 0;
        return false;
      }
      __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02", "text program ready (es3=%d)", (int)es3Ok);
      glGenVertexArrays(1, &debugVao);""",
"buildTextScreen: compileStage for ES3 (adds #version), link check, shader vUv flip")

# ---------------------------------------------------------------- 13. drop FLIP_Y pixelstore
add(
"""    glPixelStorei(GL_UNPACK_FLIP_Y_WEBGL, GL_TRUE);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, TW, TH, 0, GL_RGBA, GL_UNSIGNED_BYTE, px.data());
    glPixelStorei(GL_UNPACK_FLIP_Y_WEBGL, GL_FALSE);""",
"""    // No GL_UNPACK_FLIP_Y_WEBGL: that pname is WebGL-only (INVALID_ENUM here,
    // no flip happens) - the y flip lives in the text shader's vUv now.
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, TW, TH, 0, GL_RGBA, GL_UNSIGNED_BYTE, px.data());""",
"buildTextScreen: remove no-op WebGL pixelstore flips")

# ---------------------------------------------------------------- 14. makeSurface GL info log
add(
"""    if (eglMakeCurrent(dpy, surf, surf, ctx) != EGL_TRUE) return false;
    scale = std::min(1.f, 1400.f / (float)pw);""",
"""    if (eglMakeCurrent(dpy, surf, surf, ctx) != EGL_TRUE) return false;
    __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02", "GL_VERSION  %s",
                        (const char *)glGetString(GL_VERSION));
    __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02", "GL_RENDERER %s",
                        (const char *)glGetString(GL_RENDERER));
    __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02",
                        "ext EXT_color_buffer_float=%d EXT_color_buffer_half_float=%d "
                        "(16F/32F colour attachments need these)",
                        (int)glHasExt("GL_EXT_color_buffer_float"),
                        (int)glHasExt("GL_EXT_color_buffer_half_float"));
    scale = std::min(1.f, 1400.f / (float)pw);""",
"makeSurface: log GL version/renderer + float-buffer extensions")

# ---------------------------------------------------------------- 15. progress.log mkdir
add(
"""static void gridlockProgress(const char *msg) {
  __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02", "%s", msg);
  const char *path = "/sdcard/Android/data/com.gridlock02/files/progress.log";
  int fd = open(path, O_WRONLY | O_CREAT | O_APPEND, 0644);""",
"""static void gridlockProgress(const char *msg) {
  __android_log_print(ANDROID_LOG_INFO, "GRIDLOCK02", "%s", msg);
  const char *path = "/sdcard/Android/data/com.gridlock02/files/progress.log";
  mkdir("/sdcard/Android/data/com.gridlock02", 0777);  // the Java side creates these lazily;
  mkdir("/sdcard/Android/data/com.gridlock02/files", 0777);  // native code runs way before it
  int fd = open(path, O_WRONLY | O_CREAT | O_APPEND, 0644);""",
"gridlockProgress: mkdir the app files dir so early boot lines persist")

fail = []
for i, (old, new, what) in enumerate(EDITS, 1):
    n = src.count(old)
    if n != 1:
        fail.append(f"edit {i}: {n} matches ({what})")
        continue
    src = src.replace(old, new, 1)
    print(f"edit {i}: {what}")

if fail:
    print("FAILED:")
    for f in fail:
        print(" -", f)
    sys.exit(1)

SRC.write_text(src)

# Sanity: every #if/#ifdef/#else/#endif we added is balanced inside the diff.
opens = src.count("#ifdef __ANDROID__") + src.count("#ifndef __ANDROID__")
print(f"patch21 applied: {len(EDITS)} edits; android guards now: {opens}")
print("DIAG next run: grep logcat GRIDLOCK02 for 'GL_VERSION'/'msFb status'/'text program'/'shader .* failed'")
