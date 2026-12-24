#!/usr/bin/env python3
"""Generate android_text.h: a CoreGraphics-free text/raster shim for Android.

The stroke font is defined on a 5x7 grid: x in [0,5], y in [-2,6], baseline
y=0, cap height 6, x-height 4. Glyphs are line segments (plus a few "dots"
encoded as small crosses). It backs Paint::text, the UI glyph atlas and the
Ink SDF baking on Android, replacing CTFont/CoreText.
"""
import os

# char -> list of (x1, y1, x2, y2) segments. '.' and ',' are crosses.
G = {}
def d(c, *segs): G[c] = segs

d(' ', )
d('!', (2,6,2,1), (1,-1,3,-1), (2,-2,2,0))
d('"', (1,6,1,4), (4,6,4,4))
d('#', (1,6,1,0), (4,6,4,0), (0,4,5,5), (0,1,5,2))
d('$', (2,7,2,-1), (4,6,1,6), (1,6,1,4), (1,4,4,4), (4,4,4,1), (4,1,1,1), (1,1,1,0))
d('%', (0,6,2,6), (0,6,0,4), (0,4,2,4), (2,6,2,4), (3,2,5,2), (3,2,3,0), (3,0,5,0), (5,2,5,0), (5,6,0,0))
d('&', (4,5,1,5), (1,5,1,3), (1,3,4,3), (4,3,4,1), (4,1,1,1), (1,1,1,0), (3,5,5,5), (3,5,3,3), (5,5,5,3), (5,3,3,3))
d("'", (2,6,2,4))
d('(', (4,6,2,5), (2,5,1,3), (1,3,2,1), (2,1,4,0))
d(')', (1,6,3,5), (3,5,4,3), (4,3,3,1), (3,1,1,0))
d('*', (2,6,3,0), (1,5,4,1), (1,1,4,5))
d('+', (2,0,2,6), (0,3,5,3))
d(',', (2,0,2,-1), (1,-2,3,-2), (2,-3,2,-1))
d('-', (0,3,5,3))
d('.', (1,0,3,0), (2,-1,2,1))
d('/', (5,6,0,0))
d('0', (1,6,4,6), (1,6,1,0), (1,0,4,0), (4,0,4,6), (4,6,1,6), (1,6,4,0))
d('1', (2,6,2,0), (1,6,2,6), (1,0,3,0))
d('2', (1,6,4,6), (4,6,4,3), (4,3,1,3), (1,3,1,0), (1,0,4,0))
d('3', (1,6,4,6), (4,6,4,3), (1,3,4,3), (4,3,4,0), (4,0,1,0))
d('4', (4,6,4,0), (1,5,4,3), (1,3,4,3))
d('5', (1,6,4,6), (1,6,1,3), (1,3,4,3), (4,3,4,0), (4,0,1,0))
d('6', (4,6,1,6), (1,6,1,0), (1,0,4,0), (4,0,4,3), (4,3,1,3))
d('7', (1,6,5,6), (5,6,1,0))
d('8', (1,6,4,6), (1,6,1,3), (1,3,4,3), (4,3,4,0), (4,0,1,0), (1,0,1,3), (4,6,4,3))
d('9', (1,6,4,6), (4,6,4,0), (4,0,1,0), (1,0,1,3), (1,3,4,3), (1,6,1,3))
d(':', (1,3,3,3), (2,2,2,4), (1,0,3,0), (2,-1,2,1))
d(';', (1,3,3,3), (2,2,2,4), (2,0,2,-1), (1,-2,3,-2), (2,-3,2,-1))
d('<', (5,6,1,3), (1,3,5,0))
d('=', (0,4,5,4), (0,2,5,2))
d('>', (1,6,5,3), (5,3,1,0))
d('?', (4,6,1,6), (1,6,1,4), (1,4,4,4), (4,4,4,2), (4,2,2,2), (1,-1,3,-1), (2,-2,2,0))
d('@', (1,5,4,5), (1,5,1,1), (1,1,4,1), (4,1,4,5), (2,4,3,4), (2,4,2,2), (2,2,3,2), (3,4,3,2), (1,3,3,3))
d('A', (0,0,3,6), (3,6,5,0), (1,3,4,3))
d('B', (1,6,1,0), (1,6,4,6), (1,3,4,3), (4,6,4,3), (4,3,4,0), (4,0,1,0))
d('C', (4,6,1,6), (1,6,1,0), (1,0,4,0))
d('D', (1,6,1,0), (1,6,4,3), (4,3,1,0))
d('E', (1,6,5,6), (1,6,1,0), (1,0,5,0), (1,3,4,3))
d('F', (1,6,5,6), (1,6,1,0), (1,3,4,3))
d('G', (4,6,1,6), (1,6,1,0), (1,0,4,0), (4,0,4,2), (4,2,2,2))
d('H', (1,6,1,0), (4,6,4,0), (1,3,4,3))
d('I', (1,6,4,6), (2,6,2,0), (1,0,4,0))
d('J', (4,6,4,0), (4,0,1,0), (1,0,1,1))
d('K', (1,6,1,0), (4,5,1,3), (1,3,4,1))
d('L', (1,6,1,0), (1,0,5,0))
d('M', (0,0,0,6), (0,6,2,3), (2,3,5,6), (5,6,5,0))
d('N', (0,0,0,6), (0,6,5,0), (5,0,5,6))
d('O', (1,6,4,6), (1,6,1,0), (1,0,4,0), (4,0,4,6))
d('P', (1,6,1,0), (1,6,4,6), (4,6,4,3), (4,3,1,3))
d('Q', (1,6,4,6), (1,6,1,0), (1,0,4,0), (4,0,4,6), (3,1,5,-1))
d('R', (1,6,1,0), (1,6,4,6), (4,6,4,3), (4,3,1,3), (1,3,4,0))
d('S', (4,6,1,6), (1,6,1,3), (1,3,4,3), (4,3,4,0), (4,0,1,0))
d('T', (0,6,5,6), (2,6,2,0))
d('U', (1,6,1,0), (1,0,4,0), (4,0,4,6))
d('V', (0,6,2,0), (2,0,5,6))
d('W', (0,6,1,0), (1,0,3,4), (3,4,4,0), (4,0,5,6))
d('X', (0,6,5,0), (0,0,5,6))
d('Y', (0,6,2,3), (5,6,2,3), (2,3,2,0))
d('Z', (1,6,5,6), (5,6,1,0), (1,0,5,0))
d('a', (1,4,4,4), (4,4,4,0), (4,0,1,0), (1,0,1,3), (1,3,4,3))
d('b', (1,6,1,0), (1,4,4,4), (4,4,4,0), (4,0,1,0))
d('c', (4,4,1,4), (1,4,1,0), (1,0,4,0))
d('d', (4,6,4,0), (4,4,1,4), (1,4,1,0), (1,0,4,0))
d('e', (4,4,1,4), (1,4,1,0), (1,0,4,0), (1,2,4,2))
d('f', (1,6,4,6), (2,6,2,0), (2,4,4,4))
d('g', (1,4,4,4), (4,4,4,-2), (4,-2,1,-2), (1,-2,1,0), (1,0,4,0), (1,4,1,0))
d('h', (1,6,1,0), (1,4,4,4), (4,4,4,0))
d('i', (2,4,2,0), (1,6,3,6), (2,5,2,7))
d('j', (2,4,2,-2), (1,-2,2,-2), (1,6,3,6), (2,5,2,7))
d('k', (1,6,1,0), (4,4,1,2), (1,2,4,0))
d('l', (2,6,2,0))
d('m', (1,4,1,0), (1,4,2,4), (2,4,2,0), (2,4,3,4), (3,4,3,0))
d('n', (1,4,1,0), (1,4,4,4), (4,4,4,0))
d('o', (1,4,4,4), (1,4,1,0), (1,0,4,0), (4,0,4,4))
d('p', (1,4,4,4), (4,4,4,0), (4,0,1,0), (1,0,1,-2))
d('q', (1,4,4,4), (1,4,1,0), (1,0,4,0), (4,0,4,-2))
d('r', (1,4,1,0), (1,4,4,4), (4,4,3,2))
d('s', (4,4,1,4), (1,4,1,2), (1,2,4,2), (4,2,4,0), (4,0,1,0))
d('t', (2,6,2,0), (1,4,4,4), (2,0,4,0))
d('u', (1,4,1,0), (1,0,4,0), (4,0,4,4))
d('v', (0,4,2,0), (2,0,5,4))
d('w', (0,4,1,0), (1,0,2,3), (2,3,3,0), (3,0,5,4))
d('x', (0,4,4,0), (0,0,4,4))
d('y', (0,4,2,1), (5,4,2,1), (2,1,2,-2))
d('z', (1,4,4,4), (4,4,1,0), (1,0,4,0))
d('{', (3,6,1,4), (1,4,1,2), (1,2,3,0))
d('|', (2,6,2,0))
d('}', (2,6,4,4), (4,4,4,2), (4,2,2,0))
d('~', (0,2,1,3), (1,3,2,2), (2,2,3,3), (3,3,4,2), (4,2,5,3))
d('\\', (0,6,5,0))
d('[', (4,6,1,6), (1,6,1,0), (1,0,4,0))
d(']', (1,6,4,6), (4,6,4,0), (4,0,1,0))
d('^', (0,2,2,5), (2,5,4,2))
d('_', (0,0,5,0))
d('`', (2,6,1,4))


out = []
out.append('// ============================================================================\n'
           '//  android_text.h - CoreGraphics / CoreText replacement for Android.\n'
           '//  CPU rasterizer (CgCtx) plus a 5x7 stroke font used to bake the UI and\n'
           '//  Ink glyph atlases and to paint the Atlas texture pages.\n'
           '//  Generated by tools/gen_android_text.py - edit the generator, not this.\n'
           '// ============================================================================\n'
           '#pragma once\n#include <algorithm>\n#include <cmath>\n#include <cstdint>\n#include <vector>\n\n')
out.append('struct CGPoint { float x = 0, y = 0; };\n'
           'struct CGSize { float width = 0, height = 0; };\n'
           'struct CGRect { CGPoint origin; CGSize size; };\n'
           'static inline CGRect CGRectMake(float x, float y, float w, float h) { return {{x, y}, {w, h}}; }\n'
           'static inline CGSize CGSizeMake(float w, float h) { return {w, h}; }\n'
           'struct CGAffineTransform { float a = 1, b = 0, c = 0, d = 1, tx = 0, ty = 0; };\n'
           'static const CGAffineTransform CGAffineTransformIdentity;\n'
           'enum { kCGImageAlphaNone = 0, kCGImageAlphaPremultipliedLast = 1 };\n'
           'enum { kCGLineCapRound = 1 };\n'
           'enum { kCGBlendModeClear = 1 };\n'
           'typedef void *CGColorSpaceRef;\n'
           'typedef void *CGImageRef;\n'
           'struct CgCtx;\n'
           'typedef CgCtx *CGContextRef;\n\n')

# ---- CgCtx rasterizer ----
out.append(r'''
struct CGCol { float r = 1, g = 1, b = 1, a = 1; };
struct CgCtx {
  int w = 0, h = 0, ch = 4, stride = 0;
  uint8_t *px = nullptr;
  bool gray = false, owned = false, clearMode = false;
  float a = 1, b = 0, c = 0, d = 1, tx = 0, ty = 0, lw = 1;
  CGCol fill{1, 1, 1, 1}, stroke{1, 1, 1, 1};
  struct State { float a, b, c, d, tx, ty, lw; CGCol fill, stroke; std::vector<CGRect> clips; bool clearMode; };
  std::vector<State> stack;
  std::vector<CGRect> clips;  // device-space, y from the bottom
  std::vector<CGPoint> path;
  bool pathOpen = false;

  void xf(float x, float y, float &dx, float &dy) const { dx = a * x + c * y + tx; dy = b * x + d * y + ty; }
  bool invXf(float dx, float dy, float &x, float &y) const {
    float det = a * d - b * c;
    if (fabsf(det) < 1e-12f) return false;
    float px = dx - tx, py = dy - ty;
    x = (d * px - c * py) / det;
    y = (-b * px + a * py) / det;
    return true;
  }
  bool inside(float dx, float dy) const {
    for (auto &r : clips)
      if (dx < r.origin.x || dx >= r.origin.x + r.size.width || dy < r.origin.y || dy >= r.origin.y + r.size.height) return false;
    return true;
  }
  void blendPx(int dx, int dy, CGCol col, float extra = 1) {
    if (dx < 0 || dy < 0 || dx >= w || dy >= h || !inside(dx + .5f, dy + .5f)) return;
    float al = col.a * extra;
    if (al <= 0) return;
    uint8_t *p = px + (size_t)(h - 1 - dy) * stride + (size_t)dx * ch;
    if (gray) {
      float v = col.r * 255.f * al;
      p[0] = (uint8_t)(v + p[0] * (1.f - al) + .5f);
    } else {
      float ia = 1.f - al;
      p[0] = (uint8_t)(col.r * 255.f * al + p[0] * ia + .5f);
      p[1] = (uint8_t)(col.g * 255.f * al + p[1] * ia + .5f);
      p[2] = (uint8_t)(col.b * 255.f * al + p[2] * ia + .5f);
      p[3] = (uint8_t)(col.a * 255.f * al + p[3] * ia + .5f);
    }
  }
  void stamp(float dx, float dy, float r, CGCol col) {
    int x0 = (int)floorf(dx - r - 1), x1 = (int)ceilf(dx + r + 1), y0 = (int)floorf(dy - r - 1), y1 = (int)ceilf(dy + r + 1);
    for (int y = y0; y <= y1; y++)
      for (int x = x0; x <= x1; x++) {
        float dist = sqrtf((x + .5f - dx) * (x + .5f - dx) + (y + .5f - dy) * (y + .5f - dy));
        blendPx(x, y, col, std::max(0.f, std::min(1.f, r + .5f - dist)));
      }
  }
  void thickLine(float x0, float y0, float x1, float y1, float width, CGCol col) {
    float dx, dy, ex, ey;
    xf(x0, y0, dx, dy); xf(x1, y1, ex, ey);
    float len = sqrtf((ex - dx) * (ex - dx) + (ey - dy) * (ey - dy));
    float r = width * .5f;
    int n = std::max(1, (int)(len / .35f));
    for (int i = 0; i <= n; i++) {
      float t = (float)i / n;
      stamp(dx + (ex - dx) * t, dy + (ey - dy) * t, r, col);
    }
  }
  void rectTest(float x, float y, float w, float h, CGCol col) {
    float cx[4], cy[4];
    xf(x, y, cx[0], cy[0]); xf(x + w, y, cx[1], cy[1]); xf(x + w, y + h, cx[2], cy[2]); xf(x, y + h, cx[3], cy[3]);
    int x0 = std::max(0, (int)floorf(std::min(std::min(cx[0], cx[1]), std::min(cx[2], cx[3]))));
    int x1 = std::min((int)w - 1, (int)ceilf(std::max(std::max(cx[0], cx[1]), std::max(cx[2], cx[3]))));
    int y0 = std::max(0, (int)floorf(std::min(std::min(cy[0], cy[1]), std::min(cy[2], cy[3]))));
    int y1 = std::min((int)h - 1, (int)ceilf(std::max(std::max(cy[0], cy[1]), std::max(cy[2], cy[3]))));
    for (int yy = y0; yy <= y1; yy++)
      for (int xx = x0; xx <= x1; xx++) {
        float ux, uy;
        if (!invXf(xx + .5f, yy + .5f, ux, uy)) continue;
        if (ux >= x && ux < x + w && uy >= y && uy < y + h) blendPx(xx, yy, col);
      }
  }
  void ellipseTest(float x, float y, float w, float h, CGCol col) {
    float cx[4], cy[4];
    xf(x, y, cx[0], cy[0]); xf(x + w, y, cx[1], cy[1]); xf(x + w, y + h, cx[2], cy[2]); xf(x, y + h, cx[3], cy[3]);
    int x0 = std::max(0, (int)floorf(std::min(std::min(cx[0], cx[1]), std::min(cx[2], cx[3]))));
    int x1 = std::min((int)w - 1, (int)ceilf(std::max(std::max(cx[0], cx[1]), std::max(cx[2], cx[3]))));
    int y0 = std::max(0, (int)floorf(std::min(std::min(cy[0], cy[1]), std::min(cy[2], cy[3]))));
    int y1 = std::min(this->h - 1, (int)ceilf(std::max(std::max(cy[0], cy[1]), std::max(cy[2], cy[3]))));
    float rx = w * .5f, ry = h * .5f, ex = x + rx, ey = y + ry;
    for (int yy = y0; yy <= y1; yy++)
      for (int xx = x0; xx <= x1; xx++) {
        float ux, uy;
        if (!invXf(xx + .5f, yy + .5f, ux, uy)) continue;
        float q = ((ux - ex) / rx) * ((ux - ex) / rx) + ((uy - ey) / ry) * ((uy - ey) / ry);
        if (q <= 1.f) blendPx(xx, yy, col);
      }
  }
  void pathFill() {
    if (path.size() < 3) { path.clear(); return; }
    float mnx = 1e9f, mny = 1e9f, mxx = -1e9f, mxy = -1e9f;
    std::vector<CGPoint> dp(path.size());
    for (size_t i = 0; i < path.size(); i++) {
      float dx, dy; xf(path[i].x, path[i].y, dx, dy);
      dp[i] = {dx, dy};
      mnx = std::min(mnx, dx); mxx = std::max(mxx, dx); mny = std::min(mny, dy); mxy = std::max(mxy, dy);
    }
    int x0 = std::max(0, (int)floorf(mnx)), x1 = std::min(w - 1, (int)ceilf(mxx));
    int y0 = std::max(0, (int)floorf(mny)), y1 = std::min(h - 1, (int)ceilf(mxy));
    for (int yy = y0; yy <= y1; yy++)
      for (int xx = x0; xx <= x1; xx++) {
        float px = xx + .5f, py = yy + .5f;
        bool in = false;
        for (size_t i = 0, j = dp.size() - 1; i < dp.size(); j = i++) {
          if ((dp[i].y > py) != (dp[j].y > py) && px < (dp[j].x - dp[i].x) * (py - dp[i].y) / (dp[j].y - dp[i].y) + dp[i].x) in = !in;
        }
        if (in) blendPx(xx, yy, fill);
      }
    path.clear();
  }
  void pathStroke() {
    if (path.size() < 2) { path.clear(); return; }
    for (size_t i = 1; i < path.size(); i++) thickLine(path[i - 1].x, path[i - 1].y, path[i].x, path[i].y, lw, stroke);
    if (path.size() > 2) thickLine(path.back().x, path.back().y, path[0].x, path[0].y, lw, stroke);
    path.clear();
  }
};

static inline void *CGColorSpaceCreateDeviceRGB() { return nullptr; }
static inline void *CGColorSpaceCreateDeviceGray() { return nullptr; }
static inline void CGColorSpaceRelease(void *) {}
static inline CgCtx *CGBitmapContextCreate(void *data, int w, int h, int bpp, int bpr, void *, int alpha) {
  CgCtx *g = new CgCtx();
  g->w = w; g->h = h; g->stride = bpr;
  g->gray = alpha == kCGImageAlphaNone && bpp == 8;
  g->ch = std::max(1, bpp / 8);
  if (data) g->px = (uint8_t *)data;
  else { g->px = new uint8_t[(size_t)bpr * h](); g->owned = true; }
  return g;
}
static inline void CGContextRelease(CgCtx *g) { if (!g) return; if (g->owned) delete[] g->px; delete g; }
static inline void CGContextSetRGBFillColor(CgCtx *g, float r, float b2, float b3, float a) { g->fill = {r, b2, b3, a}; }
static inline void CGContextSetRGBStrokeColor(CgCtx *g, float r, float b2, float b3, float a) { g->stroke = {r, b2, b3, a}; }
static inline void CGContextSetGrayFillColor(CgCtx *g, float v, float a = 1) { g->fill = {v, v, v, a}; }
static inline void CGContextSetLineWidth(CgCtx *g, float w) { g->lw = w; }
static inline void CGContextSetLineCap(CgCtx *, int) {}
static inline void CGContextSetLineJoin(CgCtx *, int) {}
static inline void CGContextSetTextMatrix(CgCtx *, CGAffineTransform) {}
static inline void CGContextSetTextDrawingMode(CgCtx *, int) {}
static inline void CGContextSetTextPosition(CgCtx *, float, float) {}
static inline void CGContextSetShadow(CgCtx *, float, float, float) {}
static inline void CGContextSetBlendMode(CgCtx *g, int m) { g->clearMode = m == kCGBlendModeClear; }
static inline void CGContextSaveGState(CgCtx *g) { g->stack.push_back({g->a, g->b, g->c, g->d, g->tx, g->ty, g->lw, g->fill, g->stroke, g->clips, g->clearMode}); }
static inline void CGContextRestoreGState(CgCtx *g) {
  if (g->stack.empty()) return;
  CgCtx::State s = g->stack.back(); g->stack.pop_back();
  g->a = s.a; g->b = s.b; g->c = s.c; g->d = s.d; g->tx = s.tx; g->ty = s.ty; g->lw = s.lw; g->fill = s.fill; g->stroke = s.stroke; g->clips = s.clips; g->clearMode = s.clearMode;
}
static inline void CGContextTranslateCTM(CgCtx *g, float x, float y) { g->tx += g->a * x + g->c * y; g->ty += g->b * x + g->d * y; }
static inline void CGContextScaleCTM(CgCtx *g, float sx, float sy) { g->a *= sx; g->b *= sx; g->c *= sy; g->d *= sy; }
static inline void CGContextRotateCTM(CgCtx *g, float rad) {
  float cs = cosf(rad), sn = sinf(rad);
  float na = cs * g->a - sn * g->c, nb = cs * g->b - sn * g->d, nc = sn * g->a + cs * g->c, nd = sn * g->b + cs * g->d;
  g->a = na; g->b = nb; g->c = nc; g->d = nd;
}
static inline void CGContextClipToRect(CgCtx *g, CGRect r) {
  float xs[4], ys[4];
  g->xf(r.origin.x, r.origin.y, xs[0], ys[0]); g->xf(r.origin.x + r.size.width, r.origin.y, xs[1], ys[1]);
  g->xf(r.origin.x + r.size.width, r.origin.y + r.size.height, xs[2], ys[2]); g->xf(r.origin.x, r.origin.y + r.size.height, xs[3], ys[3]);
  g->clips.push_back({{std::min(std::min(xs[0], xs[1]), std::min(xs[2], xs[3])), std::min(std::min(ys[0], ys[1]), std::min(ys[2], ys[3]))},
                      {std::max(std::max(xs[0], xs[1]), std::max(xs[2], xs[3])) - std::min(std::min(xs[0], xs[1]), std::min(xs[2], xs[3])),
                       std::max(std::max(ys[0], ys[1]), std::max(ys[2], ys[3])) - std::min(std::min(ys[0], ys[1]), std::min(ys[2], ys[3]))}});
}
static inline void CGContextFillRect(CgCtx *g, CGRect r) {
  if (g->clearMode) {
    float mnx = 1e9f, mny = 1e9f, mxx = -1e9f, mxy = -1e9f;
    for (auto p : {CGPoint{r.origin.x, r.origin.y}, CGPoint{r.origin.x + r.size.width, r.origin.y},
                   CGPoint{r.origin.x + r.size.width, r.origin.y + r.size.height}, CGPoint{r.origin.x, r.origin.y + r.size.height}}) {
      float dx, dy; g->xf(p.x, p.y, dx, dy);
      mnx = std::min(mnx, dx); mxx = std::max(mxx, dx); mny = std::min(mny, dy); mxy = std::max(mxy, dy);
    }
    for (int y = std::max(0, (int)floorf(mny)); y <= std::min(g->h - 1, (int)ceilf(mxy)); y++)
      for (int x = std::max(0, (int)floorf(mnx)); x <= std::min(g->w - 1, (int)ceilf(mxx)); x++) {
        float ux, uy;
        if (g->invXf(x + .5f, y + .5f, ux, uy) && ux >= r.origin.x && ux < r.origin.x + r.size.width && uy >= r.origin.y && uy < r.origin.y + r.size.height) {
          uint8_t *p = g->px + (size_t)(g->h - 1 - y) * g->stride + (size_t)x * g->ch;
          for (int k = 0; k < g->ch; k++) p[k] = 0;
        }
      }
    return;
  }
  g->rectTest(r.origin.x, r.origin.y, r.size.width, r.size.height, g->fill);
}
static inline void CGContextClearRect(CgCtx *g, CGRect r) {
  bool save = g->clearMode; g->clearMode = true; CGContextFillRect(g, r); g->clearMode = save;
}
static inline void CGContextFillEllipseInRect(CgCtx *g, CGRect r) { g->ellipseTest(r.origin.x, r.origin.y, r.size.width, r.size.height, g->fill); }
static inline void CGContextStrokeEllipseInRect(CgCtx *g, CGRect r) {
  float cx = r.origin.x + r.size.width * .5f, cy = r.origin.y + r.size.height * .5f, rx = r.size.width * .5f, ry = r.size.height * .5f;
  for (int i = 0; i <= 48; i++) {
    float t = i / 48.f * 6.2831853f;
    CGPoint p{cx + rx * cosf(t), cy + ry * sinf(t)};
    if (i == 0) g->path = {p};
    else g->path.push_back(p);
  }
  g->pathStroke();
}
static inline void CGContextStrokeRect(CgCtx *g, CGRect r) {
  g->thickLine(r.origin.x, r.origin.y, r.origin.x + r.size.width, r.origin.y, g->lw, g->stroke);
  g->thickLine(r.origin.x + r.size.width, r.origin.y, r.origin.x + r.size.width, r.origin.y + r.size.height, g->lw, g->stroke);
  g->thickLine(r.origin.x + r.size.width, r.origin.y + r.size.height, r.origin.x, r.origin.y + r.size.height, g->lw, g->stroke);
  g->thickLine(r.origin.x, r.origin.y + r.size.height, r.origin.x, r.origin.y, g->lw, g->stroke);
}
static inline void CGContextMoveToPoint(CgCtx *g, float x, float y) { g->path = {{x, y}}; }
static inline void CGContextAddLineToPoint(CgCtx *g, float x, float y) { g->path.push_back({x, y}); }
static inline void CGContextAddQuadCurveToPoint(CgCtx *g, float cx, float cy, float x, float y) {
  if (g->path.empty()) return;
  CGPoint p0 = g->path.back();
  for (int i = 1; i <= 12; i++) {
    float t = i / 12.f, u = 1 - t;
    g->path.push_back({u * u * p0.x + 2 * u * t * cx + t * t * x, u * u * p0.y + 2 * u * t * cy + t * t * y});
  }
}
static inline void CGContextClosePath(CgCtx *g) {}
static inline void CGContextStrokePath(CgCtx *g) { g->pathStroke(); }
static inline void CGContextFillPath(CgCtx *g) { g->pathFill(); }
''')

# ---- stroke font data ----
out.append('struct StrokeDef { const int16_t *s; uint8_t n; };\n')
for c in sorted(G):
    arr = []
    for seg in G[c]:
        arr.extend(seg)
    name = 'SG_%02X' % ord(c)
    out.append('static const int16_t %s[] = {%s};\n' % (name, ', '.join(str(v) for v in arr) if arr else '0'))
out.append('static const StrokeDef STROKE_FONT[128] = {\n')
for i in range(128):
    c = chr(i)
    # G is keyed by characters, so `i in G` was always false and the table
    # came out empty - no glyph ever drew on Android.  Emit sequential
    # entries (C++17-clean; designated [i] = ... would need C++20).
    if c in G:
        out.append('  {SG_%02X, %d},\n' % (i, len(G[c])))
    else:
        out.append('  {nullptr, 0},\n')
out.append('};\n')
out.append(r'''
static inline const StrokeDef &strokeDef(int c) {
  if (c < 0 || c > 127) c = '?';
  return STROKE_FONT[(unsigned char)c];
}
static inline void strokeFontBounds(int c, float &minx, float &miny, float &maxx, float &maxy) {
  const StrokeDef &g = strokeDef(c);
  minx = 1e9f; miny = 1e9f; maxx = -1e9f; maxy = -1e9f;
  for (int i = 0; i + 3 < (int)(g.n * 4); i += 4) {
    minx = std::min({minx, (float)g.s[i], (float)g.s[i + 2]});
    maxx = std::max({maxx, (float)g.s[i], (float)g.s[i + 2]});
    miny = std::min({miny, (float)g.s[i + 1], (float)g.s[i + 3]});
    maxy = std::max({maxy, (float)g.s[i + 1], (float)g.s[i + 3]});
  }
  if (maxx < 0) { minx = 1.5f; maxx = 3.5f; miny = 0; maxy = 4; }  // space: no ink
}
// Advance in font units (5-wide cell + 1 of tracking; space is narrower).
static inline float strokeFontAdv(int c) { return c == ' ' ? 4.f : 6.f; }
// Draw one glyph with its baseline at (penX, penY); scale = device px per unit.
static inline void drawStrokeGlyph(CgCtx *g, int c, float penX, float penY, float scale, float widthPx) {
  const StrokeDef &f = strokeDef(c);
  for (int i = 0; i + 3 < (int)(f.n * 4); i += 4)
    g->thickLine(penX + f.s[i] * scale, penY + f.s[i + 1] * scale, penX + f.s[i + 2] * scale, penY + f.s[i + 3] * scale, widthPx, g->stroke);
}
''')

os.makedirs('android', exist_ok=True)
open('android_text.h', 'w').write(''.join(out))
print('wrote android_text.h,', len(G), 'glyphs')
