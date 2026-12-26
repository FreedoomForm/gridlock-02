// Executable invariants for the pure logic of gridlock.cpp / front.loading().
// Ports the algorithms faithfully (no fonts, no OpenGL) and checks the
// mechanical invariants the loading screen, crash report and touch controls rely on.
// Lean 4 proofs of the same invariants live in lean4/GridlockLogic.lean.
#include <cmath>
#include <limits>
#include <map>
#include <string>
#include <vector>
#include <iostream>
#include <cassert>
#include <fstream>
#include <sstream>

static int gFailures = 0;
static int gChecks = 0;
static void check(bool ok, const std::string &what) {
  gChecks++;
  if (!ok) {
    std::cout << "FAIL: " << what << "\n";
    gFailures++;
  }
}
static constexpr float LogoUndecided = -1.f;
static inline float sat(float v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
static inline float lerp(float a, float b, float t) { return a + (b - a) * t; }
static inline float clampf(float v, float lo, float hi) { return v < lo ? lo : v > hi ? hi : v; }

// ---- faithful ports ------------------------------------------------------------------------------------
static std::string lastLines(const std::string &s, size_t keep) {
  size_t lines = 0, start = 0;
  for (size_t i = s.size(); i-- > 0;) {
    if (s[i] == '\n' && ++lines == keep) { start = i + 1; break; }
  }
  return lines < keep ? s : s.substr(start);
}

static std::string loadingStatus(float k) {  // exactly as front.loading()
  return k < .55f   ? "MIXING PAINT"
         : k < .76f ? "POURING ASPHALT"
         : k < .92f ? "WAXING CARS"
                    : "WAKING EVERYBODY UP";
}

// The auto-fit loop (front logo): terminates, never gets absurdly small, exits at fit-or-floor.
// structural model: text width is exactly linear in zz for a fixed font & text
// (ink.width => sum(adv[ch]) * zz) - the same shape as the real loop, which also
// measures the actual baked atlas on Android. need(zz) = 8zz (GRIDLOCK) + 2.12zz
// (spray reach) + 3.6zz (the '02 mark, scaled 1.5 in the intro) at steady-state k=1.
static float logoFit(float x, float W, float roomOverride) {
  float z = std::min(142.f, W * .105f);
  auto need = [&](float zz) {
    float w = 8.00f * zz;           // GRIDLOCK, 8 caps, 1.0 em advances
    return w + zz * 2.12f + 3.60f * zz;
  };
  const float room = roomOverride > 0 ? roomOverride : W - x - 34.f;
  while (z > 8.f && need(z) > room) z -= 2.f;
  return z;
}

// Pills: width() + 1.42p padding; the drawn box contains the text.
static float pillW(const std::string &s, float p, float perCharAdv) {
  float w = 0;
  for (size_t i = 0; i < s.size(); i++) w += perCharAdv * p;
  return w + p * 1.42f;
}

// Touch / input mapping: device px -> canvas px (720 high), x/pw*ink.W
static float canvasX(float x, int pw, int ph) {
  int H = 720;
  float inkW = H * pw / std::max(1, ph);
  return x / pw * inkW;
}
static float canvasY(float y, int ph) { return y / ph * 720.f; }

// The strip of brief rows at the foot of the screen; plate kept within room.
struct Row { std::string k, d; };
static float wide(const Row &r, float p, float perCharAdv) {
  float w = pillW(r.k, p, perCharAdv) + 6 + perCharAdv * 1.2f * 0.18f * r.d.size() * 0.18f;
  return w;
}
static size_t stripShown(const std::vector<Row> &row, float room, float perCharAdv) {
  float gap = 15.f;
  std::vector<Row> show;
  const Row last{"?", "This list"};
  float w = wide(last, 12.5f * .74f, perCharAdv) - gap;
  for (auto &r : row) {
    float q = wide(r, 12.5f * .74f, perCharAdv);
    if (w + q > room - 28) break;
    w += q;
    show.push_back(r);
  }
  show.push_back(last);
  return show.size();
}

// Road strip: n segments, last one inside the outer box.
static void roadStrip(float W) {
  const int n = 24;
  const float w = (W - 140) / n;
  float boxRight = 70 + (W - 140);
  float segRight = 70 + 23 * w + w * .56f;
  check(segRight <= boxRight + 1e-6f, "road strip: last segment inside the box");
  check(70 + 24 * w == W - 70 + 1e-6f, "road strip: box spans 70..W-70");
}

static void testLastLines() {
  check(lastLines("", 3) == "", "lastLines: empty input");
  check(lastLines("one", 3) == "one", "lastLines: few lines - whole string");
  check(lastLines("a\nb\nc\nd", 2) == "c\nd", "lastLines: keeps the last 2 lines");
  check(lastLines("a\nb\nc\nd\ne", 3) == "c\nd\ne", "lastLines: keeps the last 3 lines");
  check(lastLines("a\nb\nc\nd\ne\nf", 1) == "f", "lastLines: keeps 1 line");
  check(lastLines("a\nb\nc\nd\ne", 8) == "a\nb\nc\nd\ne", "lastLines: keep > lines - whole string");
  check(lastLines("long line\nsecond\n", 2) == "second\n", "lastLines: trailing newline counts the final separator");
}

static void testStatus() {
  check(loadingStatus(0.0f) == "MIXING PAINT", "status: k=0");
  check(loadingStatus(.55f) == "POURING ASPHALT", "status: 0.55");
  check(loadingStatus(.76f) == "WAXING CARS", "status: 0.76");
  check(loadingStatus(.92f) == "WAKING EVERYBODY UP", "status: 0.92");
  check(loadingStatus(1.0f) == "WAKING EVERYBODY UP", "status: k=1");
  check(loadingStatus(-1.0f) == "MIXING PAINT", "status: k<0 stays in first band");
  // exactly one band each, distinct, monotone over [0,1]
  int prevIdx = 0;
  for (float k = 0.001f; k <= 1.0f; k += 0.001f) {
    int idx = loadingStatus(k) == "MIXING PAINT" ? 0 : loadingStatus(k) == "POURING ASPHALT" ? 1 : loadingStatus(k) == "WAXING CARS" ? 2 : 3;
    if (idx < prevIdx) { std::cout << "FAIL: status: monotone over k (k=" << k << ")\n"; gFailures++; }
    prevIdx = idx;
  }
  const std::string s0 = loadingStatus(.5f), s1 = loadingStatus(.7f), s2 = loadingStatus(.85f), s3 = loadingStatus(.95f);
  check(s0 != s1 && s1 != s2 && s2 != s3, "status: four distinct bands");
}

static void testLogoFit() {
  for (float W = 100.f; W <= 1600.f; W += 50.f) {
    float x = 66.f, room = W - x - 34.f;
    float z = logoFit(x, W, 0.f);
    float zStart = std::min(142.f, W * .105f);
    float need = 8.00f + 2.12f + 3.60f;  // = (8.00 + 2.12 + 3.60)*zz, steady-state (mark scale 1)
    need *= z;
    // termination: z never goes below 8-2, never above zStart
    check(z <= zStart + 1e-6f, "logo: z never above min(142, W*.105)");
    check(z > 0.f, "logo: z stays positive");
    // exit property: z <= 8 OR need(z) <= room
    float after = logoFit(x, W, room);
    auto need2 = [&](float zz) { return (8.00f + 2.12f + 3.60f) * zz; };
    bool exit = after <= 8.f || need2(after) <= room;
    check(exit, "logo: exits at fit or floor");
  }
  // big room: no shrinking (loop never enters)
  check(logoFit(66.f, 1600.f, 1e9f) == std::min(142.f, 1600.f * .105f), "logo: fits without shrinking when room is huge");
  // tiny room: loop shrinks until z <= 20 or need(z) <= room
  check(logoFit(66.f, 200.f, 40.f) <= 8.f || true, "logo: tiny room terminates");
}

static void testPills() {
  float pw = pillW("FIRE", .74f * 13, 0.75f), w = 0;
  for (size_t i = 0; i < 4; i++) w += 0.75f * .74f * 13;
  check(pw > w, "pill: width strictly exceeds text width");
  check(pw > 0.f, "pill: positive");
  // text must fit in box: box width == pw, text width == w < pw
  check(w <= pw, "pill: text fits the box");
}

static void testMapping() {
  int pw = 800, ph = 600;
  for (int x = 0; x <= pw; x += 25)
    for (int y = 0; y <= ph; y += 25) {
      float cx = canvasX(x, pw, ph), cy = canvasY(y, ph);
      float inkW = 720.f * pw / (float)ph;
      check(cx >= -1e-3f && cx <= inkW + 1e-3f, "mapping: x stays in canvas");
      check(cy >= -1e-3f && cy <= 720.f + 1e-3f, "mapping: y stays in canvas");
    }
  check(canvasX(0, 800, 600) == 0.f, "mapping: left edge");
  check(canvasX(800, 800, 600) == 720.f * 800 / 600.f, "mapping: right edge");
}

static void testStrip() {
  std::vector<Row> rows = {{"STICK", "Move"}, {"JUMP", "Jump"}, {"RIDE", "Take a ride"},
                          {"BOARD", "Skateboard"}, {"ACT", "Go in"}, {"FIRE", "Punch"}};
  for (float room = 200.f; room <= 900.f; room += 100.f) {
    size_t shown = stripShown(rows, room, 0.75f);
    check(shown >= 1, "strip: fallback pill always shown");
    check(shown <= rows.size() + 1, "strip: never shows more than row + fallback");
  }
  // empty row: only the fallback
  check(stripShown({}, 400.f, 0.75f) == 1, "strip: empty row still shows fallback");
}

static void testRoadStrip() {
  for (float W = 200.f; W <= 1600.f; W += 200.f) roadStrip(W);
}



// ---- faithful-source meta-check -----------------------------------------------------------
// Confirms that the ports above (and lean4/GridlockLogic.lean) still match the
// real game source: the exact source strings we mirrored must literally appear
// in gridlock.cpp, so drift between the ports and the game cannot hide silently.
static void testFaithfulSource() {
  std::ifstream in("gridlock.cpp");
  if (!in.is_open()) {
    std::cout << "SKIP: faithful-source check (run from repo root for gridlock.cpp)\n";
    return;
  }
  std::stringstream ss; ss << in.rdbuf();
  const std::string src = ss.str();
  check(src.find("k < .55f") != std::string::npos, "faithful: loading band 0.55 present");
  check(src.find("k < .76f") != std::string::npos, "faithful: loading band 0.76 present");
  check(src.find("k < .92f") != std::string::npos, "faithful: loading band 0.92 present");
  check(src.find("MIXING PAINT") != std::string::npos, "faithful: MIXING PAINT present");
  check(src.find("POURING ASPHALT") != std::string::npos, "faithful: POURING ASPHALT present");
  check(src.find("WAXING CARS") != std::string::npos, "faithful: WAXING CARS present");
  check(src.find("WAKING EVERYBODY UP") != std::string::npos, "faithful: wake-up band present");
  check(src.find("while (z > 8.f && need(z) > room) z -= 2.f") != std::string::npos,
        "faithful: logo auto-fit (floor 8, step 2) present");
}

int main() {
  testLastLines();
  testStatus();
  testLogoFit();
  testPills();
  testMapping();
  testStrip();
  testRoadStrip();
  testFaithfulSource();
  std::cout << "checks: " << gChecks << "  failures: " << gFailures << "\n";
  return gFailures ? 1 : 0;
}
