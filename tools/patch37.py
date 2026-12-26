#!/usr/bin/env python3
"""patch37: split the ink.init() window and route shader errors to the log dir.

The latest user report (old head-display build) ends at "game.init..." with
no "noise ok", so the freeze is inside Game::init's first two calls:
Ink::init() = bake() then makeProg("ink").  bake() is deterministic CPU
rasterisation that already passed on this device, leaving the driver's
compile of VS_INK/FS_INK as the suspect - but the next report must PROVE
the split, not assume it:

  * "bake done"     after bake()          - absent = bake() itself
  * "ink prog done" after makeProg(ink)   - present = later (noise/show)

Also: the shader_error.log writers called gridlock_android_files_dir(),
which is never assigned on Android (deliberately - it feeds Saves::folder()
and must stay empty so the saves subsystem does not switch on mid-port).
The error paths now write to gridlockLogDir directly, so a failed compile
finally leaves a file, on private storage.

Asserts single exact matches, rejects NULs, checks the line delta.
"""
import sys

PATH = "gridlock.cpp"

EDITS = [
    (
        """  void init() {
    bake();
    prog = makeProg("ink", VS_INK, FS_INK, "", false, false);""",
        """  void init() {
    bake();
#ifdef __ANDROID__
    gridlockProgress("bake done");
#endif
    prog = makeProg("ink", VS_INK, FS_INK, "", false, false);
#ifdef __ANDROID__
    gridlockProgress("ink prog done");
#endif""",
    ),
    (
        """      const std::string d = gridlock_android_files_dir();
      if (!d.empty()) {
        FILE *f = fopen((d + "/shader_error.log").c_str(), "a");""",
        """      const std::string d = gridlockLogDir;  // private storage; g_android_files_dir stays empty (it gates saves)
      if (!d.empty()) {
        FILE *f = fopen((d + "/shader_error.log").c_str(), "a");""",
    ),
    (
        """    { const std::string d = gridlock_android_files_dir();
      if (!d.empty()) { FILE *f = fopen((d + "/shader_error.log").c_str(), "a");""",
        """    { const std::string d = gridlockLogDir;  // private storage, see compileStage
      if (!d.empty()) { FILE *f = fopen((d + "/shader_error.log").c_str(), "a");""",
    ),
]


def main():
    with open(PATH, "rb") as f:
        data = f.read()
    assert b"\x00" not in data, "NUL byte found - aborting"
    text = data.decode("utf-8")
    before = text.count("\n") + (0 if text.endswith("\n") else 1)
    expect_delta = sum(n.count("\n") - o.count("\n") for o, n in EDITS)
    for i, (old, new) in enumerate(EDITS, 1):
        c = text.count(old)
        assert c == 1, "edit %d matched %d times:\n%s" % (i, c, old[:200])
        text = text.replace(old, new, 1)
    with open(PATH, "w", encoding="utf-8") as f:
        f.write(text)
    after = text.count("\n") + (0 if text.endswith("\n") else 1)
    assert after == before + expect_delta, (
        "delta %d != expected %d" % (after - before, expect_delta))
    for marker in (
        'gridlockProgress("bake done");',
        'gridlockProgress("ink prog done");',
        "const std::string d = gridlockLogDir;",
    ):
        assert text.count(marker) >= 1, "missing marker: " + marker
    assert text.count("const std::string d = gridlockLogDir;") == 2, "expected both shader-error writers"
    assert text.count("gridlock_android_files_dir();") == 3, "callers must be untouched (Saves etc.)"
    print("OK: %d -> %d lines, %d edits, delta %+d" % (before, after, len(EDITS), expect_delta))


if __name__ == "__main__":
    sys.exit(main())
