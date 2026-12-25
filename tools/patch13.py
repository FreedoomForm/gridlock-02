p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# 1. Move the extern "C" declarations out of the Audio struct, to file scope
#    right after the Android includes.
rep('''#ifdef __ANDROID__
  extern "C" {
  aaudio_result_t AAudioStream_open(AAudioStreamBuilder *, AAudioStream **);
  aaudio_result_t AAudioStream_start(AAudioStream *);
  aaudio_result_t AAudioStream_stop(AAudioStream *);
  }
  static int aaudioCb''',
    '''#ifdef __ANDROID__
  static int aaudioCb''')
rep('#define GL_TEXTURE_MAX_ANISOTROPY_EXT 0x84FF',
    '''#define GL_TEXTURE_MAX_ANISOTROPY_EXT 0x84FF
// The r26.1 AAudio header does not expose these names for __ANDROID_API__ 26,
// but libaaudio.so exports them.
extern "C" {
aaudio_result_t AAudioStream_open(AAudioStreamBuilder *, AAudioStream **);
aaudio_result_t AAudioStream_start(AAudioStream *);
aaudio_result_t AAudioStream_stop(AAudioStream *);
}''')

# 2. android_poll_source::process takes (app, events).
rep('if (id >= 0 && source && source->process) source->process(app, source, events);',
    'if (id >= 0 && source && source->process) source->process(app, events);')

open(p, 'w').write(s)
print('patch13 ok')
