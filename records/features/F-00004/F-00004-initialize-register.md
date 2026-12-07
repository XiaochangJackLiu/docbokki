---
schema: 3
uid: F-00004
type: feature
slug: initialize-register
state: accepted
approval:
  commit: 500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150
  blob: 7457d11d653bf571298d6b13d24c041645027ce551e1f7bd0d351d6ea8adc799
pull_requests: []
evidence:
- stage: delivery
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/94203d58eca4a2bea8eda198e82b3d54df93cde1/.agents/skills/docbokki/scripts/docbokki/project.py.snapshot
- stage: acceptance
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/94203d58eca4a2bea8eda198e82b3d54df93cde1/tests/hooks.py.snapshot
  command: UV_OFFLINE=true sh tests/run.sh
---

# Initialize a project register

Initialize an existing Git worktree with minimal project configuration, a reader entry point and an empty generated index. Preview the complete plan without writes, preserve conflicting files, and verify a repeat run leaves the worktree untouched. Accept by installing the wheel in a fresh Git repository, registering its first feature and validating the resulting index.

## Verification notes

### Delivery 1

The init command preflights the worktree and publishes the format marker, Markdown entry point and generated index together. Registered documents update the linked index.

### Acceptance 2

Codex ran all 21 integration groups on Debian Linux. A wheel built in a clean clone and installed with uvx initialized an empty Git repository, registered its first Feature and passed check and show. Worktree and Git file snapshots verified a read-only preview, repeat initialization and conflict refusal. Staged index, real commit hooks, migration, shared worktree allocation and cross-clone checks passed.
