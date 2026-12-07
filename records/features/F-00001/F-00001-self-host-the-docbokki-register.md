---
schema: 3
uid: F-00001
type: feature
slug: self-host-the-docbokki-register
state: delivered
approval: null
migrated_from:
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  blob: 1502b473ee09477012d5c2cde3a63f4b958561ba8d94febbdf864dc2ba89144d
pull_requests: []
evidence:
- stage: delivery
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/756ea5496e7ee38842e25843ca94bc11d4df0700/.agents/skills/docbokki/identity.py.snapshot
- stage: acceptance
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/756ea5496e7ee38842e25843ca94bc11d4df0700/tests/smoke.sh.snapshot
  command: sh tests/smoke.sh
- stage: acceptance
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/756ea5496e7ee38842e25843ca94bc11d4df0700/tests/ids.sh.snapshot
  command: sh tests/ids.sh
---

# Self-host the docbokki register

Maintain this repository’s own feature, decision and terminology records through the bundled skill. Accept when the smoke suite demonstrates registration, stable identity, typed links, delivery and acceptance in Git and can read this feature.

- [Keep formal records in Git](../../decisions/D-00001-keep-formal-records-in-git.md "D-00001")

- [Acceptance evidence](../../terms/T-00001-acceptance-evidence.md#definition "T-00001")

## Verification notes

### Delivery 1

Per-type short IDs, common-directory allocation, merge lineage checks and guarded draft repair delivered with the self-hosted register.

### Acceptance 2

Exit 0 in a fresh full local clone. Six groups passed, including reviewed blob binding, stale candidates and protected IDs.

### Acceptance 3

Exit 0 in the same fresh clone. Six groups passed: linked worktree allocation, independent equal-blob collisions, repair restrictions, correctly merged draft links, feature paths, and historical approval isolation.
