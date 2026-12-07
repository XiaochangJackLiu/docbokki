# Evidence relocation and review scope

The source is the independently backed-up SHA-1 main commit `f159d69b09a948e83e6e10281ebd2ff4d97cb2f8` (25 commits). The verified bundle has file SHA-256 `157b70ae322b84dd6641115da1541a317d18e65a72db1c95fb6ca08fe79e15dd`. This repository starts a separate native SHA-256 history. Its import commits describe work performed during relocation.

Preserve the seven document IDs, titles, slugs, prose, links and recorded verification results. Preserve the delivered Feature, proposed Decision and draft Term. Present the four formerly accepted Features as delivered candidates with empty approvals. A new review must name a fixed commit. The old receipts, exact reviewed candidate bytes, evidence file versions and legacy JSON sources are historical artifacts. Store them outside the live register and package. The manifest maps each source commit, blob and path to independently inspectable destination coordinates and raw byte digests.

## Compatibility boundary

The existing hook rejects live legacy JSON. The existing runtime recognizes a legacy source at its old register path. A narrowly scoped additional lookup will recognize the same source bytes in a fixed archive path. It must verify identity, blob and ancestor, while preserving ordinary validation, receipt and lifecycle rules. The packaging change requires a new candidate wheel and separate runtime checks. Tests tied to a SHA-1 fixture or an accepted live Feature need an independent fixture in the new history. Use the tracked hooks on every commit.

## Acceptance

Verify every mapped artifact against the original store and a clean clone of the new repository. Require the full test suite to pass. Reject altered evidence, substituted legacy inputs and false approvals. Verify unchanged prose, links and evidence semantics against the seven source records. Confirm the four review candidates have no active receipts, identify their exact candidate commit and blobs, compare the wheels and revalidate the original bundle. Publication and acceptance of these four candidates require separate actions.
