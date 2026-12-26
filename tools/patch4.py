p = 'tools/gen_android_text.py'
s = open(p).read()
old = 'static inline void CGContextSetGrayFillColor(CgCtx *g, float v) { g->fill = {v, v, v, 1}; }'
assert old in s
s = s.replace(old, 'static inline void CGContextSetGrayFillColor(CgCtx *g, float v, float a = 1) { g->fill = {v, v, v, a}; }', 1)
open(p, 'w').write(s)
print('gen fixed')

p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# Ink::bake: Android font loop (stroke font instead of CTFont).
start = s.index('    static const char *names[FN_N] = {"HelveticaNeue-CondensedBold"')
end = s.index('    for (int i = 0; i < IC_N; i++) {')
old_loop = s[start:end]
android_loop = '''    static const float E[FN_N] = {60, 64, 104, 76, 80, 52}, RM[FN_N] = {11, 10, 15, 12, 13, 9};
#ifdef __ANDROID__
    for (int f = 0; f < FN_N; f++) {
      em[f] = E[f];
      rim[f] = RM[f];
      cap[f] = .72f;
      for (int c = 32; c < 127; c++) {
        int k = f == FN_STEN && c >= 'a' && c <= 'z' ? c - 32 : c;
        float minx, miny, maxx, maxy;
        strokeFontBounds(k, minx, miny, maxx, maxy);
        Glyph &o = gl[f][c - 32];
        float e = E[f] * SS, r = RM[f] * SS, sc = e / 6.f;
        o.adv = strokeFontAdv(k) / 6.f;
        if (c == 32 || k != c) continue;
        Job j;
        j.w = (int)ceil(((maxx - minx) * sc + 2 * r) / SS) + 1;
        j.h = (int)ceil(((maxy - miny) * sc + 2 * r) / SS) + 1;
        j.rim = RM[f];
        j.out = &o;
        o.w = j.w / E[f];
        o.h = j.h / E[f];
        o.ox = (minx * sc - r) / e;
        o.oy = (miny * sc - r) / e;
        const float px = r - minx * sc, py = r - miny * sc;
        const CGRect bb = CGRectMake(minx * sc, miny * sc, (maxx - minx) * sc, (maxy - miny) * sc);
        j.draw = [=](CGContextRef g) {
          CGContextSetRGBStrokeColor(g, 1, 1, 1, 1);
          drawStrokeGlyph(g, k, px, py, sc, 1.05f * sc);
          if (f == FN_STEN) bridges(g, (char)c, bb, e);
        };
        job.push_back(j);
      }
    }
#else
''' + old_loop[len('    static const char *names[FN_N]'):] if False else None
# Build the #else body from the original loop, minus its first two lines (names/E) which are duplicated above.
body = old_loop
first_nl = body.index('\n')
second_nl = body.index('\n', first_nl + 1)
body = body[second_nl + 1:]
android_loop = '''    static const float E[FN_N] = {60, 64, 104, 76, 80, 52}, RM[FN_N] = {11, 10, 15, 12, 13, 9};
#ifdef __ANDROID__
    for (int f = 0; f < FN_N; f++) {
      em[f] = E[f];
      rim[f] = RM[f];
      cap[f] = .72f;
      for (int c = 32; c < 127; c++) {
        int k = f == FN_STEN && c >= 'a' && c <= 'z' ? c - 32 : c;
        float minx, miny, maxx, maxy;
        strokeFontBounds(k, minx, miny, maxx, maxy);
        Glyph &o = gl[f][c - 32];
        float e = E[f] * SS, r = RM[f] * SS, sc = e / 6.f;
        o.adv = strokeFontAdv(k) / 6.f;
        if (c == 32 || k != c) continue;
        Job j;
        j.w = (int)ceil(((maxx - minx) * sc + 2 * r) / SS) + 1;
        j.h = (int)ceil(((maxy - miny) * sc + 2 * r) / SS) + 1;
        j.rim = RM[f];
        j.out = &o;
        o.w = j.w / E[f];
        o.h = j.h / E[f];
        o.ox = (minx * sc - r) / e;
        o.oy = (miny * sc - r) / e;
        const float px = r - minx * sc, py = r - miny * sc;
        const CGRect bb = CGRectMake(minx * sc, miny * sc, (maxx - minx) * sc, (maxy - miny) * sc);
        j.draw = [=](CGContextRef g) {
          CGContextSetRGBStrokeColor(g, 1, 1, 1, 1);
          drawStrokeGlyph(g, k, px, py, sc, 1.05f * sc);
          if (f == FN_STEN) bridges(g, (char)c, bb, e);
        };
        job.push_back(j);
      }
    }
#else
''' + body + '#endif\n'
s = s[:start] + android_loop + s[end:]
# The tail of the old loop had "for (auto f : fonts) CFRelease(f);" - guard it.
rep('''    for (auto f : fonts) CFRelease(f);''',
    '''#ifndef __ANDROID__
    for (auto f : fonts) CFRelease(f);
#endif''')
open(p, 'w').write(s)
print('Ink::bake ok')
