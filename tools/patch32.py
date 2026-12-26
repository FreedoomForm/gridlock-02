#!/usr/bin/env python3
"""patch32: stop the phone hanging at LOADING NN% inside Renderer::init.

Two real crash-report trails proved the hang sits inside initGame(), whose
progress marks stop at an arbitrary point ("compile P_BASE", or the old
unmarked 35%):  initGame() runs INSIDE the APP_CMD_INIT_WINDOW handler, so
while it works the glue thread never drains the event queue.  When the user
switches away (they were sending screenshots!) or the display sleeps, the
system's TERM_WINDOW sits unprocessed and every further loading-screen
eglSwapBuffers() feeds a buffer queue nobody consumes - the swap never
returns and progress.log freezes at the last mark.  Position varies with
wherever the app happened to be when the window died.

Android-only fixes (desktop untouched):

  * pumpBootEvents(): loading() drains main-loop commands between shader
    compiles (never inside one).  A TERM_WINDOW during init no longer
    tears the surface out from under the compiler - windowLost defers it:
    swaps stop (loading/frame check the flag), the GL context stays alive
    so the remaining programs still compile, and the next INIT_WINDOW
    rebuilds the surface (makeSurface clears the flag).
  * ANativeActivity_setWindowFlags(KEEP_SCREEN_ON): the loader outlives
    the screen timeout; a game holds the screen anyway.
  * "done" marks after every compile, so a future stall is told apart
    instantly: trail ends "compile X" = inside glCompileShader/glLinkProgram,
    ends "X done" = the swap after it.
  * GL_RENDERER recorded once into progress.log for driver forensics.

Asserts single exact matches, rejects NULs, computes the line delta from the
edit list and checks it against the final file.
"""
import sys

PATH = "gridlock.cpp"

E = []  # (old, new)


def edit(old, new):
    E.append((old, new))


# 1. Hold the screen on for the whole activity lifetime.
edit(
    """  androidWindow.capturePreviousRun();  // before any progress.log write
  gridlockProgress("android_main entered");""",
    """  androidWindow.capturePreviousRun();  // before any progress.log write
  // Hold the screen on: a loader that outlives the screen timeout kept
  // swapping into a queue nothing drained - the hang behind every
  // "LOADING NN%" report.  A game keeps the display on anyway.
  ANativeActivity_setWindowFlags(app->activity, 0x00000080 /* AWINDOW_FLAG_KEEP_SCREEN_ON */, 0);
  gridlockProgress("android_main entered");""",
)

# 2. Second lambda: post-compile marks (gridlockProgress is Android-only, so
#    the desktop build gets an empty no-op just like mark).
edit(
    """    auto mark = [](const char *n) { gridlockProgress((std::string("compile ") + n).c_str()); };
#else
    auto mark = [](const char *) {};
#endif""",
    """    auto mark = [](const char *n) { gridlockProgress((std::string("compile ") + n).c_str()); };
    auto done = [](const char *n) { gridlockProgress((std::string(n) + " done").c_str()); };
#else
    auto mark = [](const char *) {};
    auto done = [](const char *) {};
#endif""",
)

# 3. The event pump, placed right before onCmd.
edit(
    "  void onCmd(int32_t cmd) {",
    """  // Drain lifecycle commands that queued up while initGame() blocked the
  // glue thread.  Without this a TERM_WINDOW (user switched away, display
  // slept) stays unprocessed and the loading screen keeps swapping into a
  // buffer queue nothing drains: eglSwapBuffers never returns - exactly the
  // hang frozen in every crash report.  Only main-loop commands are
  // handled; input stays queued (a touch must not reach a half-built game).
  void pumpBootEvents() {
    for (;;) {
      int fd = -1, events = 0;
      android_poll_source *source = nullptr;
      int id = ALooper_pollOnce(0, &fd, &events, (void **)&source);
      if (id < 0) return;  // nothing pending
      if (!source || !source->process) continue;
      if (source->id != 1) return;  // LOOPER_ID_MAIN = 1; leave input queued
      source->process(app, source);
    }
  }
  void onCmd(int32_t cmd) {""",
)

# 4. The deferred-window flag, next to quit.
edit(
    """  bool quit = false;
  void frame() {""",
    """  bool quit = false;
  // TERM_WINDOW arrived while initGame() still ran: the window is gone but
  // the context is alive; swaps must stop until INIT_WINDOW rebuilds the
  // surface (makeSurface clears this on success).
  bool windowLost = false;
  void frame() {""",
)

# 5. TERM_WINDOW: defer the destroy during init, normal destroy afterwards.
edit(
    "      case APP_CMD_TERM_WINDOW: destroySurface(); break;",
    """      case APP_CMD_TERM_WINDOW:
        // initGame() runs inside the INIT_WINDOW handler; if the window
        // dies mid-load, destroying the surface now would kill every later
        // compile, and swapping afterwards blocks forever.  Defer it: stop
        // swapping (loading/frame check windowLost) and let the next
        // INIT_WINDOW rebuild the surface; the context stays valid so the
        // remaining shaders still compile.
        if (!ready) windowLost = true;
        else destroySurface();
        break;""",
)

# 6. loading(): pump first (resume may arrive here), then never swap into a
#    dead window or while paused.
edit(
    """  void loading(float k) {
    if (surf == EGL_NO_SURFACE) return;
    if (bootMode) {""",
    """  void loading(float k) {
    if (surf == EGL_NO_SURFACE) return;
    pumpBootEvents();  // may rebuild the surface (resume) or set windowLost
    if (windowLost || paused) return;
    if (bootMode) {""",
)

# 7. frame(): a deferred-lost window must not be swapped into either.
edit(
    """  void frame() {
    if (debugMode) { drawDebug(); eglSwapBuffers(dpy, surf); return; }""",
    """  void frame() {
    if (windowLost) return;  // window gone mid-init: never swap into it
    if (debugMode) { drawDebug(); eglSwapBuffers(dpy, surf); return; }""",
)

# 8. makeSurface success: swaps are safe again, and record the GPU once.
edit(
    """    scale = std::min(1.f, 1400.f / (float)pw);
    R.budget = 13.5f;
    return true;""",
    """    scale = std::min(1.f, 1400.f / (float)pw);
    R.budget = 13.5f;
    windowLost = false;  // fresh surface on the current window: swaps are safe
    static bool rendererLogged = false;
    if (!rendererLogged) {
      rendererLogged = true;
      const char *gr = (const char *)glGetString(GL_RENDERER);
      if (gr) gridlockProgress((std::string("GL_RENDERER ") + gr).c_str());
    }
    return true;""",
)

# 9. Family loop: one done-mark after both scene/low compiles.
edit(
    r"""      if (f != FM_PANE) low[f] = makeProg(fam[f], VS_SCENE, FS_SCENE, d + "#define LOW\n#define MIRROR\n");""",
    r"""      if (f != FM_PANE) low[f] = makeProg(fam[f], VS_SCENE, FS_SCENE, d + "#define LOW\n#define MIRROR\n");
      done(fam[f]);""",
)

# 10..26. done-mark after each remaining program.
for line, name in [
    ('    depth = makeProg("depth", VS_SCENE, "void main(){}", "", false, false);', "depth"),
    ('    depthCut = makeProg("depth cut-out", VS_SCENE, FS_DEPTH, std::string("#define CUTDEPTH\\n") + LEAF_GLSL, false, false);', "depth cut-out"),
    ('    sky = makeProg("sky", VS_FULL, FS_SKY);', "sky"),
    ('    part = makeProg("particles", VS_PART, FS_PART, "", true);', "particles"),
    ('    rainP = makeProg("rain", VS_RAIN, FS_RAIN, "", true);', "rain"),
    ('    linz = makeProg("depth resolve", VS_FULL, FS_LINZ, depthDefs);', "depth resolve"),
    ('    ssr = makeProg("reflections", VS_FULL, FS_SSR);', "reflections"),
    ('    ssrMix = makeProg("reflection mix", VS_FULL, FS_SSRMIX);', "reflection mix"),
    ('    air = makeProg("air light", VS_FULL, FS_AIR);', "air light"),
    ('    copy = makeProg("copy", VS_FULL, FS_COPY);', "copy"),
    ('    meter = makeProg("exposure meter", VS_FULL, FS_METER);', "exposure meter"),
    ('    ao = makeProg("ao", VS_FULL, FS_AO);', "ao"),
    ('    blur = makeProg("blur", VS_FULL, FS_BLUR);', "blur"),
    ('    down = makeProg("down", VS_FULL, FS_DOWN);', "down"),
    ('    up = makeProg("up", VS_FULL, FS_UP);', "up"),
    ('    post = makeProg("post", VS_FULL, FS_POST, depthDefs);', "post"),
    ('    ui = makeProg("ui", VS_UI, FS_UI, "", false, false);', "ui"),
]:
    edit(line, line + '\n    done("%s");' % name)

# 27..29. done-mark after each generated texture.
for call, name in [
    ("    makeWear();", "wear texture"),
    ("    makeWaves();", "wave texture"),
    ("    makeLeaves();", "leaf texture"),
]:
    edit(call, call + '\n    done("%s");' % name)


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
    # Every piece of the diagnosis must be present exactly where it belongs.
    for marker in (
        "ANativeActivity_setWindowFlags",
        "AWINDOW_FLAG_KEEP_SCREEN_ON",
        "void pumpBootEvents()",
        "if (source->id != 1) return;",
        "bool windowLost = false;",
        "if (!ready) windowLost = true;",
        "pumpBootEvents();  // may rebuild the surface",
        "if (windowLost || paused) return;",
        "if (windowLost) return;",
        "windowLost = false;  // fresh surface",
        "GL_RENDERER ",
        "done(fam[f]);",
        'done("depth");',
        'done("wear texture");',
        "auto done = [](const char *n)",
    ):
        assert text.count(marker) >= 1, "missing marker: " + marker
    assert text.count("done(") == 26, "expected 21 done-calls + 5 pre-existing PU_ calls, got %d" % text.count("done(")
    print("OK: %d -> %d lines, %d edits, delta %+d" % (before, after, len(E), expect_delta))


if __name__ == "__main__":
    sys.exit(main())
