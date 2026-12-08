---
schema: 3
uid: F-00011
type: feature
slug: first-pypi-release
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/7
evidence:
- stage: delivery
  commit: 1e0e76ec6e2ffe475e40b898aea97b4c3352751671f69342f3facddb2be263ea
  path: .github/workflows/publish.yml
- stage: acceptance
  commit: 1e0e76ec6e2ffe475e40b898aea97b4c3352751671f69342f3facddb2be263ea
  path: scripts/check_release.py
  command: uv build --no-create-gitignore && uv run --locked python scripts/check_release.py dist
- stage: acceptance
  commit: 1e0e76ec6e2ffe475e40b898aea97b4c3352751671f69342f3facddb2be263ea
  path: tests/hooks.py
  command: sh tests/run.sh && uv run --locked python tests/native_ci.py linux
---

# Prepare the first PyPI distribution

Prepare the CLI and matching Agent Skill for a first public Python package release. Propose 0.3.3, the final version following the repository’s release candidates. The owner confirms the name, version and artifacts before any later index upload.

## Scope and acceptance

- Build a wheel and source distribution from one clean source revision with pinned uv and managed Python. Verify metadata, Python bounds, dependencies, Markdown project description, license and archive inventory. Compare hashes on rebuild and install both formats in isolation.
- Exercise the installed console command and the same-version Skill in a fresh Git repository. Distinguish local Linux results from the native CI results on the baseline.
- Prepare an explicitly dispatched Trusted Publishing workflow with independent test and production approvals. Use one pair of reviewed artifacts, separate GitHub environments and short-lived OIDC credentials. Ordinary main CI continues to test only.
- Document the owner’s account and environment setup, TestPyPI installation rehearsal, exact digest check and production decision. A failed rehearsal stops promotion. After publication, yank a defective release and issue a corrected version.
- This preparation stays local. Publishing, creating tags, changing account settings and granting access are separate owner actions.

## Verification notes

### Delivery 1

Local manual publishing candidate with separate protected environments. The working tree includes the release runbook, package description and distribution verifier. No index uploads or GitHub configuration changes were performed.

### Acceptance 2

Linux x86_64, uv 0.13.13, CPython 3.13.18. Clean builds matched. Wheel SHA-256 02555c6cab2c6614092606071be7da7da3c305f6115dcc12552f5e7a1d2fd58d and sdist b1c5e17aa00f1783b221379a38ef572ea990d66813b0ee89108e8b8d3aef7a55. Rebuilding the sdist reproduced the wheel. Both archives passed Twine strict and exact inventory, metadata, MIT and privacy checks. Each installed console entry point registered and validated a Feature with the matching copied Skill. Digest mismatch, extra files, simulated altered TestPyPI bytes and yanked files were rejected.

### Acceptance 3

Full Linux regression, native entry point, hook and historical receipt checks passed. The public baseline passed all three native CI jobs. The local release candidate was exercised on Linux. macOS, Windows, hosted dispatch and real index installation remain future release gates.
