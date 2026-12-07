import Lean

namespace SRGRow
structure Equation where
  mask : Nat
  rhs : Nat
  deriving Inhabited, Repr
structure State where
  equations : Array Equation
  caps : Array Nat
  values : Array (Option Nat)
  deriving Inhabited

def bit (i : Nat) : Nat := 1 <<< i

def has (mask i : Nat) : Bool := (mask &&& bit i) != 0

/-- Subtract contained equations. Successful subtraction strictly decreases
one mask or removes a row. A negative residual is rejected before Nat subtraction. -/
partial def eliminate (equations : Array Equation) : Option (Array Equation) := Id.run do
  let mut rows := #[]
  for e in equations do
    if e.mask == 0 then
      if e.rhs != 0 then return none
    else rows := rows.push e
  rows := rows.qsort (fun a b => a.mask < b.mask)
  for i in [:rows.size] do
    for j in [i+1:rows.size] do
      let a := rows[i]!
      let b := rows[j]!
      if (a.mask &&& b.mask) == a.mask then
        if b.rhs < a.rhs then return none
        rows := rows.set! j ⟨b.mask - a.mask, b.rhs-a.rhs⟩
        return eliminate rows
  return some rows

def assign (s : State) (i value : Nat) : Option State := Id.run do
  if value > s.caps[i]! then return none
  if let some old := s.values[i]! then
    return if old == value then some s else none
  let mut equations := #[]
  for e in s.equations do
    if has e.mask i then
      if value > e.rhs then return none
      equations := equations.push ⟨e.mask - bit i, e.rhs-value⟩
    else equations := equations.push e
  return some { s with equations, values := s.values.set! i (some value) }

/-- Exact nonnegative-integer propagation, with no floating point or timeout. -/
partial def propagate (s : State) : Option State := Id.run do
  let some equations := eliminate s.equations | return none
  let mut s := { s with equations }
  for i in [:s.caps.size] do
    if s.values[i]!.isNone && s.caps[i]! == 0 then
      let some next := assign s i 0 | return none
      return propagate next
  let mut changed := false
  for e in s.equations do
    let mut capacity := 0
    for i in [:s.caps.size] do
      if has e.mask i then capacity := capacity+s.caps[i]!
    if e.rhs > capacity then return none
    for i in [:s.caps.size] do
      if has e.mask i then
        if e.rhs == 0 then
          let some next := assign s i 0 | return none
          return propagate next
        if e.rhs == capacity then
          let some next := assign s i s.caps[i]! | return none
          return propagate next
        if e.rhs < s.caps[i]! then
          s := { s with caps := s.caps.set! i e.rhs }
          changed := true
    if e.mask != 0 && (e.mask &&& (e.mask-1)) == 0 then
      for i in [:s.caps.size] do
        if has e.mask i then
          let some next := assign s i e.rhs | return none
          return propagate next
  if changed then return propagate s
  return some s

partial def search (s : State) : Array (Array Nat) := Id.run do
  let some s := propagate s | return #[]
  let mut choice := none
  for i in [:s.caps.size] do
    if s.values[i]!.isNone then
      match choice with
      | none => choice := some i
      | some j => if s.caps[i]! < s.caps[j]! then choice := some i
  match choice with
  | none => return #[s.values.map (fun v => v.getD 0)]
  | some i =>
    let mut answers := #[]
    for v in [:s.caps[i]!+1] do
      if let some next := assign s i v then
        answers := answers ++ search next
    return answers
end SRGRow
