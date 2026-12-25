p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# ---- Front: touch member (Android only) ----
rep('''  bool shake = true, invert = false;
  int gain = 2, sky = 0;''',
    '''  bool shake = true, invert = false;
  int gain = 2, sky = 0;
#ifdef __ANDROID__
  int touch = 0;  // control scheme, see TouchUI
#endif''')

# ---- option 6: touch scheme ----
rep('''      case 5:
        sky = (sky + d + 4) % 4;
        break;
    }''',
    '''      case 5:
        sky = (sky + d + 4) % 4;
        break;
#ifdef __ANDROID__
      case 6:
        touch = (touch + d + 6) % 6;
        break;
#endif
    }''')
rep('''  static const int OPT_N = 6;''',
    '''#ifdef __ANDROID__
  static const int OPT_N = 7;
#else
  static const int OPT_N = 6;
#endif''')
# optValue tail: find the return chain end
rep('''           : i == 3 ? G[gain]
           : i == 4 ? D[dayPart(title ? startHour : gEnv.hour)]
                    : S[sky];''',
    '''           : i == 3 ? G[gain]
#ifdef __ANDROID__
           : i == 4 ? D[dayPart(title ? startHour : gEnv.hour)]
           : i == 5 ? S[sky]
                    : const_cast<const char *[]>({"AUTO", "DUAL STICKS", "STICK + PAD", "PEDALS", "BUTTONS", "DRAG"})[touch];
#else
           : i == 4 ? D[dayPart(title ? startHour : gEnv.hour)]
                    : S[sky];
#endif''')
# options() name/icon arrays
rep('''    static const char *N[OPT_N] = {"Music", "Camera shake", "Invert look", "Mouse speed", "Time of day", "Weather"};
    static const int I[OPT_N] = {IC_RADIO, IC_TAPE, IC_CHEV, IC_ARROW, IC_SUN, IC_RAIN};''',
    '''#ifdef __ANDROID__
    static const char *N[OPT_N] = {"Music", "Camera shake", "Invert look", "Mouse speed", "Time of day", "Weather", "Touch controls"};
    static const int I[OPT_N] = {IC_RADIO, IC_TAPE, IC_CHEV, IC_ARROW, IC_SUN, IC_RAIN, IC_KEY};
#else
    static const char *N[OPT_N] = {"Music", "Camera shake", "Invert look", "Mouse speed", "Time of day", "Weather"};
    static const int I[OPT_N] = {IC_RADIO, IC_TAPE, IC_CHEV, IC_ARROW, IC_SUN, IC_RAIN};
#endif''')

# ---- SaveData: persist touch scheme ----
rep('''    v.num("music", music, 0, 1);''',
    '''#ifdef __ANDROID__
    v.num("touch", touch, 0, 5);
#endif
    v.num("music", music, 0, 1);''')
rep('''  bool music = true, shake = true, invert = false, mute = false;
  int gain = 2, sky = 0, view[2] = {};  // the options, which outlive a game. mute: car radios stay off; view: the cameras''',
    '''  bool music = true, shake = true, invert = false, mute = false;
  int gain = 2, sky = 0, view[2] = {};  // the options, which outlive a game. mute: car radios stay off; view: the cameras
#ifdef __ANDROID__
  int touch = 0;  // on-screen control scheme
#endif''')
# Saves::keep / options
rep('''void Saves::keep(SaveData &d) const {
  d.music = snd.music;''',
    '''void Saves::keep(SaveData &d) const {
#ifdef __ANDROID__
  d.touch = front.touch;
#endif
  d.music = snd.music;''')
rep('''void Saves::options() const {
  const SaveData &d = held;
  snd.music = d.music;''',
    '''void Saves::options() const {
  const SaveData &d = held;
#ifdef __ANDROID__
  front.touch = d.touch;
#endif
  snd.music = d.music;''')

# ---- Front::paint: draw touch overlay after ink.flush() ----
rep('''    if (!play && !tape) draw(s, dt);
    ink.flush();
  }
};''',
    '''    if (!play && !tape) draw(s, dt);
    ink.flush();
#ifdef __ANDROID__
    if (play) {
      ink.begin(fb, pw, ph);
      touchUI.draw();
      ink.flush();
    }
#endif
  }
};''')

open(p, 'w').write(s)
print('patch6 part 1 ok')
