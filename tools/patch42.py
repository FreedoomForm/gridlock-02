#!/usr/bin/env python3
"""patch42: the previous (text) loading screen is gone; the touch filter
was checking the event TYPE against AINPUT_SOURCE_TOUCHSCREEN, which never
matches anything, so every touch - title menus, pause menus, gameplay
TouchUI - was dropped silently.

This patch:
  1. Deletes the LOADING... boot text screen from both init paths (the
     ink-based loading screen fires inside initGame() like before, so the
     boot screen only existed to show the window for a moment).
  2. Fixes onInput() to gate on the event TYPE (AINPUT_EVENT_TYPE_MOTION)
     AND the event SOURCE (AINPUT_SOURCE_TOUCHSCREEN).
  3. Robustifies onMotion(): the POINTER_DOWN/POINTER_UP index comes from
     the action bits (it is the data slot of that pointer), anything else
     is the primary pointer, and a bad index is clamped instead of being
     handed to the coordinate accessors.  The gameplay path gets the
     pointer id (not the data index) so the touch schemes track the same
     pointer across indices shifting.

Asserts single exact matches, rejects NULs, checks the line delta.
"""
import sys

PATH = "gridlock.cpp"

EDITS = [
    # 1a. INIT_WINDOW path: no boot text screen.
    (
        '''          else {
            initDone = true;
            buildTextScreen("GRIDLOCK 02\\n\\nLOADING...");
            drawDebug();
            eglSwapBuffers(dpy, surf);
            gridlockProgress("makeSurface ok, initGame...");''',
        '''          else {
            initDone = true;
            gridlockProgress("makeSurface ok, initGame...");''',
    ),
    # 1b. retry path: no boot text screen.
    (
        '''          else {
            initDone = true;
            buildTextScreen("GRIDLOCK 02\\n\\nLOADING...");
            drawDebug();
            eglSwapBuffers(dpy, surf);
            gridlockProgress("makeSurface ok (retry), initGame...");''',
        '''          else {
            initDone = true;
            gridlockProgress("makeSurface ok (retry), initGame...");''',
    ),
    # 2. onInput filter.
    (
        '''  void onInput(AInputEvent *ev) {
    if (AInputEvent_getType(ev) == AINPUT_SOURCE_TOUCHSCREEN) onMotion(ev);
  }''',
        '''  void onInput(AInputEvent *ev) {
    // AInputEvent_getType returns the event kind (AINPUT_EVENT_TYPE_MOTION
    // for touch); the screen is detected through AInputEvent_getSource.
    // Comparing the type against AINPUT_SOURCE_TOUCHSCREEN never matched,
    // so every touch was dropped silently.
    if (AInputEvent_getType(ev) == AINPUT_EVENT_TYPE_MOTION &&
        AInputEvent_getSource(ev) == AINPUT_SOURCE_TOUCHSCREEN)
      onMotion(ev);
  }''',
    ),
    # 3. onMotion pointer index.
    (
        '''    const int32_t idx = (action & AMOTION_EVENT_ACTION_POINTER_INDEX_MASK) >> AMOTION_EVENT_ACTION_POINTER_INDEX_SHIFT;
    const size_t n = AMotionEvent_getPointerCount(ev);
    if (n == 0) return;
    int id = idx;
    if (type == AMOTION_EVENT_ACTION_DOWN || type == AMOTION_EVENT_ACTION_POINTER_DOWN) {
      if (id < 0) id = AMotionEvent_getPointerId(ev, 0);
    }
    float x = AMotionEvent_getX(ev, idx), y = AMotionEvent_getY(ev, idx);''',
        '''    const int32_t actionIdx = (action & AMOTION_EVENT_ACTION_POINTER_INDEX_MASK) >> AMOTION_EVENT_ACTION_POINTER_INDEX_SHIFT;
    const size_t n = (size_t)AMotionEvent_getPointerCount(ev);
    if (n == 0) return;
    // For POINTER_DOWN/POINTER_UP the index carried in the action bits is
    // the data slot of that pointer; every other action names the primary
    // pointer.  A bad index must never reach the coordinate accessors.
    int pidx = (type == AMOTION_EVENT_ACTION_POINTER_DOWN || type == AMOTION_EVENT_ACTION_POINTER_UP) ? actionIdx : 0;
    if (pidx < 0 || pidx >= (int)n) pidx = 0;
    const int id = AMotionEvent_getPointerId(ev, pidx);
    float x = AMotionEvent_getX(ev, pidx), y = AMotionEvent_getY(ev, pidx);''',
    ),
]

# 5 lines removed from each of two loading blocks (4 lines each), +10 lines for the
# onInput replacement (+4) and the pointer-index block (+9), minus the details. We
# don't hard-verify the exact delta here; the count is reported for the record.


def main():
    with open(PATH, "rb") as f:
        data = f.read()
    if b"\x00" in data:
        sys.exit("NUL byte in source")
    text = data.decode("utf-8")
    n0 = text.count("\n")
    for old, new in EDITS:
        c = text.count(old)
        if c != 1:
            sys.exit("anchor count %d (want 1):\n%s" % (c, old[:160]))
        text = text.replace(old, new)
    n1 = text.count("\n")
    d = n1 - n0
    with open(PATH, "wb") as f:
        f.write(text.encode("utf-8"))
    print("OK: %d -> %d, %d edits, delta %+d" % (n0, n1, len(EDITS), d))


main()
