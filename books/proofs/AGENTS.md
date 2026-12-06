# AGENTS.md — Proofs

Read the root and `books/AGENTS.md` first. **A reference work, not a course**: no curriculum,
chapters, tiers or board (`qualification: Reference`, `tier_axis: {}`, `oracles: []`). Every
book links here, by `:::prove <slug>`, from the line that states an unproved result.

- **One page per proof**, named by its slug in `proofs.yaml`: the statement, the proof in the
  shortest form a reader can follow (not the shortest form), and a figure where the proof *is*
  a picture.
- **`proofs.yaml` records who is examined on each proof**, so a page reads *Prove it to me* in
  a course that teaches it and **Beyond your course** elsewhere. A new proof is an entry, a
  page and the `:::prove` link in the book that needs it.
- **A definition is not a theorem and a convention is not a theorem**: the test is whether a
  reader could reasonably ask *why*.
- **No verifiable computation**: a bank added here would need an oracle, not a special case.
