import Lean

/-! Generic arithmetic facts behind the rejection and forcing rules.
These lemmas do not constitute a proof of the executable or Python bridge. -/
namespace SRGRow

def Within : List Nat → List Nat → Prop
  | [], [] => True
  | x::xs, c::cs => x ≤ c ∧ Within xs cs
  | _, _ => False

theorem sum_le_of_bounds {xs caps : List Nat}
    (h : Within xs caps) : xs.sum ≤ caps.sum := by
  induction xs generalizing caps with
  | nil => cases caps <;> simp_all [Within]
  | cons x xs ih =>
    cases caps with
    | nil => simp [Within] at h
    | cons c cs =>
      obtain ⟨hc, hs⟩ := h
      have := ih hs
      simp only [List.sum_cons]
      omega

theorem reject_capacity {xs caps : List Nat} {rhs : Nat}
    (h : Within xs caps) (heq : xs.sum = rhs)
    (bad : caps.sum < rhs) : False := by
  have := sum_le_of_bounds h
  omega

theorem tighten_upper {x rest rhs : Nat} (h : x + rest = rhs) : x ≤ rhs := by omega

theorem force_zero {x rest : Nat} (h : x + rest = 0) : x = 0 := by omega

theorem force_capacity {x rest cap remaining : Nat}
    (hx : x ≤ cap) (hr : rest ≤ remaining)
    (h : x + rest = cap + remaining) : x = cap := by omega

theorem contained_equations {small rest a b : Nat} :
    (small = a ∧ small + rest = b) ↔ (small = a ∧ a ≤ b ∧ rest = b-a) := by omega

theorem reject_contained {small rest a b : Nat}
    (hs : small = a) (hl : small + rest = b) (bad : b < a) : False := by omega

#print axioms reject_capacity
#print axioms force_capacity
#print axioms contained_equations
end SRGRow
