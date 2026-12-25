#!/usr/bin/env python3
"""patch31: name every shader compile in progress.log (Android only).

The phone stalled at LOADING 35% inside Renderer::init (35% = show() after
family f=4; everything after that - scene[FM_PANE], depth, sky, post, all
the textures - runs without a single progress mark).  makeProg has no
loops of its own, so the stall is inside the driver's glCompileShader/
glLinkProgram on one specific program.  Each compile now writes a
"compile <name>" line to progress.log right before it starts, so the
crash-report screen on the next launch names the exact culprit.

Forward-declares gridlockProgress (defined with the Android glue far
below).  macOS: the mark lambda is an empty no-op - behaviour unchanged.

Asserts single exact matches, rejects NULs, expects 75717 -> 75753 lines.
Run from the repo root.
"""
import sys

P = "gridlock.cpp"
s = open(P, "r", encoding="utf-8", newline="").read()
orig_lines = s.count("\n")

EDITS = [
    # 1. forward declaration after <chrono>.
    (
        "#include <chrono>\n",
        "#include <chrono>\n"
        "\n"
        "#ifdef __ANDROID__\n"
        "// Defined with the Android glue at the bottom of this file; declared here\n"
        "// so early init code can leave milestones in progress.log (the on-screen\n"
        "// crash report reads that file back on the next launch).\n"
        "static void gridlockProgress(const char *msg);\n"
        "#endif\n",
    ),
    # 2. Renderer::init head: mark lambda + per-family mark.
    (
        "  void init(const std::function<void(float)> &show) {  // show: told now and then how far it has come, 0 .. 1 of the whole start\n"
        "    static const char *fam[FM_N] = {\"P_BASE\", \"P_GROUND\", \"P_WALL\", \"P_RICH\", \"P_CUT\", \"P_PANE\"};\n"
        "    for (int f = 0; f < FM_N; f++) {\n"
        "      std::string d = std::string(\"#define COLOUR\\n#define \") + fam[f] + \"\\n\" + (f == FM_CUT ? LEAF_GLSL : \"\");\n"
        "      scene[f] = makeProg(fam[f], VS_SCENE, FS_SCENE, d);\n",
        "  void init(const std::function<void(float)> &show) {  // show: told now and then how far it has come, 0 .. 1 of the whole start\n"
        "#ifdef __ANDROID__\n"
        "// Every mark is written to progress.log right before the next driver\n"
        "// compile, so if the phone stalls inside Renderer::init the crash-report\n"
        "// screen on the next launch names the exact program (stuck at 35%).\n"
        "    auto mark = [](const char *n) { gridlockProgress((std::string(\"compile \") + n).c_str()); };\n"
        "#else\n"
        "    auto mark = [](const char *) {};\n"
        "#endif\n"
        "    static const char *fam[FM_N] = {\"P_BASE\", \"P_GROUND\", \"P_WALL\", \"P_RICH\", \"P_CUT\", \"P_PANE\"};\n"
        "    for (int f = 0; f < FM_N; f++) {\n"
        "      std::string d = std::string(\"#define COLOUR\\n#define \") + fam[f] + \"\\n\" + (f == FM_CUT ? LEAF_GLSL : \"\");\n"
        "      mark(fam[f]);\n"
        "      scene[f] = makeProg(fam[f], VS_SCENE, FS_SCENE, d);\n",
    ),
    # 3. marks before every remaining program in Renderer::init.
    (
        "    depth = makeProg(\"depth\", VS_SCENE, \"void main(){}\", \"\", false, false);\n"
        "    depthCut = makeProg(\"depth cut-out\", VS_SCENE, FS_DEPTH, std::string(\"#define CUTDEPTH\\n\") + LEAF_GLSL, false, false);\n"
        "    sky = makeProg(\"sky\", VS_FULL, FS_SKY);\n"
        "    part = makeProg(\"particles\", VS_PART, FS_PART, \"\", true);\n"
        "    rainP = makeProg(\"rain\", VS_RAIN, FS_RAIN, \"\", true);\n",
        "    mark(\"depth\");\n"
        "    depth = makeProg(\"depth\", VS_SCENE, \"void main(){}\", \"\", false, false);\n"
        "    mark(\"depth cut-out\");\n"
        "    depthCut = makeProg(\"depth cut-out\", VS_SCENE, FS_DEPTH, std::string(\"#define CUTDEPTH\\n\") + LEAF_GLSL, false, false);\n"
        "    mark(\"sky\");\n"
        "    sky = makeProg(\"sky\", VS_FULL, FS_SKY);\n"
        "    mark(\"particles\");\n"
        "    part = makeProg(\"particles\", VS_PART, FS_PART, \"\", true);\n"
        "    mark(\"rain\");\n"
        "    rainP = makeProg(\"rain\", VS_RAIN, FS_RAIN, \"\", true);\n",
    ),
    (
        "    linz = makeProg(\"depth resolve\", VS_FULL, FS_LINZ, depthDefs);\n"
        "    ssr = makeProg(\"reflections\", VS_FULL, FS_SSR);\n"
        "    ssrMix = makeProg(\"reflection mix\", VS_FULL, FS_SSRMIX);\n"
        "    air = makeProg(\"air light\", VS_FULL, FS_AIR);\n"
        "    copy = makeProg(\"copy\", VS_FULL, FS_COPY);\n"
        "    meter = makeProg(\"exposure meter\", VS_FULL, FS_METER);\n"
        "    ao = makeProg(\"ao\", VS_FULL, FS_AO);\n"
        "    blur = makeProg(\"blur\", VS_FULL, FS_BLUR);\n"
        "    down = makeProg(\"down\", VS_FULL, FS_DOWN);\n"
        "    up = makeProg(\"up\", VS_FULL, FS_UP);\n"
        "    post = makeProg(\"post\", VS_FULL, FS_POST, depthDefs);\n"
        "    ui = makeProg(\"ui\", VS_UI, FS_UI, \"\", false, false);\n",
        "    mark(\"depth resolve\");\n"
        "    linz = makeProg(\"depth resolve\", VS_FULL, FS_LINZ, depthDefs);\n"
        "    mark(\"reflections\");\n"
        "    ssr = makeProg(\"reflections\", VS_FULL, FS_SSR);\n"
        "    mark(\"reflection mix\");\n"
        "    ssrMix = makeProg(\"reflection mix\", VS_FULL, FS_SSRMIX);\n"
        "    mark(\"air light\");\n"
        "    air = makeProg(\"air light\", VS_FULL, FS_AIR);\n"
        "    mark(\"copy\");\n"
        "    copy = makeProg(\"copy\", VS_FULL, FS_COPY);\n"
        "    mark(\"exposure meter\");\n"
        "    meter = makeProg(\"exposure meter\", VS_FULL, FS_METER);\n"
        "    mark(\"ao\");\n"
        "    ao = makeProg(\"ao\", VS_FULL, FS_AO);\n"
        "    mark(\"blur\");\n"
        "    blur = makeProg(\"blur\", VS_FULL, FS_BLUR);\n"
        "    mark(\"down\");\n"
        "    down = makeProg(\"down\", VS_FULL, FS_DOWN);\n"
        "    mark(\"up\");\n"
        "    up = makeProg(\"up\", VS_FULL, FS_UP);\n"
        "    mark(\"post\");\n"
        "    post = makeProg(\"post\", VS_FULL, FS_POST, depthDefs);\n"
        "    mark(\"ui\");\n"
        "    ui = makeProg(\"ui\", VS_UI, FS_UI, \"\", false, false);\n",
    ),
    # 4. marks before the generated textures.
    (
        "    glGenVertexArrays(1, &emptyVao);\n"
        "    makeWear();\n"
        "    makeWaves();\n"
        "    makeLeaves();\n",
        "    glGenVertexArrays(1, &emptyVao);\n"
        "    mark(\"wear texture\");\n"
        "    makeWear();\n"
        "    mark(\"wave texture\");\n"
        "    makeWaves();\n"
        "    mark(\"leaf texture\");\n"
        "    makeLeaves();\n",
    ),
]

EXPECT_DELTA = 7 + 9 + 5 + 12 + 3  # forward decl, init head, depth block, programs, textures

for i, (old, new) in enumerate(EDITS, 1):
    n = s.count(old)
    if n != 1:
        sys.exit(f"edit {i}: expected 1 match, found {n}")
    s = s.replace(old, new, 1)

if "\x00" in s:
    sys.exit("NUL byte in output - aborting")
new_lines = s.count("\n")
if new_lines != orig_lines + EXPECT_DELTA:
    sys.exit(f"line delta wrong: {orig_lines} -> {new_lines} (expected +{EXPECT_DELTA})")

open(P, "w", encoding="utf-8", newline="").write(s)
print(f"OK: {orig_lines} -> {new_lines} lines, {len(EDITS)} edits")
