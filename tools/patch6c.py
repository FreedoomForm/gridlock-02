p = 'gridlock.cpp'
s = open(p).read()
def rep(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, 'ANCHOR MISSING: ' + old[:100]
    s = s.replace(old, new, cnt)

rep('''  struct Btn {
    const char *label;
    Key key;
    float x, y, r;
    bool down = false;
  };''',
    '''  struct Btn {
    const char *label;
    Key key;
    float x, y, r;
    bool down = false;
    int ptr = -1;
  };''')
rep('''    auto add = [&](const char *label, Key k, float x, float y, float r = 34) { btns.push_back({label, k, x, y, r, false}); };''',
    '''    auto add = [&](const char *label, Key k, float x, float y, float r = 34) { btns.push_back({label, k, x, y, r, false, -1}); };''')
rep('''  float lookDx = 0, lookDy = 0;  // accumulated drag deltas, canvas px''',
    '''  float lookDx = 0, lookDy = 0;  // accumulated drag deltas, canvas px
  vec2 lastPos[8]{};''')
rep('''  void event(int action, int id, float x, float y) {
    if (action == 0) {
      for (auto &b : btns)
        if (len(vec2{x - b.x, y - b.y}) <= b.r + 8) {
          b.down = true;
          presses.push_back(b.key);
          return;
        }''',
    '''  void event(int action, int id, float x, float y) {
    if (id >= 0 && id < 8) lastPos[id] = {x, y};
    if (action == 0) {
      for (auto &b : btns)
        if (len(vec2{x - b.x, y - b.y}) <= b.r + 8) {
          b.down = true;
          b.ptr = id;
          presses.push_back(b.key);
          return;
        }''')
rep('''      } else if (id == lookPtr) {
        lookDx += x - (leftPtr >= 0 ? 0 : 0);  // delta tracked below via last pos
      } else if (id == steerPtr) {''',
    '''      } else if (id == lookPtr) {
        lookDx += x - lastPos[id].x;
        lookDy += y - lastPos[id].y;
      } else if (id == steerPtr) {''')
# The move handler updates lastPos at entry, which would zero the delta; move the
# delta computation to use the previous position before updating. Simpler: compute
# from stored prevPos.
rep('''  vec2 lastPos[8]{};''', '''  vec2 lastPos[8]{}, prevPos[8]{};''')
rep('''    if (id >= 0 && id < 8) lastPos[id] = {x, y};''',
    '''    if (id >= 0 && id < 8) { prevPos[id] = lastPos[id]; lastPos[id] = {x, y}; }''')
rep('''      } else if (id == lookPtr) {
        lookDx += x - lastPos[id].x;
        lookDy += y - lastPos[id].y;''',
    '''      } else if (id == lookPtr) {
        lookDx += x - prevPos[id].x;
        lookDy += y - prevPos[id].y;''')
rep('''    } else {  // up / cancel
      for (auto &b : btns) b.down = false;''',
    '''    } else {  // up / cancel
      for (auto &b : btns)
        if (b.ptr == id) b.down = false, b.ptr = -1;''')
open(p, 'w').write(s)
print('touch fixes ok')
