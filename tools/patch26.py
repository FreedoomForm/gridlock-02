#!/usr/bin/env python3
"""patch26: seed lite mode + single warm iteration on Android.

Phase data from run 51555018734: env/cull/shadow = 4ms total, but the
puddle mirror pass costs 15.9s (k=0) / 51.9s (k=1) and the main view
14.0s / 40.5s - both grow ~3x between iterations while drawing the same
geometry, i.e. host-side shader/JIT pressure, not pixels.  Renderer's own
lite switch already gates the mirror (`mirrorRect(...) && !lite`) along
with beams and wet-ground reflections, so Android now starts in lite mode
and warms for one iteration only (the second costs 3x the first).

Asserts a single exact match, rejects NULs, expects 75699 -> 75704 lines.
Run from the repo root.
"""
import sys

P = "gridlock.cpp"
s = open(P, "r", encoding="utf-8", newline="").read()
orig_lines = s.count("\n")

EDITS = [
    (
        "    // SwiftShader-class GPUs cannot afford full-size frames: warm runs two\n"
        "    // iterations at 0.45x, then the seeded scale carries into the game loop\n"
        "    // (warm's own cleanup resets R.scale to 1) where pace() keeps adjusting.\n"
        "    game.warm(0, pw, ph, scale * .45f, [this](float k) {\n"
        "      __android_log_print(ANDROID_LOG_INFO, \"GRIDLOCK02\", \"warm %.0f%%\", k * 100.f);\n"
        "      loading(.95f + .05f * k);\n"
        "    }, 2);\n"
        "    R.scale = .45f;\n",
        "    // SwiftShader-class GPUs cannot afford full-size frames or the puddle\n"
        "    // reflection pass: lite mode kills the mirror (15.9s / 51.9s per warm\n"
        "    // iteration in the phase logs) along with beams and wet-ground\n"
        "    // reflections, and one warm iteration suffices - the second costs about\n"
        "    // three times the first as host-side shader/JIT pressure builds.  The\n"
        "    // seeded scale carries into the game loop (warm's cleanup resets\n"
        "    // R.scale to 1) where pace() keeps adjusting it.\n"
        "    R.lite = true;\n"
        "    game.warm(0, pw, ph, scale * .45f, [this](float k) {\n"
        "      __android_log_print(ANDROID_LOG_INFO, \"GRIDLOCK02\", \"warm %.0f%%\", k * 100.f);\n"
        "      loading(.95f + .05f * k);\n"
        "    }, 1);\n"
        "    R.scale = .45f;\n",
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
if new_lines != orig_lines + 5:
    sys.exit(f"line delta wrong: {orig_lines} -> {new_lines} (expected +5)")

open(P, "w", encoding="utf-8", newline="").write(s)
print(f"OK: {orig_lines} -> {new_lines} lines, {len(EDITS)} edits")
