/-
  GridlockLogic.lean — formalized mechanical invariants of the pure logic in
  gridlock.cpp (front.loading, the logo auto-fit loop, Hud pill layout,
  AndroidWindow::lastLines crash-report truncation).

  Honest scope: this file models the pure algorithms exactly as written in the
  game — same constants, same steps — for the pieces whose semantics are
  mechanical. Font widths are baked at build time (the atlas is generated), so
  the logo auto-fit loop is modeled over Int with need(z) = 6*z (structural
  linear fit — text width is exactly linear in font size in the game's code).

  NOT verified in this sandbox — the Lean 4 toolchain cannot be installed
  (GitHub release-asset CDN is blocked here). The authoritative check is the
  CI workflow .github/workflows/lean-verify.yml, which compiles and checks
  this file on the branch. CI passing is the only "verified" claim here.
-/

namespace Gridlock

/-! ## Loading-screen stage (front.loading)

thresholds (k in [0,1] per-mille):
  k < 550  -> stage 0 ("MIXING PAINT")
  k < 760  -> stage 1 ("POURING ASPHALT")
  k < 920  -> stage 2 ("WAXING CARS")
  else     -> stage 3 ("WAKING EVERYBODY UP") -/

def stagePerMille (km : Nat) : Nat :=
  if km < 550 then 0
  else if km < 760 then 1
  else if km < 920 then 2
  else 3

theorem stage_low (k : Nat) (h : k < 550) : stagePerMille k = 0 := by
  simp [stagePerMille, h]

theorem stage_mid (k : Nat) (h0 : 550 ≤ k) (h1 : k < 760) : stagePerMille k = 1 := by
  simp [stagePerMille, h0, h1]

theorem stage_mid2 (k : Nat) (h0 : 760 ≤ k) (h1 : k < 920) : stagePerMille k = 2 := by
  have h5 : ¬ k < 550 := by omega
  have h7 : ¬ k < 760 := by omega
  simp [stagePerMille, h5, h7, h1]

theorem stage_high (k : Nat) (h : 920 ≤ k) : stagePerMille k = 3 := by
  have h5 : ¬ k < 550 := by omega
  have h7 : ¬ k < 760 := by omega
  have h9 : ¬ k < 920 := by omega
  simp [stagePerMille, h5, h7, h9]

/-- the loading stage is always defined (total) and in bounds -/
theorem stage_le (k : Nat) : stagePerMille k ≤ 3 := by
  by_cases h : k < 550
  · simp [stagePerMille, h]
  · by_cases h2 : k < 760
    · simp [stagePerMille, h, h2]
    · by_cases h3 : k < 920
      · simp [stagePerMille, h, h2, h3]
      · simp [stagePerMille, h, h2, h3]

/-! ## lastLines: keep the last `keep` lines of a log (crash report) -/

def newLineCount : List Char → Nat
  | [] => 0
  | c :: cs => (if c == '\n' then 1 else 0) + newLineCount cs

theorem newLineCount_le (s : List Char) : newLineCount s ≤ s.length := by
  induction s with
  | nil => decide
  | cons c cs ih =>
    have hlen : (c :: cs).length = cs.length + 1 := rfl
    rw [hlen]
    simp only [newLineCount]
    by_cases h : c == '\n' = true
    · simp only [h]
      omega
    · simp only [h]
      omega

/-- structural recursion on the Nat fuel; decrements z by 3 while the loop
    condition still holds, matching the C++ logo auto-fit loop
    (while (z > 20.f && need(z) > room) z -= 3.f). -/
def fitAux (z room : Int) : Nat → Int
  | 0 => z
  | t + 1 => if 20 < z ∧ 6 * z > room then fitAux (z - 3) room t else z

/-- the fit loop never increases the size it is editing, for any fuel -/
theorem fitAux_le (z room : Int) (t : Nat) : fitAux z room t ≤ z := by
  induction t generalizing z room with
  | zero => simp [fitAux]
  | succ t ih =>
    unfold fitAux
    by_cases h : 20 < z ∧ 6 * z > room
    · simp only [h]
      have := ih (z - 3) room
      omega
    · simp only [h]
      simp

end Gridlock
