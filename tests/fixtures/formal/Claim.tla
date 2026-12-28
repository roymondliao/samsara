---- MODULE Claim ----
EXTENDS Naturals, FiniteSets
Sessions == {"A", "B"}
VARIABLES active, finished
Init == active = {} /\ finished = {}
Claim(s) ==
    /\ s \notin (active \cup finished)
    /\ active = {}
    /\ active' = active \cup {s}
    /\ UNCHANGED finished
Release(s) ==
    /\ s \in active
    /\ active' = active \ {s}
    /\ finished' = finished \cup {s}
Done == finished = Sessions /\ UNCHANGED <<active, finished>>
Next == (\E s \in Sessions : Claim(s) \/ Release(s)) \/ Done
Exclusive == Cardinality(active) <= 1
====
