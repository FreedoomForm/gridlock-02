p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

old = '''    const char *names[] = {F_COND, F_MARK, F_VCR};
    int cx = 4, cy = 4, row = 0;
    for (int f = 0; f < T_COUNT; f++) {
      CFStringRef s = CFStringCreateWithCString(nullptr, names[f], kCFStringEncodingUTF8);
      CTFontRef ft = CTFontCreateWithName(s, BAKE, nullptr);
      CFRelease(s);
      cap[f] = (float)CTFontGetCapHeight(ft) / BAKE;
      for (int c = 32; c < 127; c++) {
        UniChar u = (UniChar)c;
        CGGlyph gg;
        CTFontGetGlyphsForCharacters(ft, &u, &gg, 1);
        CGRect b;
        CGSize ad;
        CTFontGetBoundingRectsForGlyphs(ft, kCTFontOrientationHorizontal, &gg, &b, 1);
        CTFontGetAdvancesForGlyphs(ft, kCTFontOrientationHorizontal, &gg, &ad, 1);
        int w = (int)ceil(b.size.width) + 6, h = (int)ceil(b.size.height) + 6;
        if (cx + w + 4 > N) {
          cx = 4;
          cy += row + 4;
          row = 0;
        }
        CGPoint p{cx + 3 - b.origin.x, cy + 3 - b.origin.y};
        CTFontDrawGlyphs(ft, &gg, &p, 1, g);
        gl[f][c - 32] = {(float)cx / N,
                         (float)(N - cy - h) / N,
                         (float)(cx + w) / N,
                         (float)(N - cy) / N,
                         w / BAKE,
                         h / BAKE,
                         (float)(b.origin.x - 3) / BAKE,
                         (float)(b.origin.y - 3) / BAKE,
                         (float)ad.width / BAKE};
        cx += w + 4;
        row = std::max(row, h);
      }
      CFRelease(ft);
    }'''
new = '''    int cx = 4, cy = 4, row = 0;
#ifdef __ANDROID__
    // One stroke font stands in for all three faces; the HUD does not tell.
    const float scale = BAKE / 6.f;
    for (int f = 0; f < T_COUNT; f++) {
      cap[f] = .72f;
      for (int c = 32; c < 127; c++) {
        float minx, miny, maxx, maxy;
        strokeFontBounds(c, minx, miny, maxx, maxy);
        int w = (int)ceil((maxx - minx) * scale) + 6, h = (int)ceil((maxy - miny) * scale) + 6;
        if (cx + w + 4 > N) {
          cx = 4;
          cy += row + 4;
          row = 0;
        }
        CGContextSetRGBStrokeColor(g, 1, 1, 1, 1);
        drawStrokeGlyph(g, c, cx + 3 - minx * scale, cy + 3 - miny * scale, scale, 1.05f * scale);
        gl[f][c - 32] = {(float)cx / N,
                         (float)(N - cy - h) / N,
                         (float)(cx + w) / N,
                         (float)(N - cy) / N,
                         w / BAKE,
                         h / BAKE,
                         (float)(minx * scale - 3) / BAKE,
                         (float)(miny * scale - 3) / BAKE,
                         (float)(strokeFontAdv(c) * scale) / BAKE};
        cx += w + 4;
        row = std::max(row, h);
      }
    }
#else
    const char *names[] = {F_COND, F_MARK, F_VCR};
    for (int f = 0; f < T_COUNT; f++) {
      CFStringRef s = CFStringCreateWithCString(nullptr, names[f], kCFStringEncodingUTF8);
      CTFontRef ft = CTFontCreateWithName(s, BAKE, nullptr);
      CFRelease(s);
      cap[f] = (float)CTFontGetCapHeight(ft) / BAKE;
      for (int c = 32; c < 127; c++) {
        UniChar u = (UniChar)c;
        CGGlyph gg;
        CTFontGetGlyphsForCharacters(ft, &u, &gg, 1);
        CGRect b;
        CGSize ad;
        CTFontGetBoundingRectsForGlyphs(ft, kCTFontOrientationHorizontal, &gg, &b, 1);
        CTFontGetAdvancesForGlyphs(ft, kCTFontOrientationHorizontal, &gg, &ad, 1);
        int w = (int)ceil(b.size.width) + 6, h = (int)ceil(b.size.height) + 6;
        if (cx + w + 4 > N) {
          cx = 4;
          cy += row + 4;
          row = 0;
        }
        CGPoint p{cx + 3 - b.origin.x, cy + 3 - b.origin.y};
        CTFontDrawGlyphs(ft, &gg, &p, 1, g);
        gl[f][c - 32] = {(float)cx / N,
                         (float)(N - cy - h) / N,
                         (float)(cx + w) / N,
                         (float)(N - cy) / N,
                         w / BAKE,
                         h / BAKE,
                         (float)(b.origin.x - 3) / BAKE,
                         (float)(b.origin.y - 3) / BAKE,
                         (float)ad.width / BAKE};
        cx += w + 4;
        row = std::max(row, h);
      }
      CFRelease(ft);
    }
#endif'''
rep(old, new)
open(p, 'w').write(s)
print('UI::init ok')
