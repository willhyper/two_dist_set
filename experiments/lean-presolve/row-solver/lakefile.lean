import Lake
open Lake DSL
package srg_lean_rows
@[default_target]
lean_lib RowBounds
lean_lib RowSolver
@[default_target]
lean_exe srg_rows where
  root := `RowMain
