namespace Samsara

theorem reservedPeak (used peak limit : Nat)
    (within : used + peak ≤ limit) (allocated : Nat) (bounded : allocated ≤ peak) :
    used + allocated ≤ limit := by
  exact Nat.le_trans (Nat.add_le_add_left bounded used) within

end Samsara
