import RowSolver
open Lean SRGRow

def natArray (j : Json) : Except String (Array Nat) := do
  (← j.getArr?).mapM Json.getNat?

def solveRequest (j : Json) : Except String Json := do
  let masks ← natArray (← j.getObjVal? "masks")
  let rhs ← natArray (← j.getObjVal? "rhs")
  let caps ← natArray (← j.getObjVal? "caps")
  if masks.size != rhs.size then throw "equation length mismatch"
  if masks.any (fun m => m >= (1 <<< caps.size)) then throw "mask out of bounds"
  let equations := Array.zipWith (fun m b => Equation.mk m b) masks rhs
  let answers := search ⟨equations, caps, caps.map (fun _ => none)⟩
  return toJson answers

def main : IO UInt32 := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let answer := do solveRequest (← Json.parse line)
    let response := match answer with
      | .ok j => j
      | .error e => Json.mkObj [("error",toJson e)]
    output.putStrLn response.compress
    output.flush
  return 0
