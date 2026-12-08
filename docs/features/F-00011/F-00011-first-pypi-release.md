---
schema: 3
uid: F-00011
type: feature
slug: first-pypi-release
state: planned
approval: null
pull_requests: []
evidence: []
---

# Prepare the first PyPI distribution

Prepare the CLI and matching Agent Skill for a first public Python package release. Propose 0.3.3, the final version following the repository’s release candidates. The owner confirms the name, version and artifacts before any later index upload.

## Scope and acceptance

- Build a wheel and source distribution from one clean source revision with pinned uv and managed Python. Verify metadata, Python bounds, dependencies, Markdown project description, license and archive inventory. Compare hashes on rebuild and install both formats in isolation.
- Exercise the installed console command and the same-version Skill in a fresh Git repository. Distinguish local Linux results from the native CI results on the baseline.
- Prepare an explicitly dispatched Trusted Publishing workflow with independent test and production approvals. Use one pair of reviewed artifacts, separate GitHub environments and short-lived OIDC credentials. Ordinary main CI continues to test only.
- Document the owner’s account and environment setup, TestPyPI installation rehearsal, exact digest check and production decision. A failed rehearsal stops promotion. After publication, yank a defective release and issue a corrected version.
- This preparation stays local. Publishing, creating tags, changing account settings and granting access are separate owner actions.
