p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# 1. gl31.h already defines GL_SAMPLE_MASK (0x8E51); drop my duplicate.
rep('#define GL_MULTISAMPLE 0x809D\n#define GL_SAMPLE_MASK 0x80A8',
    '#define GL_MULTISAMPLE 0x809D')

# 2. Declare the stream open/start/stop entry points explicitly; the r26.1
#    header does not expose these names under __ANDROID_API__ 26, but
#    libaaudio.so exports them.
rep('''#ifdef __ANDROID__
  static int aaudioCb(AAudioStream *stream, void *userData, void *audioData, int numFrames) {''',
    '''#ifdef __ANDROID__
  extern "C" {
  aaudio_result_t AAudioStream_open(AAudioStreamBuilder *, AAudioStream **);
  aaudio_result_t AAudioStream_start(AAudioStream *);
  aaudio_result_t AAudioStream_stop(AAudioStream *);
  }
  static int aaudioCb(AAudioStream *stream, void *userData, void *audioData, int numFrames) {''')
rep('if (AAudioStreamBuilder_open(builder, &stream) == AAUDIO_OK && stream) {',
    'if (AAudioStream_open(builder, &stream) == AAUDIO_OK && stream) {')
rep('if (AAudioStream_start(stream) != AAUDIO_OK) {',
    'if (AAudioStream_start(stream) != AAUDIO_OK) {')  # already named right; keep
rep('''    if (aaudio) {
      AAudioStream_stop(aaudio);''',
    '''    if (aaudio) {
      AAudioStream_stop(aaudio);''')

# 3. ALooper_pollOnce is the thread-local form: no looper argument.
rep('      id = ALooper_pollOnce(app->looper, 16, &fd, &events, (void **)&source);',
    '      id = ALooper_pollOnce(16, &fd, &events, (void **)&source);')
rep('      if (id >= 0 && source && source->process) source->process(source, events);',
    '      if (id >= 0 && source && source->process) source->process(app, source, events);')

open(p, 'w').write(s)
print('patch12 ok')
