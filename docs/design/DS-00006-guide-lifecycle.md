---
schema: 3
uid: DS-00006
type: design
slug: guide-lifecycle
state: active
approval:
  commit: 612947b4cbe031be1b1ec089cc7386639bf0129dfbeb03c4897655ce3b4285c9
  blob: 1f9e92375ba85ff5aa81632189fc643ea22cfe22a5a24a08ddf707a611b030ae
---

# Guide lifecycle and register opt-in

A maintainer needs to review a recovery procedure independently of the code it describes. A reader needs to see whether the procedure is current. Use an ordinary Markdown page whenever these lifecycle decisions add no value. The [discovery architecture](../architecture/A-00005-knowledge-discovery.md "A-00005") makes both forms discoverable.

## Proposed opt-in

Keep the current empty-project default at register v2. Searching and reading backlinks require no upgrade. Add `docbokki init --guides --dry-run` and `docbokki init --guides` for existing v2, v3 and v4 `docs/` registers. Propose v5 as the first register supporting Guide. Keep document schema 3 and preserve existing bytes, approvals, IDs and primary Roadmap. Legacy `records/` projects retain read access to discovery.

Register versions are cumulative. V5 enables the earlier planning and execution types but requires no instances of them. Upgrading clients and CI first is essential because 0.5.0 rejects v5. Using v4 for a new namespace would let old clients read a register whose full contents they cannot validate. A separate capability flag would require a second compatibility mechanism.

Preview the entire change, including the scoped LF rule and any collisions across newly enabled namespaces. Check ordinary files with reserved names, references that would become ambiguous, staged differences and paths occupied by symlinks. Report conflicting paths without writing anything. Only update settings, necessary attributes and the generated index as one recoverable operation. A repeated upgrade is a no-op. Do not move existing runbooks or create placeholder Guides.

## Author a Guide

Use `G` with the normal five-digit allocation and a flat path such as `docs/guides/G-00001-restore-cache.md`. Reserve this namespace only in enabled registers. Use the existing slug, collision repair and allocation rules. The following example assumes an enabled project with a cache Feature and a file named `restore.md`.

```md
For maintainers bringing an offline workstation back into service.

## Prerequisites

Keep a verified copy of the cache manifest.

## Procedure

1. Restore the cache from the approved archive.
2. Run the offline installation.

## Verification

Compare installed filenames and checksums with the manifest. Stop if any differ.
```

```sh
docbokki new guide --title "Restore the cache" --body-file restore.md --feature F-00001
docbokki show G-00001
docbokki backlinks F-00001
```

Require audience and purpose in the introduction and three nonempty H2 sections in the order shown. Allow an explicit “None” for prerequisites. Store membership in a final `## Documents` section, empty or a flat list of distinct bound Feature links. Generate it from repeated `--feature` values on creation. With no arguments, create an empty section. An explicit section in a complete body and command-line membership cannot be combined. A draft may add a Feature using `link GUIDE FEATURE` or revise the full list with `edit`. A mention elsewhere is a citation.

## Ontology and approval

During implementation, promote the Guide candidate and its `documents` relation in the [bundled ontology](../architecture/A-00004-document-ontology.md "A-00004"). Extend the loader's version checks and synchronize the reference copy. Set the minimum register to 5, bind the authored list as Guide → Feature with zero or more distinct targets and derive `documented_by` in reverse. Reject wrong types, missing targets, duplicates and mismatched paths. Do not add a reciprocal field to a Feature.

Create a draft. Show and review its committed text, then activate it with `state GUIDE active --reviewed REV`. Verify the exact candidate and receipt with the existing review machinery. Reopen an active Guide as draft and commit the reopening before editing. Require new review after any change. Allow terminal retirement from active, retaining the last approval. Only active Guides are current instructions. Label draft and retired hits in both renderers, including backlinks. A Guide's state never changes Feature progress.

## Review checkpoints

1. Demonstrate search and backlinks on the existing release runbook with the current register. Check that supporting citations never become Guide membership.
2. Test the v5 preview, interrupted writes, repeatability and rollback on v2 through v4. Include an ordinary file that looks like a Guide, an existing primary Roadmap, staged conflicts, legacy fixtures and 0.5.0 clients. Validate staged bytes independently.
3. In an isolated package, tighten the ontology relationship bound and demonstrate that creation and validation both follow it. Test an empty Guide membership, two Guides sharing one accepted Feature, a stale review, reopening, retirement, independent ID collisions and clean-clone parity.
4. Install both distributions. Follow the README and agent skill examples, check JSON against the terminal output, and verify that the accepted Feature and existing runbook remain byte-identical. Record actual evidence before seeking acceptance.

- [Find a procedure and trace it to its Features](../features/F-00019/F-00019-knowledge-discovery.md "F-00019")
