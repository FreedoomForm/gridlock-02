#!/usr/bin/env python3
"""patch25: sub-phase marks inside render()'s scene section + scene-info log.

The phase data from run 51549619054 showed the whole 44-133s of a warm
iteration sits between ph("scene")'s start (render entry) and its mark:
environment/cull/shadow/mirror/main are still indistinguishable.  These
four marks split that window; two Android-only info lines report defN,
instance/fade counts and whether the mirror pass ran.

Asserts a single exact match per replacement, rejects NULs, expects
75688 -> 75699 lines.  Run from the repo root.
"""
import sys

P = "gridlock.cpp"
s = open(P, "r", encoding="utf-8", newline="").read()
orig_lines = s.count("\n")

EDITS = [
    # env: environment/lights/sortInsts (CPU frame setup).
    (
        "    lights.clear();\n    sortInsts();\n",
        "    lights.clear();\n    sortInsts();\n"
        "#ifdef __ANDROID__\n"
        "    __android_log_print(ANDROID_LOG_INFO, \"GRIDLOCK02\", \"  scene-info defN=%d insts=%zu fades=%zu\",\n"
        "                          defN, insts.size(), fades.size());\n"
        "#endif\n"
        "    ph(\"env\");\n",
    ),
    # cull: picks + UBO/texture binds (info: mirror/lit, known by now).
    (
        "    tex(TU_REFL, GL_TEXTURE_2D, noise);\n\n    glEnable(GL_DEPTH_TEST);\n",
        "    tex(TU_REFL, GL_TEXTURE_2D, noise);\n\n"
        "#ifdef __ANDROID__\n"
        "    __android_log_print(ANDROID_LOG_INFO, \"GRIDLOCK02\", \"  scene-info mirror=%d lit=%d\", (int)mirror, (int)lit);\n"
        "#endif\n"
        "    ph(\"cull\");\n"
        "    glEnable(GL_DEPTH_TEST);\n",
    ),
    # shadow: cascade casts + the rain-roof pass.
    (
        "    tex(TU_E, GL_TEXTURE_2D, roofTex);\n",
        "    tex(TU_E, GL_TEXTURE_2D, roofTex);\n    ph(\"shadow\");\n",
    ),
    # mirror: the puddle reflection pass (no-op mark when it did not run).
    (
        "    // main view\n    const float fw = (float)W, fh = (float)H;\n",
        "    ph(\"mirror\");\n    // main view\n    const float fw = (float)W, fh = (float)H;\n",
    ),
]

for i, (old, new) in enumerate(EDITS, 1):
    n = s.count(old)
    if n != 1:
        sys.exit(f"edit {i}: expected 1 match, found {n}")
    s = s.replace(old, new, 1)

if "\x00" in s:
    sys.exit("NUL byte in output - aborting")
new_lines = s.count("\n")
if new_lines != orig_lines + 11:
    sys.exit(f"line delta wrong: {orig_lines} -> {new_lines} (expected +11)")

open(P, "w", encoding="utf-8", newline="").write(s)
print(f"OK: {orig_lines} -> {new_lines} lines, {len(EDITS)} edits")
