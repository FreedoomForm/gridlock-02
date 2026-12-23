p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# 1. ES 3.0 has no gl_ClipDistance: emulate the mirror clip plane with a
#    varying + fragment discard (same result on desktop, so one code path).
rep('''#ifdef MIRROR
uniform float uPlane;
#endif
#ifdef COLOUR''',
    '''#ifdef MIRROR
uniform float uPlane;
out float vClip;
#endif
#ifdef COLOUR''')
rep('''#ifdef MIRROR
  gl_ClipDistance[0]=w.y-uPlane-.012;
#endif''',
    '''#ifdef MIRROR
  vClip=w.y-uPlane-.012;
#endif''')
rep('''in vec3 vP; in vec4 vN; in vec2 vUV; in vec4 vC; flat in int vId;''',
    '''in vec3 vP; in vec4 vN; in vec2 vUV; in vec4 vC; flat in int vId;
#ifdef MIRROR
in float vClip;
#endif''')
rep('''void main(){
  vec3 Ng=normalize(cross(dFdx(vP),dFdy(vP)));''',
    '''void main(){
#ifdef MIRROR
  if(vClip>0.) discard;
#endif
  vec3 Ng=normalize(cross(dFdx(vP),dFdy(vP)));''')

# 2. Do not enable the (ES 3.0 nonexistent) clip distance on Android; the
#    vClip discard above does the same work.
rep('''      glEnable(GL_CLIP_DISTANCE0);
      see(Cull(RVP, true), all, rcam, px * 3, 0, 260);''',
    '''#ifndef __ANDROID__
      glEnable(GL_CLIP_DISTANCE0);
#endif
      see(Cull(RVP, true), all, rcam, px * 3, 0, 260);''')
rep('''      opaque(low, RVP, rcam, w, h, inMirror);
      glDisable(GL_CLIP_DISTANCE0);''',
    '''      opaque(low, RVP, rcam, w, h, inMirror);
#ifndef __ANDROID__
      glDisable(GL_CLIP_DISTANCE0);
#endif''')

# 3. Shader failures must not kill the app on Android: log to logcat and to
#    a file in the app's files dir, and return a dummy program (id 0 is a
#    legal no-op target for use/uniform setters).
rep('#define GL_TEXTURE_MAX_ANISOTROPY_EXT 0x84FF',
    '''#define GL_TEXTURE_MAX_ANISOTROPY_EXT 0x84FF
std::string gridlock_android_files_dir();  // defined further down''')

rep('''  glCompileShader(s);
  GLint ok;
  glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
  if (!ok) {
    char log[4096];
    glGetShaderInfoLog(s, sizeof log, nullptr, log);
    fprintf(stderr, "shader %s failed:\\n%s\\n", name, log);
    exit(1);
  }
  return s;''',
    '''  glCompileShader(s);
  GLint ok;
  glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
  if (!ok) {
    char log[4096];
    glGetShaderInfoLog(s, sizeof log, nullptr, log);
#ifdef __ANDROID__
    __android_log_print(ANDROID_LOG_ERROR, "GRIDLOCK02", "shader %s failed: %s", name, log);
    {  // keep a copy the user can find without adb
      const std::string d = gridlock_android_files_dir();
      if (!d.empty()) {
        FILE *f = fopen((d + "/shader_error.log").c_str(), "a");
        if (f) { fprintf(f, "shader %s failed:\\n%s\\n\\n", name, log); fclose(f); }
      }
    }
    return 0;
#else
    fprintf(stderr, "shader %s failed:\\n%s\\n", name, log);
    exit(1);
#endif
  }
  return s;''')

rep('''  GLuint a = compileStage(GL_VERTEX_SHADER, name, vs, vsCommon, defs), b = compileStage(GL_FRAGMENT_SHADER, name, fs, fsCommon, defs);
  glAttachShader(p.id, a);''',
    '''  GLuint a = compileStage(GL_VERTEX_SHADER, name, vs, vsCommon, defs), b = compileStage(GL_FRAGMENT_SHADER, name, fs, fsCommon, defs);
#ifdef __ANDROID__
  if (!a || !b) return p;  // dummy program: draws nothing, app stays alive
#endif
  glAttachShader(p.id, a);''')

rep('''  glLinkProgram(p.id);
  GLint ok;
  glGetProgramiv(p.id, GL_LINK_STATUS, &ok);
  if (!ok) {
    char log[4096];
    glGetProgramInfoLog(p.id, sizeof log, nullptr, log);
    fprintf(stderr, "link %s failed:\\n%s\\n", name, log);
    exit(1);
  }''',
    '''  glLinkProgram(p.id);
  GLint ok;
  glGetProgramiv(p.id, GL_LINK_STATUS, &ok);
  if (!ok) {
    char log[4096];
    glGetProgramInfoLog(p.id, sizeof log, nullptr, log);
#ifdef __ANDROID__
    __android_log_print(ANDROID_LOG_ERROR, "GRIDLOCK02", "link %s failed: %s", name, log);
    { const std::string d = gridlock_android_files_dir();
      if (!d.empty()) { FILE *f = fopen((d + "/shader_error.log").c_str(), "a");
        if (f) { fprintf(f, "link %s failed:\\n%s\\n\\n", name, log); fclose(f); } } }
    p.id = 0;
    return p;
#else
    fprintf(stderr, "link %s failed:\\n%s\\n", name, log);
    exit(1);
#endif
  }''')

open(p, 'w').write(s)
print('patch14 ok')
