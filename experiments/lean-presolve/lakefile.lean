import Lake
open Lake DSL

package srg_lean_pilot

require combinatorial_designs from git
  "https://github.com/ericwang2004/combinatorial-designs-formalization" @
  "2f5c3f801e575a535881e8533750779c7074295f"

lean_lib SRGPresolve

@[default_target]
lean_lib SRGConference

@[default_target]
lean_exe srg_presolve where
  root := `SRGMain
