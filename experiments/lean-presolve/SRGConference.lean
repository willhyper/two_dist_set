import SRGPresolve
import CombinatorialDesign.MatrixCongruence
import Mathlib.Tactic.Module

open Matrix
open scoped BigOperators

namespace SRG

private def onesMatrix (m n : Type) : Matrix m n ℚ := fun _ _ => 1

@[simp] private theorem ones_transpose (m n : Type) : (onesMatrix m n)ᵀ = onesMatrix n m := rfl

private theorem ones_mul (m n l : Type) [Fintype n] :
    onesMatrix m n * onesMatrix n l = (Fintype.card n : ℚ) • onesMatrix m l := by
  ext i j
  simp [Matrix.mul_apply, onesMatrix]

/-- Algebraic conditions necessary for a strongly regular adjacency matrix. -/
def HasSRGEquations (p : Parameters) : Prop :=
  ∃ A : Matrix (Fin p.v) (Fin p.v) ℚ, Aᵀ = A ∧
    (∀ i, ∑ j, A i j = (p.k : ℚ)) ∧
    A * A = ((p.lambda : ℚ) - (p.mu : ℚ)) • A +
      ((p.k : ℚ) - (p.mu : ℚ)) • (1 : Matrix (Fin p.v) (Fin p.v) ℚ) +
      (p.mu : ℚ) • onesMatrix (Fin p.v) (Fin p.v)

private theorem has_rational_squares {v t : Nat} (hv : v = 4 * t + 1)
    (A : Matrix (Fin v) (Fin v) ℚ) (hSymm : Aᵀ = A)
    (hRow : ∀ i, ∑ j, A i j = (2 : ℚ) * t)
    (hAA : A * A = -A + (t : ℚ) • 1 + (t : ℚ) • onesMatrix (Fin v) (Fin v)) :
    ∃ x y : ℚ, (v : ℚ) = x ^ 2 + y ^ 2 := by
  classical
  have hvQ : (v : ℚ) = 4 * (t : ℚ) + 1 := by exact_mod_cast hv
  have hv0 : 0 < v := by omega
  have hvQ0 : (v : ℚ) ≠ 0 := by exact_mod_cast hv0.ne'
  let J := onesMatrix (Fin v) (Fin v)
  let S := J - 1 - (2 : ℚ) • A
  have hRight (n : Type) : A * onesMatrix (Fin v) n = (2 * (t : ℚ)) • onesMatrix (Fin v) n := by
    ext i j
    simp [Matrix.mul_apply, onesMatrix, hRow i]
  have hLeft (n : Type) : onesMatrix n (Fin v) * A = (2 * (t : ℚ)) • onesMatrix n (Fin v) := by
    simpa [Matrix.transpose_mul, Matrix.transpose_smul, hSymm] using
      congrArg Matrix.transpose (hRight n)
  have hS : Sᵀ = S := by simp [S, J, hSymm, Matrix.transpose_smul]
  have hSRight (n : Type) : S * onesMatrix (Fin v) n = 0 := by
    simp only [S, J, Matrix.sub_mul, Matrix.one_mul, Matrix.smul_mul, ones_mul,
      Fintype.card_fin, hRight, hvQ]
    module
  have hSLeft (n : Type) : onesMatrix n (Fin v) * S = 0 := by
    simpa [Matrix.transpose_mul, hS] using congrArg Matrix.transpose (hSRight n)
  have hSS : S * S = (v : ℚ) • 1 - J := by
    calc
      S * S = J * J - J - (2 : ℚ) • (J * A) - J + 1 + (2 : ℚ) • A -
          (2 : ℚ) • (A * J) + (2 : ℚ) • A + (4 : ℚ) • (A * A) := by
        simp only [S, sub_mul, mul_sub, one_mul, mul_one, smul_mul_assoc, mul_smul_comm]
        module
      _ = (v : ℚ) • 1 - J := by
        simp only [J, ones_mul, Fintype.card_fin, hLeft, hRight, hAA, hvQ]
        module
  let C := fromBlocks (0 : Matrix (Fin 1) (Fin 1) ℚ)
    (onesMatrix (Fin 1) (Fin v)) (onesMatrix (Fin v) (Fin 1)) S
  have hTop : onesMatrix (Fin 1) (Fin v) * onesMatrix (Fin v) (Fin 1) =
      (v : ℚ) • (1 : Matrix (Fin 1) (Fin 1) ℚ) := by
    rw [ones_mul]
    ext i j
    simp [onesMatrix, Subsingleton.elim i j]
  have hCC : C * Cᵀ = (v : ℚ) • 1 := by
    rw [← fromBlocks_one, MatCongr.smul_oplus]
    simp only [C, fromBlocks_transpose, transpose_zero, ones_transpose, hS, fromBlocks_multiply,
      Matrix.zero_mul, Matrix.mul_zero, zero_add, add_zero, hTop, hSRight, hSLeft, hSS, ones_mul,
      Fintype.card_fin, Nat.cast_one, one_smul]
    have hCancel : J + ((v : ℚ) • 1 - J) = (v : ℚ) • 1 := by abel
    rw [show onesMatrix (Fin v) (Fin v) = J from rfl, hCancel]
  let e : (Fin 1 ⊕ Fin v) ≃ (Fin (4 * t) ⊕ (Fin 1 ⊕ Fin 1)) :=
    Fintype.equivOfCardEq (by simp; omega)
  have invC : Invertible C := invertibleOfRightInverse C ((v : ℚ)⁻¹ • Cᵀ) (by
    rw [mul_smul_comm, hCC, inv_smul_smul₀ hvQ0])
  have full : ((v : ℚ) • 1) ∼ₘ (1 : Matrix (Fin 1 ⊕ Fin v) (Fin 1 ⊕ Fin v) ℚ) :=
    ⟨C, invC, by simpa using hCC.symm⟩
  let L : Matrix (Fin (4 * t)) (Fin (4 * t)) ℚ := 1
  let U : Matrix (Fin 1 ⊕ Fin 1) (Fin 1 ⊕ Fin 1) ℚ := 1
  have reindexed : ((v : ℚ) • L) ⊕ₘ ((v : ℚ) • U) ∼ₘ L ⊕ₘ U := by
    have h := MatCongr.reindexMatCongr e full
    simpa only [map_smul, map_one, L, U, ← MatCongr.smul_oplus, MatCongr.one_oplus_one] using h
  have large : ((v : ℚ) • L) ∼ₘ L := by
    simpa [L] using (MatCongr.matCongrOneOfFourDiv (m := (v : ℤ))
      (n := Fin (4 * t)) (α := ℚ) (by simp) (by exact_mod_cast hv0))
  have hIso : L ⊕ₘ U ∼ₘ L ⊕ₘ ((v : ℚ) • U) :=
    reindexed.symm.trans (MatCongr.matCongrOplusRightOfMatCongr ((v : ℚ) • U) large)
  have small : U ∼ₘ ((v : ℚ) • U) :=
    MatCongr.oplusLeftCancel (by simp [U, Matrix.IsSymm])
      (by simp [U, Matrix.IsSymm, Matrix.transpose_smul]) hIso
  let R := small.symm.A
  have hRR : (v : ℚ) • U = R * Rᵀ := by
    simpa [R, U] using small.symm.cong
  have h00 := congr_fun (congr_fun hRR (Sum.inl 0)) (Sum.inl 0)
  exact ⟨R (Sum.inl 0) (Sum.inl 0), R (Sum.inl 0) (Sum.inr 0), by
    simpa [U, Matrix.mul_apply, Fintype.sum_sum_type, pow_two] using h00⟩

private theorem nat_squares_of_rat {v : Nat} (hv : v ≠ 0) {x y : ℚ}
    (h : (v : ℚ) = x ^ 2 + y ^ 2) : ∃ a b : Nat, v = a ^ 2 + b ^ 2 := by
  let d := x.den * y.den
  let a : ℤ := x.num * (y.den : ℤ)
  let b : ℤ := y.num * (x.den : ℤ)
  have hd : d ≠ 0 := mul_ne_zero x.den_ne_zero y.den_ne_zero
  have num_eq (z : ℚ) : (z.num : ℚ) = z * (z.den : ℚ) :=
    (div_eq_iff (by exact_mod_cast z.den_ne_zero)).mp z.num_div_den
  have ha : (a : ℚ) = x * (d : ℚ) := by
    simp only [a, d, Int.cast_mul, Int.cast_natCast, Nat.cast_mul, num_eq]
    ring
  have hb : (b : ℚ) = y * (d : ℚ) := by
    simp only [b, d, Int.cast_mul, Int.cast_natCast, Nat.cast_mul, num_eq]
    ring
  have hz : (v : ℤ) * (d : ℤ) ^ 2 = a ^ 2 + b ^ 2 := by
    exact_mod_cast (show (v : ℚ) * (d : ℚ) ^ 2 = (a : ℚ) ^ 2 + (b : ℚ) ^ 2 by
      rw [h, ha, hb]
      ring)
  have hn : v * d ^ 2 = a.natAbs ^ 2 + b.natAbs ^ 2 := by
    exact_mod_cast (show (v : ℤ) * (d : ℤ) ^ 2 = (a.natAbs : ℤ) ^ 2 + (b.natAbs : ℤ) ^ 2 by
      simpa only [Int.natCast_natAbs, sq_abs] using hz)
  apply Nat.eq_sq_add_sq_iff.mpr
  intro p hp hp4
  have hp' := Nat.mem_primeFactors.mp hp
  letI : Fact (Nat.Prime p) := ⟨hp'.1⟩
  have hpd : p ∈ (v * d ^ 2).primeFactors :=
    Nat.mem_primeFactors.mpr ⟨hp'.1, dvd_mul_of_dvd_left hp'.2.1 _, mul_ne_zero hv (pow_ne_zero 2 hd)⟩
  have he := Nat.eq_sq_add_sq_iff.mp ⟨a.natAbs, b.natAbs, hn⟩ p hpd hp4
  rw [padicValNat.mul hv (pow_ne_zero 2 hd), padicValNat.pow 2 hd] at he
  obtain ⟨w, hw⟩ := he
  use w - padicValNat p d
  omega

/-- A rejection from the compiled presolver excludes every SRG with these parameters. -/
theorem reject_sound {p : Parameters} (h : reject p = true) : ¬ HasSRGEquations p := by
  unfold reject at h
  split at h
  next hConf =>
    rcases hConf with ⟨hm, hv, hk, hl⟩
    rintro ⟨A, hs, hr, hA⟩
    have hkQ : (p.k : ℚ) = 2 * (p.mu : ℚ) := by exact_mod_cast hk
    have hlQ : (p.lambda : ℚ) + 1 = (p.mu : ℚ) := by exact_mod_cast hl
    have hSq : A * A = -A + (p.mu : ℚ) • 1 + (p.mu : ℚ) • onesMatrix (Fin p.v) (Fin p.v) := by
      have h1 : (p.lambda : ℚ) - (p.mu : ℚ) = -1 := by linarith
      have h2 : (p.k : ℚ) - (p.mu : ℚ) = (p.mu : ℚ) := by linarith
      simpa [h1, h2] using hA
    obtain ⟨x, y, hz⟩ := has_rational_squares hv A hs (fun i => hkQ ▸ hr i) hSq
    have hn := nat_squares_of_rat (v := p.v) (by omega) hz
    simp [hn] at h
  next => contradiction

#print axioms reject_sound

end SRG
