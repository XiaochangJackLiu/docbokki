---
schema: 3
uid: F-00008
type: feature
slug: docs-register
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/3
evidence:
- stage: delivery
  commit: 6e62c64a3823f71561dc0afa6f455a1e4c953b8cf92d81b9544f86ea17f81407
  path: src/docbokki/project.py
- stage: acceptance
  commit: 6e62c64a3823f71561dc0afa6f455a1e4c953b8cf92d81b9544f86ea17f81407
  path: tests/hooks.py
  command: sh tests/run.sh
---

# Initialize project documents under docs

Generate a single grouped index with links, IDs, titles and states. Preserve existing documentation and legacy registers, reject ambiguous or partial layouts, and scope transactions to managed files. Verify dry runs, repeat initialization, staged checks, draft collision repair and clean wheel installation.

## Verification notes

### Delivery 1

New registers use the docs scaffold and a single grouped index. Existing legacy registers retain their paths, IDs and approval bytes.

### Acceptance 2

The Linux clean checkout and installed wheel passed fresh, mixed, legacy, staged, concurrent-allocation and collision-repair checks. Actual commit hooks and interrupted transaction recovery passed. The original published seven-record register validated with its four approvals.
