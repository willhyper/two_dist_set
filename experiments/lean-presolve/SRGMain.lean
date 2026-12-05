import SRGPresolve

def main (args : List String) : IO UInt32 := do
  match args.map String.toNat? with
  | [some v, some k, some lambda, some mu] =>
    if SRG.reject ⟨v, k, lambda, mu⟩ then
      IO.println "infeasible"
    else
      IO.println "search"
    return 0
  | _ =>
    IO.eprintln "usage: srg_presolve v k lambda mu"
    return 2
