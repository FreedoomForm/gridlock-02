p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# 1. Missing ES constants (gl31.h does not name these on Android NDK).
rep('''#define GL_DEPTH_CLAMP 0x864F
#define GL_RGBA16 0x8056''',
    '''#define GL_DEPTH_CLAMP 0x864F
#define GL_RGBA16 0x8056
#define GL_CLIP_DISTANCE0 0x3000
#define GL_MULTISAMPLE 0x809D
#define GL_SAMPLE_MASK 0x80A8''')

# 2. Multisample depth texture: ES 3.0 has no glTexImage2DMultisample.
rep('''    glBindTexture(GL_TEXTURE_2D_MULTISAMPLE, msDep);
    #ifdef __ANDROID__
    glTexImage2DMultisample(GL_TEXTURE_2D_MULTISAMPLE, 4, GL_DEPTH_COMPONENT24, w, h, GL_TRUE);
#else
    glTexImage2DMultisample(GL_TEXTURE_2D_MULTISAMPLE, 4, GL_DEPTH_COMPONENT32F, w, h, GL_TRUE);
#endif''',
    '''    glBindTexture(GL_TEXTURE_2D_MULTISAMPLE, msDep);
#ifdef __ANDROID__
    glTexStorage2DMultisample(GL_TEXTURE_2D_MULTISAMPLE, 4, GL_DEPTH_COMPONENT24, w, h);
#else
    glTexImage2DMultisample(GL_TEXTURE_2D_MULTISAMPLE, 4, GL_DEPTH_COMPONENT32F, w, h, GL_TRUE);
#endif''')

# 3. GPU timer queries are ES 3.1+: make the clock a no-op on Android.
#    pace() is only driven from clockStart, so mobile keeps the base scale.
rep('''  void clockStart() {
    if (tqTurn = (tqTurn + 1) & 3; tqTurn) return;''',
    '''#ifdef __ANDROID__
  void clockStart() {}
  void clockStop() {}
#else
  void clockStart() {
    if (tqTurn = (tqTurn + 1) & 3; tqTurn) return;''')
rep('''  void clockStop() {
    if (tqTurn) return;
    glEndQuery(GL_TIME_ELAPSED);
    tqOn[tqAt] = true;
    tqAt = (tqAt + 1) & 3;
  }''',
    '''  void clockStop() {
    if (tqTurn) return;
    glEndQuery(GL_TIME_ELAPSED);
    tqOn[tqAt] = true;
    tqAt = (tqAt + 1) & 3;
  }
#endif''')

# 4. AAudio r26 callback signatures: (stream, userData, audioData, numFrames) -> int.
rep('''  static void aaudioCb(AAudioStream *stream, void *audioData, int numFrames, void *userData) {''',
    '''  static int aaudioCb(AAudioStream *stream, void *userData, void *audioData, int numFrames) {''')
rep('''    (void)stream;
  }
  static void aaudioErrorCb(AAudioStream *, AAudioStreamState, void *) {}''',
    '''    (void)stream;
    return 0;
  }
  static void aaudioErrorCb(AAudioStream *, void *, int) {}''')

open(p, 'w').write(s)
print('patch10 ok')
