import sys
p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# 1. Include the raster/font shim before Paint.
rep('''static const char *F_COND = "HelveticaNeue-CondensedBlack"''',
    '''#ifdef __ANDROID__
#include "android_text.h"  // CGContext/CGRect shim + stroke font (replaces CoreGraphics/CoreText)
#endif

static const char *F_COND = "HelveticaNeue-CondensedBlack"''')

# 2. Paint::text -> stroke font on Android.
start = s.index('  // Centred text, shrunk to fit maxW.')
end = s.index('};\n\nstruct Atlas')
old_text_fn = s[start:end]
new_text_fn = '''  // Centred text, shrunk to fit maxW. align: -1 left, 0 centre, 1 right. outline > 0 draws a stroke behind the fill.
#ifdef __ANDROID__
  void text(const char *str, const char * /*font*/, float size, float x, float y, unsigned c, float maxW = 1e9f, int align = 0, unsigned oc = 0,
            float outline = 0, float rot = 0) {
    // The stroke font is 6 units wide and 6 units tall; size is the cap height in px.
    float scale = size / 6.f;
    float W = 0;
    for (const char *q = str; *q; q++) W += strokeFontAdv((unsigned char)*q) * scale;
    if (W > maxW) scale *= maxW / W, W = maxW;
    CGContextSaveGState(g);
    CGContextTranslateCTM(g, x, y);
    CGContextRotateCTM(g, rot);
    float ox = align < 0 ? 0 : align > 0 ? -W : -W * .5f;
    // Two passes: outline strokes (thicker) behind the fill strokes.
    for (int pass = 0; pass < 2; pass++) {
      if (pass == 0 && outline <= 0) continue;
      vec3 col3 = rgb(pass ? c : oc);
      CGContextSetRGBStrokeColor(g, col3.x, col3.y, col3.z, 1);
      float pen = ox;
      for (const char *q = str; *q; q++) {
        int ch = (unsigned char)*q;
        if (ch >= 32 && ch < 127) drawStrokeGlyph(g, ch, pen, -3.f * scale, scale, pass ? 1.05f * scale : std::max(1.f, outline));
        pen += strokeFontAdv(ch) * scale;
      }
    }
    CGContextRestoreGState(g);
  }
#else
''' + old_text_fn[len('  // Centred text, shrunk to fit maxW.\n'):] + '#endif\n'
s = s[:start] + new_text_fn + s[end:]
print('Paint::text replaced')

# 3. Atlas::turn / finish on Android (no mmap).
rep('''  void turn() {
    page.push_back((uint8_t *)mmap(nullptr, BYTES, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE, -1, 0));
    CGColorSpaceRef cs = CGColorSpaceCreateDeviceRGB();
    ctx.push_back(CGBitmapContextCreate(page.back(), N, N, 8, N * 4, cs, kCGImageAlphaPremultipliedLast));
    CGColorSpaceRelease(cs);
    cx = cy = 4;
    rowH = 0;
  }''',
    '''  void turn() {
#ifdef __ANDROID__
    page.push_back(new uint8_t[BYTES]());  // zeroed; mmap is not available on Android
#else
    page.push_back((uint8_t *)mmap(nullptr, BYTES, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE, -1, 0));
#endif
    CGColorSpaceRef cs = CGColorSpaceCreateDeviceRGB();
    ctx.push_back(CGBitmapContextCreate(page.back(), N, N, 8, N * 4, cs, kCGImageAlphaPremultipliedLast));
    CGColorSpaceRelease(cs);
    cx = cy = 4;
    rowH = 0;
  }''')
rep('''      glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, (GLint)k, N, N, 1, GL_RGBA, GL_UNSIGNED_BYTE, px);
      glFinish();
      CGContextRelease(ctx[k]);
      munmap(px, BYTES);''',
    '''      glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, (GLint)k, N, N, 1, GL_RGBA, GL_UNSIGNED_BYTE, px);
      glFinish();
      CGContextRelease(ctx[k]);
#ifdef __ANDROID__
      delete[] px;
#else
      munmap(px, BYTES);
#endif''')

open(p, 'w').write(s)
print('stage2a ok')
