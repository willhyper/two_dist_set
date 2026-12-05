import Mathlib.NumberTheory.SumTwoSquares

namespace SRG

structure Parameters where
  v : Nat
  k : Nat
  lambda : Nat
  mu : Nat

def IsConference (p : Parameters) : Prop :=
  0 < p.mu ∧ p.v = 4 * p.mu + 1 ∧ p.k = 2 * p.mu ∧ p.lambda + 1 = p.mu

instance (p : Parameters) : Decidable (IsConference p) :=
  inferInstanceAs (Decidable (0 < p.mu ∧ p.v = 4 * p.mu + 1 ∧
    p.k = 2 * p.mu ∧ p.lambda + 1 = p.mu))

/-- Mathlib computes the sum-of-two-squares test from prime factor exponents. -/
def reject (p : Parameters) : Bool :=
  if IsConference p then !decide (∃ x y : Nat, p.v = x ^ 2 + y ^ 2)
  else false

end SRG
