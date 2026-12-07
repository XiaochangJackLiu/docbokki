---
schema: 3
uid: F-00002
type: feature
slug: markdown-records
state: accepted
approval:
  commit: 500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150
  blob: a2ce69fd011f3adf20314bdccf41c659e814f3bfc856ace53777fcd4336cef9a
pull_requests: []
evidence:
- stage: delivery
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/fe0a82767c52970cab7885418bd7a3907086c0ae/.agents/skills/docbokki/scripts/migration.py.snapshot
- stage: acceptance
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/fe0a82767c52970cab7885418bd7a3907086c0ae/tests/run.sh.snapshot
  command: sh tests/run.sh
---

# Read and verify Markdown records

An author can open a formal record in Git and read it without running a formatter. The [storage decision](../../decisions/D-00001-keep-formal-records-in-git.md "D-00001") explains why the register lives alongside the code.

## Acceptance criteria

- Migrate the existing register with its IDs, relationships and historical [acceptance evidence](../../terms/T-00001-acceptance-evidence.md#definition "T-00001") intact.
- Detect a broken link, an incorrect target and a stale approval while leaving command examples readable.
- Copy the skill directory into an empty Git repository. Register a document, follow a term to its definition and read the same source through the CLI.

## Verification notes

### Delivery 1

Converted the three existing short-ID records into Markdown and retained their original Git versions.

### Acceptance 2

Codex verified all 15 test groups in a fresh full clone. The standalone skill registered records, rendered a term link to its definition and returned matching Markdown and JSON from the same file. Old JSON approval failed against Markdown; fresh review succeeded.
