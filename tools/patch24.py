#!/usr/bin/env python3
"""patch24: per-phase frame timing in Renderer::render + show/rest split in warm.

All replacements assert an exact single match; the file must stay plain text
(no NULs) and land at exactly 75690 lines. Run from the repo root.
"""
import sys

P = "gridlock.cpp"
s = open(P, "r", encoding="utf-8", newline="").read()
orig_lines = s.count("\n")

EDITS = [
    # 1. render() header: phase-timing lambda (no-op on desktop).
    (
        "  void render(const View &v, vec3 focus, GLuint outFb, int outW, int outH) {\n    clockStart();\n",
        "  void render(const View &v, vec3 focus, GLuint outFb, int outW, int outH) {\n"
        "    clockStart();\n"
        "#ifdef __ANDROID__\n"
        "    // Per-phase wall-clock marks (cumulative from entry): which part of the\n"
        "    // frame actually costs what under SwiftShader.\n"
        "    auto pt0 = std::chrono::steady_clock::now();\n"
        "    auto ph = [&](const char *n) {\n"
        "      glFinish();\n"
        "      __android_log_print(ANDROID_LOG_INFO, \"GRIDLOCK02\", \"  phase %s %lldms\", n,\n"
        "                          (long long)std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - pt0).count());\n"
        "    };\n"
        "#else\n"
        "    auto ph = [](const char *) {};\n"
        "#endif\n",
    ),
    # 2. end of the scene section, before depth/linz.
    (
        "    auto tri = [] { glDrawArrays(GL_TRIANGLES, 0, 3); };\n    full(zT);\n",
        "    auto tri = [] { glDrawArrays(GL_TRIANGLES, 0, 3); };\n    ph(\"scene\");\n    full(zT);\n",
    ),
    # 3. end of linz/ssr/air/copy, before the meter.
    (
        "      full(eyeT);\n      common(meter, v.eye, 1, 1);\n",
        "      ph(\"postz\");\n      full(eyeT);\n      common(meter, v.eye, 1, 1);\n",
    ),
    # 4. meter done, before AO.
    (
        "    full(aoT);\n    common(ao, v.eye, (float)aoT.w, (float)aoT.h);\n",
        "    ph(\"meter\");\n    full(aoT);\n    common(ao, v.eye, (float)aoT.w, (float)aoT.h);\n",
    ),
    # 5. AO+blur done, before the bloom chain.
    (
        "    down.use();\n    for (int i = 0; i < BL; i++) {\n",
        "    ph(\"ao\");\n    down.use();\n    for (int i = 0; i < BL; i++) {\n",
    ),
    # 6. bloom done, before the final post pass at surface resolution.
    (
        "    glBindFramebuffer(GL_FRAMEBUFFER, outFb);\n    glViewport(0, 0, outW, outH);\n",
        "    ph(\"bloom\");\n    glBindFramebuffer(GL_FRAMEBUFFER, outFb);\n    glViewport(0, 0, outW, outH);\n",
    ),
    # 7. post done, before the frame timer stops.
    (
        "    tri();\n    clockStop();\n",
        "    tri();\n    ph(\"post\");\n    clockStop();\n",
    ),
    # 8. warm: mark the moment show() returns.
    (
        "#ifdef __ANDROID__\n      auto wt0 = std::chrono::steady_clock::now();\n#endif\n      show((k + 1.f) / (2 * FM_N));\n",
        "#ifdef __ANDROID__\n      auto wt0 = std::chrono::steady_clock::now();\n#endif\n"
        "      show((k + 1.f) / (2 * FM_N));\n"
        "#ifdef __ANDROID__\n      auto wt1 = std::chrono::steady_clock::now();\n#endif\n",
    ),
    # 9. warm: split the per-iteration log into show vs the rest.
    (
        "#ifdef __ANDROID__\n      glFinish();\n"
        "      __android_log_print(ANDROID_LOG_INFO, \"GRIDLOCK02\", \"warm k=%d iter=%lldms\", k,\n"
        "                          (long long)std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - wt0).count());\n"
        "#endif\n",
        "#ifdef __ANDROID__\n      glFinish();\n      auto wt2 = std::chrono::steady_clock::now();\n"
        "      __android_log_print(ANDROID_LOG_INFO, \"GRIDLOCK02\", \"warm k=%d show=%lldms rest=%lldms total=%lldms\", k,\n"
        "                          (long long)std::chrono::duration_cast<std::chrono::milliseconds>(wt1 - wt0).count(),\n"
        "                          (long long)std::chrono::duration_cast<std::chrono::milliseconds>(wt2 - wt1).count(),\n"
        "                          (long long)std::chrono::duration_cast<std::chrono::milliseconds>(wt2 - wt0).count());\n"
        "#endif\n",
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
if new_lines != orig_lines + 24:
    sys.exit(f"line delta wrong: {orig_lines} -> {new_lines} (expected +24)")

open(P, "w", encoding="utf-8", newline="").write(s)
print(f"OK: {orig_lines} -> {new_lines} lines, {len(EDITS)} edits")
