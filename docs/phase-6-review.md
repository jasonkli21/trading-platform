# Independent Phase 6 review

## Initial hypotheses and experiments

Recorded after reading the product, architecture and Phase 5 review and inspecting the new reader and CLI, before reading the Phase 6 plan or status. The review base and HEAD both resolve to `9674e1d5d597ac0f820c617e6816b2a5cc50e73f`. Phase 6 is entirely in the initial working tree. The index is clean.

The highest risk is a synthetic backtest reproducing a plausible return while the cutoff is only enforced on the selected price, with later membership, filing comparatives, readiness or quality flags entering through another path. A second risk is conditioning the universe on still having a price after a delisting. A third is proving completeness by comparing two views produced by the same transform. A fourth is exporting plausible M2 bars while dropping a required action, a source gap or its eligibility date.

The first independent experiment freezes a decision with a known listing and bars, then adds a different issuer whose publication precedes the cutoff but whose commit confirmation follows it. Query observed and reconstructed at both cutoffs and compare the combined panel with single-date calls. Independently calculate expected coverage and record whether each mode changes. Also compare a scoped request before and after a revision to an unrelated instrument and remove retained evidence before a read-only verification. The first cold-run attempt hit the sandbox restriction on loopback bind. The review will use a disposable PostgreSQL 16 cluster on loopback with synthetic inputs.
