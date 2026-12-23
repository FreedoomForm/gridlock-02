p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# 1. glTexStorage2DMultisample takes a fixedSampleLocations flag.
rep('glTexStorage2DMultisample(GL_TEXTURE_2D_MULTISAMPLE, 4, GL_DEPTH_COMPONENT24, w, h);',
    'glTexStorage2DMultisample(GL_TEXTURE_2D_MULTISAMPLE, 4, GL_DEPTH_COMPONENT24, w, h, GL_TRUE);')

# 2. aaudioCb early exit must return a value.
rep('    if (numFrames <= 0 || !out) return;\n    if ((int)self->aL.size() < numFrames) {',
    '    if (numFrames <= 0 || !out) return 0;\n    if ((int)self->aL.size() < numFrames) {')

# 3. NDK r26 stream lifecycle API is AAudioStream_*.
rep('''    if (AAudio_openStream(builder, &stream) == AAUDIO_OK && stream) {
      aaudio = stream;
      aaudioUp.store(true);
      if (AAudio_startStream(stream) != AAUDIO_OK) {
        AAudio_closeStream(stream);''',
    '''    if (AAudioStreamBuilder_open(builder, &stream) == AAUDIO_OK && stream) {
      aaudio = stream;
      aaudioUp.store(true);
      if (AAudioStream_start(stream) != AAUDIO_OK) {
        AAudioStream_close(stream);''')
rep('    AAudio_destroyStreamBuilder(builder);',
    '    AAudioStreamBuilder_delete(builder);')
rep('''    if (aaudio) {
      AAudio_stopStream(aaudio);
      AAudio_closeStream(aaudio);''',
    '''    if (aaudio) {
      AAudioStream_stop(aaudio);
      AAudioStream_close(aaudio);''')

# 4. glMultiDrawArrays is desktop-only; draw the ranges one by one on Android.
rep('''    glBindVertexArray(vao);
    glMultiDrawArrays(GL_TRIANGLES, from.data(), many.data(), (GLsizei)from.size());''',
    '''    glBindVertexArray(vao);
#ifdef __ANDROID__
    for (size_t i = 0; i < from.size(); i++) glDrawArrays(GL_TRIANGLES, from[i], many[i]);
#else
    glMultiDrawArrays(GL_TRIANGLES, from.data(), many.data(), (GLsizei)from.size());
#endif''')

# 5. Correct native_app_glue enum name.
rep('case APP_CMD_LOSE_FOCUS:', 'case APP_CMD_LOST_FOCUS:')

# 6. ALooper_pollOnce takes the app looper and an outFd.
rep('''      int id;
      int events;
      android_poll_source *source = nullptr;''',
    '''      int id;
      int fd = -1;
      int events;
      android_poll_source *source = nullptr;''')
rep('      id = ALooper_pollOnce(16, &events, &source);',
    '      id = ALooper_pollOnce(app->looper, 16, &fd, &events, (void **)&source);')

open(p, 'w').write(s)
print('patch11 ok')
