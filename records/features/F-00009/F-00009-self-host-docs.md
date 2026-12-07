---
schema: 3
uid: F-00009
type: feature
slug: self-host-docs
state: planned
approval: null
pull_requests: []
evidence: []
---

# Document the architecture and relocate the repository register

Give readers one entry point for this repository’s architecture and formal register under `docs/`. Place a human-maintained architecture guide beside the generated index. Keep the guide discoverable when the CLI regenerates the index.

## Scope

Relocate this repository’s formal records as a single unit. Preserve record IDs, immutable slugs, exact formal Markdown bytes, allocation lineage and approvals. Account for existing reader links and historical evidence at their original commit and path. Keep other projects’ legacy registers readable.

## Acceptance criteria

- From a full clean clone, install the CLI, check the worktree and staged register, and open the architecture guide from the generated index.
- Verify every relocated record against its prior blob, all four existing approval receipts against their reviewed versions, and every evidence file at its original coordinates.
- Verify internal links, index regeneration, and the treatment of human-authored files and former entry paths. Reject ambiguous roots, partial or changed moves, and unverifiable approvals.
