-- Adapted from pstack statechart/lean/Extract.lean. See references/pstack-LICENSE.md.
import Lean

open Lean

def main (args : List String) : IO Unit := do
  let [query] := args | throw <| IO.userError "expected one theorem name"
  initSearchPath (← findSysroot)
  let env ← importModules #[{module := `Subject}] {}
  let target := query.toName
  let some (.thmInfo info) := env.find? target
    | throw <| IO.userError "target is not a theorem"
  let some idx := env.getModuleIdxFor? target
    | throw <| IO.userError "target has no defining module"
  unless env.header.moduleNames[idx.toNat]! == `Subject do
    throw <| IO.userError "target belongs to an imported module"
  let ctx : Core.Context := {fileName := "Subject.lean", fileMap := default}
  let axioms ← (collectAxioms target : CoreM (Array Name)).toIO' ctx {env}
  let statement ← ((Meta.ppExpr info.type).run' : CoreM Format).toIO' ctx {env}
  IO.println <| (Json.mkObj [
    ("theorem", toJson info.name.toString),
    ("statement", toJson statement.pretty),
    ("axioms", toJson (axioms.map Name.toString))
  ]).compress
