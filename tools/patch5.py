p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# --- Mixer member: AudioUnit only on Apple; AAudio stream on Android ---
rep('''  std::atomic<bool> music{true};
  std::atomic<int> station{0};
  AudioUnit unit = nullptr;''',
    '''  std::atomic<bool> music{true};
  std::atomic<int> station{0};
#ifndef __ANDROID__
  AudioUnit unit = nullptr;
#else
  AAudioStream *aaudio = nullptr;
  std::atomic<bool> aaudioUp{false};
  std::vector<float> aL, aR;  // de-interleaved render buffers for the AAudio callback
#endif''')

# --- render() wait guard ---
rep('''  void render(float *L, float *Rr, int n) {
    while (!unit && !settled()) std::this_thread::sleep_for(std::chrono::milliseconds(1));''',
    '''  void render(float *L, float *Rr, int n) {
#if defined(__APPLE__)
    while (!unit && !settled()) std::this_thread::sleep_for(std::chrono::milliseconds(1));
#elif defined(__ANDROID__)
    while (!aaudioUp.load() && !settled()) std::this_thread::sleep_for(std::chrono::milliseconds(1));
#endif''')

# --- Audio::cb / wire / start / stop : AAudio on Android ---
start = s.index('  static OSStatus cb(void *self, AudioUnitRenderActionFlags *, const AudioTimeStamp *, UInt32, UInt32 n, AudioBufferList *io) {')
end = s.index('  ~Audio() { stop(); }')
old_block = s[start:end]
new_block = '''#ifdef __ANDROID__
  static void aaudioCb(AAudioStream *stream, void *audioData, int numFrames, void *userData) {
    Audio *self = (Audio *)userData;
    float *out = (float *)audioData;
    if (numFrames <= 0 || !out) return;
    if ((int)self->aL.size() < numFrames) {
      self->aL.resize(numFrames);
      self->aR.resize(numFrames);
    }
    self->Mixer::render(self->aL.data(), self->aR.data(), numFrames);
    for (int i = 0; i < numFrames; i++) {
      out[i * 2] = self->aL[i];
      out[i * 2 + 1] = self->aR[i];
    }
    (void)stream;
  }
  static void aaudioErrorCb(AAudioStream *, AAudioStreamState, void *) {}
  void start() {
    prepare();
    radio.start((double)(time(nullptr) % 90000));
    if (aaudio) return;
    AAudioStreamBuilder *builder = nullptr;
    if (AAudio_createStreamBuilder(&builder) != AAUDIO_OK || !builder) return;
    AAudioStreamBuilder_setFormat(builder, AAUDIO_FORMAT_PCM_FLOAT);
    AAudioStreamBuilder_setChannelCount(builder, 2);
    AAudioStreamBuilder_setSampleRate(builder, (int)SR);
    AAudioStreamBuilder_setDataCallback(builder, aaudioCb, this);
    AAudioStreamBuilder_setErrorCallback(builder, aaudioErrorCb, nullptr);
    AAudioStream *stream = nullptr;
    if (AAudio_openStream(builder, &stream) == AAUDIO_OK && stream) {
      aaudio = stream;
      aaudioUp.store(true);
      if (AAudio_startStream(stream) != AAUDIO_OK) {
        AAudio_closeStream(stream);
        aaudio = nullptr;
        aaudioUp.store(false);
      }
    } else {
      aaudioUp.store(false);
    }
    AAudio_destroyStreamBuilder(builder);
  }
  void stop() {
    if (aaudio) {
      AAudio_stopStream(aaudio);
      AAudio_closeStream(aaudio);
      aaudio = nullptr;
      aaudioUp.store(false);
    }
    job = SX_N + 3;
    join();
    radio.stop();
  }
#else
''' + old_block + '#endif\n'
s = s[:start] + new_block + s[end:]
print('audio block replaced')

# --- Saves::folder on Android: app files dir, filled in by android_main via JNI ---
rep('''  static std::string folder() {
    const char *h = getenv("HOME");
    if (!h || *h != '/') {
      const passwd *w = getpwuid(getuid());
      h = w ? w->pw_dir : nullptr;
    }
    return h && *h == '/' ? std::string(h) + "/Library/Application Support/GRIDLOCK 02" : "";
  }''',
    '''  static std::string folder() {
#ifdef __ANDROID__
    extern std::string gridlock_android_files_dir();  // defined by android_main
    const std::string d = gridlock_android_files_dir();
    return d.empty() ? std::string() : d + "/GRIDLOCK02";
#else
    const char *h = getenv("HOME");
    if (!h || *h != '/') {
      const passwd *w = getpwuid(getuid());
      h = w ? w->pw_dir : nullptr;
    }
    return h && *h == '/' ? std::string(h) + "/Library/Application Support/GRIDLOCK 02" : "";
#endif
  }''')
open(p, 'w').write(s)
print('stage3 ok')
