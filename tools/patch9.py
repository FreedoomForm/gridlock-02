p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

rep('#include <GLES3/gl3.h>', '#include <GLES3/gl31.h>  // ES 3.1 header, compile-time only; all calls below are ES 3.0')
# Compat definitions after the includes block (before the setAniso helpers).
rep('''#ifdef __ANDROID__
// Mobile drivers may not offer anisotropic filtering or depth clamping; the''',
    '''#ifdef __ANDROID__
// Desktop-only pieces the ES headers do not name. glDrawBuffer was removed
// in ES 3.0: depth-only passes simply draw into the depth attachment.
#define GL_DEPTH_CLAMP 0x864F
#define GL_RGBA16 0x8056
#define glDrawBuffer(...) ((void)0)
// Mobile drivers may not offer anisotropic filtering or depth clamping; the''')

# makeTex: convert 16-bit normalised data to 8-bit on Android (GL_RGBA16 is
# a desktop-only internal format; noise precision loss is invisible).
rep('''#ifdef __ANDROID__
  if (ifmt == GL_DEPTH_COMPONENT32F || ifmt == GL_DEPTH_COMPONENT24) {  // 32F depth is not renderable in ES 3.0; 24-bit fetches back as normalised depth
    ifmt = GL_DEPTH_COMPONENT24;
    type = GL_UNSIGNED_INT_24_8;
  }
#endif
  GLuint t;''',
    '''#ifdef __ANDROID__
  if (ifmt == GL_DEPTH_COMPONENT32F || ifmt == GL_DEPTH_COMPONENT24) {  // 32F depth is not renderable in ES 3.0; 24-bit fetches back as normalised depth
    ifmt = GL_DEPTH_COMPONENT24;
    type = GL_UNSIGNED_INT_24_8;
  }
  static std::vector<uint8_t> conv8;  // scratch for 16-bit -> 8-bit noise conversion
  if (ifmt == GL_RGBA16 && px && fmt == GL_RGBA && type == GL_UNSIGNED_SHORT) {
    const uint16_t *src = (const uint16_t *)px;
    conv8.resize((size_t)w * h * 4);
    for (size_t i = 0; i < conv8.size(); i++) conv8[i] = (uint8_t)(src[i] >> 8);
    ifmt = GL_RGBA8;
    type = GL_UNSIGNED_BYTE;
    px = conv8.data();
  }
#endif
  GLuint t;''')

open(p, 'w').write(s)
print('patch9 ok')
