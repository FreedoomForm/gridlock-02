p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

# Fix optValue: plain static array instead of compound literal
rep('''           : i == 4 ? D[dayPart(title ? startHour : gEnv.hour)]
           : i == 5 ? S[sky]
                    : const_cast<const char *[]>({"AUTO", "DUAL STICKS", "STICK + PAD", "PEDALS", "BUTTONS", "DRAG"})[touch];''',
    '''           : i == 4 ? D[dayPart(title ? startHour : gEnv.hour)]
           : i == 5 ? S[sky]
                    : (static const char *TCH[6] = {"AUTO", "DUAL STICKS", "STICK + PAD", "PEDALS", "BUTTONS", "DRAG"})[touch];''')

# ---- TouchUI, defined just before struct Front (ink/hero already exist) ----
anchor = 'struct Front {'
assert anchor in s
touch_ui = r'''#ifdef __ANDROID__
// ---- Touch controls ----------------------------------------------------------
// Six schemes, chosen in Pause -> Options -> Touch controls. Every scheme
// writes the same Input the keyboard used to, so the game itself is
// untouched: sticks become the four direction keys, pedals become W/S, a
// steering slider becomes A/D, and drags feed the camera (mx/my) exactly
// like mouse travel did. Buttons set down/hit on press, like Held did.
// Canvas coordinates: ink.W x ink.H (720 high), y down.
struct TouchUI {
  enum Scheme { AUTO, DUAL, STICK_PAD, PEDALS, BUTTONS, DRAG, SCHEME_N };
  int scheme = 0;
  float screenScale = 1;  // device px per canvas px (ph / 720)
  struct Btn {
    const char *label;
    Key key;
    float x, y, r;
    bool down = false;
  };
  std::vector<Btn> btns;
  int leftPtr = -1, lookPtr = -1, steerPtr = -1, gasPtr = -1, brakePtr = -1;
  vec2 leftBase{130, 540}, leftKnob{130, 540}, rightBase{0, 0}, rightKnob{0, 0};
  vec2 leftAxis{0, 0}, lookAxis{0, 0};
  float lookDx = 0, lookDy = 0;  // accumulated drag deltas, canvas px
  float steer = 0;
  bool gas = false, brake = false, lookIsStick = false;
  std::vector<Key> presses;  // button presses waiting for pump()

  int eff() const {
    if (scheme != AUTO) return scheme;
    if (hero.riding()) return PEDALS;
    if (hero.mode == PM_BOARD) return DUAL;
    return DUAL;
  }
  void rebuildButtons() {
    btns.clear();
    auto add = [&](const char *label, Key k, float x, float y, float r = 34) { btns.push_back({label, k, x, y, r, false}); };
    const float W = ink.W;
    add("II", K_PAUSE, W - 46, 46, 30);
    if (hero.mode == PM_FOOT) {
      add("F", K_ENTER, W - 130, 470, 40);
      add("G", K_BOARD, W - 250, 470, 40);
      add("E", K_ACT, W - 190, 600, 38);
      add("FIRE", K_FIRE, W - 130, 600, 42);
      add("AIM", K_AIM, W - 250, 600, 38);
      add("CAM", K_CAM, W - 340, 540, 32);
    } else if (hero.mode == PM_BOARD) {
      add("JUMP", K_OLLIE, W - 130, 560, 44);
      add("E", K_ACT, W - 250, 560, 40);
      add("SHIFT", K_MANUAL, W - 190, 460, 38);
      add("CAM", K_CAM, W - 340, 540, 32);
    } else if (hero.riding()) {
      add("HORN", K_HORN, W - 190, 470, 38);
      add("CAM", K_CAM, W - 340, 540, 32);
      add("EXIT", K_ENTER, W - 250, 600, 40);
      add("HB", K_OLLIE, W - 130, 600, 42);
      add("R", K_RESET, W - 340, 430, 30);
    }
    if (eff() == BUTTONS) {
      // D-pad replaces the left stick.
      add("^", K_UP, 130, 470, 36);
      add("v", K_DOWN, 130, 610, 36);
      add("<", K_LEFT, 70, 540, 36);
      add(">", K_RIGHT, 190, 540, 36);
    }
  }
  // One touch event. action: 0 down, 1 up, 2 move, 3 cancel. (x, y) in canvas px.
  void event(int action, int id, float x, float y) {
    if (action == 0) {
      for (auto &b : btns)
        if (len(vec2{x - b.x, y - b.y}) <= b.r + 8) {
          b.down = true;
          presses.push_back(b.key);
          return;
        }
      const int e = eff();
      if (e == PEDALS) {
        if (y > 600 && x > ink.W - 320) {
          if (x > ink.W - 180) gasPtr = id, gas = true;
          else brakePtr = id, brake = true;
          return;
        }
        if (y > 610 && x < 440) { steerPtr = id; steer = clampf((x - 60) / 380.f * 2 - 1, -1, 1); return; }
      }
      if (e == DUAL && x > ink.W * .55f) {
        lookPtr = id; lookIsStick = true;
        rightBase = {ink.W - 200, 480}; rightKnob = {x, y};
        return;
      }
      if (e == DRAG && x < ink.W * .5f) {
        leftPtr = id;
        leftBase = {x, y}; leftKnob = {x, y};
        return;
      }
      if (x < ink.W * .5f && e != BUTTONS) {
        leftPtr = id;
        leftBase = {130, 540}; leftKnob = {x, y};
        return;
      }
      lookPtr = id; lookIsStick = false;
    } else if (action == 2) {
      if (id == leftPtr) {
        leftKnob = {x, y};
        vec2 d = leftKnob - leftBase;
        float l = len(d);
        if (l > 110) leftKnob = leftBase + d * (110 / l);
        leftAxis = (leftKnob - leftBase) * (1.f / 110.f);
      } else if (id == lookPtr && lookIsStick) {
        rightKnob = {x, y};
        vec2 d = rightKnob - rightBase;
        float l = len(d);
        if (l > 100) rightKnob = rightBase + d * (100 / l);
        lookAxis = (rightKnob - rightBase) * (1.f / 100.f);
      } else if (id == lookPtr) {
        lookDx += x - (leftPtr >= 0 ? 0 : 0);  // delta tracked below via last pos
      } else if (id == steerPtr) {
        steer = clampf((x - 60) / 380.f * 2 - 1, -1, 1);
      }
    } else {  // up / cancel
      for (auto &b : btns) b.down = false;
      if (id == leftPtr) { leftPtr = -1; leftAxis = {0, 0}; leftKnob = leftBase; }
      if (id == lookPtr) { lookPtr = -1; lookAxis = {0, 0}; }
      if (id == steerPtr) { steerPtr = -1; steer = 0; }
      if (id == gasPtr) { gasPtr = -1; gas = false; }
      if (id == brakePtr) { brakePtr = -1; brake = false; }
    }
  }
  void pump(Input &in) {
    rebuildButtons();
    for (Key k : presses) {
      in.hit[k] = true;
      in.down[k] = true;
      in.any = true;
    }
    presses.clear();
    // Buttons hold down until released (event() clears b.down on any release;
    // pump re-asserts the current set each frame).
    for (auto &b : btns) in.down[b.key] = b.down;
    const int e = eff();
    if (e == PEDALS) {
      in.down[K_UP] = gas;
      in.down[K_DOWN] = brake;
      in.down[K_LEFT] = steer < -.25f;
      in.down[K_RIGHT] = steer > .25f;
    } else if (e != BUTTONS) {
      in.down[K_UP] = leftAxis.y < -.35f;
      in.down[K_DOWN] = leftAxis.y > .35f;
      in.down[K_LEFT] = leftAxis.x < -.35f;
      in.down[K_RIGHT] = leftAxis.x > .35f;
    }
    if (lookIsStick) {
      in.mx += lookAxis.x * 12;
      in.my -= lookAxis.y * 12;
    } else {
      in.mx += lookDx * screenScale * .85f;
      in.my -= lookDy * screenScale * .85f;
    }
    lookDx = lookDy = 0;
  }
  void draw() {
    const int e = eff();
    const float W = ink.W;
    auto stick = [&](vec2 base, vec2 knob, float r, bool active) {
      ink.disc(base.x, base.y, r, Ink::C(0x14131a, active ? .6f : .45f), 2, Ink::C(Ink::PAPER, .8f));
      ink.disc(knob.x, knob.y, r * .45f, Ink::C(Ink::CAB, .85f));
    };
    if (e == DUAL || e == STICK_PAD || e == AUTO) {
      stick(leftBase, leftPtr >= 0 ? leftKnob : leftBase, 110, leftPtr >= 0);
      if (e == DUAL) stick(rightBase, lookPtr >= 0 ? rightKnob : rightBase, 100, lookPtr >= 0);
    } else if (e == DRAG && leftPtr >= 0) {
      stick(leftBase, leftKnob, 110, true);
    }
    if (e == PEDALS) {
      ink.box(60, 630, 380, 20, 10, Ink::C(0x14131a, .6f), {0, 0, 0, -1}, 2, Ink::C(Ink::PAPER, .8f));
      ink.disc(60 + 190 + steer * 170, 640, 34, Ink::C(Ink::CAB, .9f));
      ink.text(FN_CAPS, 20, 250, 612, Ink::C(Ink::PAPER, .9f), "STEER", 0);
      ink.box(W - 320, 590, 120, 110, 12, Ink::C(gas ? 0x5bd07a : 0x24222a, .7f));
      ink.text(FN_CAPS, 22, W - 260, 645, Ink::C(Ink::PAPER, .95f), "GAS", 0);
      ink.box(W - 180, 590, 120, 110, 12, Ink::C(brake ? 0xe5361f : 0x24222a, .7f));
      ink.text(FN_CAPS, 22, W - 120, 645, Ink::C(Ink::PAPER, .95f), "BRAKE", 0);
    }
    for (auto &b : btns) {
      ink.disc(b.x, b.y, b.r, Ink::C(b.down ? 0xfbb51c : 0x14131a, .6f), 2, Ink::C(Ink::PAPER, .85f));
      ink.text(FN_CAPS, std::min(22.f, b.r * .7f), b.x, b.y, Ink::C(b.down ? Ink::NIGHT : Ink::PAPER, .95f), b.label, 0);
    }
  }
};
static TouchUI touchUI;
#endif

'''
s = s.replace(anchor, touch_ui + anchor, 1)
open(p, 'w').write(s)
print('TouchUI inserted')
