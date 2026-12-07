---
schema: 3
uid: F-00009
type: feature
slug: self-host-docs
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/4
evidence:
- stage: delivery
  commit: 3ab4cd391d4546a1870c6181775e657c283307ce9145ebcc31277b149fbb8a78
  path: docs/architecture/A-00002-runtime.md
- stage: acceptance
  commit: 3ab4cd391d4546a1870c6181775e657c283307ce9145ebcc31277b149fbb8a78
  path: tests/run.sh
  command: sh tests/run.sh
---

# Document the architecture and relocate the repository register

Move this repository’s register to `docs/` and make its maintained architecture discoverable from the generated index. Build on [the documentation register](../F-00008/F-00008-docs-register.md "F-00008"). The registrar owns formal paths, IDs and metadata. Authors maintain the Markdown narrative.

## Document contract

- **Architecture** records describe long-lived boundaries and data flow across the repository. Give them a repository-wide, five-digit `A` namespace and store them in `docs/architecture/`. Cover CLI and Skill responsibilities, allocation and storage, index generation, validation, evidence and compatibility in the initial runtime architecture. Preserve reviewed revisions and their receipts.
- **Design** describes how a substantial Feature will be implemented. Register every standalone Design once under `docs/design/` with a repository-wide five-digit `DS` ID, whether it affects one Feature or several. The Design links to each affected Feature, and those Features link back to the same canonical Design. Small designs can live in the Feature body without a separate ID.
- **Decision** captures why an option was chosen. Link designs and architecture to the relevant Decision, such as [the proposed Git storage decision](../../decisions/D-00001-keep-formal-records-in-git.md "D-00001"). Index Decisions separately. Link uses of formal terms to the specific definition, as in [acceptance evidence](../../terms/T-00001-acceptance-evidence.md#definition "T-00001").
- Generate one `docs/index.md` from validated records, with linked ID, title and status for Architecture, Feature, Design, Decision and Term. Relative Markdown links must resolve to the indicated stable ID. Author edits belong in the source records.

Illustrative paths and index link syntax (numbers are examples; only the registrar may allocate them):

```text
docs/index.md
docs/architecture/A-00001-runtime.md
docs/features/F-00009/F-00009-self-host-docs.md
docs/design/DS-00001-register-relocation.md

[Runtime architecture](architecture/A-00001-runtime.md "A-00001")
[Register relocation design](design/DS-00001-register-relocation.md "DS-00001")
```

## Delivery order and acceptance

1. Establish registrar and index support before adding formal Architecture or Design records. Exercise allocation, canonical global paths, reciprocal Design–Feature links, generated groups, staged validation, shared-worktree allocation, clone collision detection and exact-version review. Reject dangling links, mismatched IDs, Feature-nested Design files, missing return links and duplicate identities. An association that would change an approved record must fail without a partial write. Keep existing Feature, Decision and Term behavior.
2. Move the self-hosted register in an isolated change. Compare all prior formal files by ID, bytes and Git blob. Verify allocation history, four receipts at their reviewed commits, and every evidence or migration source at its pinned commit and path. Reject partial moves, competing roots, simultaneous payload changes and unverifiable proofs. Preserve unrelated prose.
3. Publish a single reader entry from the former register landing page to the new index. Update current repository guidance, verify old pinned links against immutable history, and document the boundary for former branch-relative deep links. Keep a single live register and continued support for other projects using the legacy root.
4. Register the runtime Architecture through the CLI. From a clean full clone, install the package and verify the CLI can show and check the records, validate staged content and regenerate the same index. Follow the architecture entry and inter-document links. Exercise separate and shared Design records in a fixture; creation of a standalone Design for this repository depends on its scope.

This revision defines the plan. Changes to registrar behavior, relocation and the architecture content are separately reviewable.

- [Runtime architecture](../../architecture/A-00002-runtime.md "A-00002")

## Verification notes

### Delivery 1

The CLI registered the runtime architecture and generated its index entry. The preceding relocation preserved the Git file mode and blob of all eleven existing records.

### Acceptance 2

A full Linux x86-64 clone running CPython 3.13.18 passed all 29 reported test groups, including installed-wheel, real commit hook, allocation, reciprocal Design links, version review and relocation checks. All four prior receipts, twenty historical evidence entries and three migration sources resolved. Native Windows was not rerun for this candidate.
