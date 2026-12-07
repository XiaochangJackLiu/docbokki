---
schema: 3
uid: F-00005
type: feature
slug: portable-cli
state: accepted
approval:
  commit: 500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150
  blob: 2f5cfff9eb5fef112218e6806dad981f5ac33f1736cba0ed2faa4b5471396ca3
pull_requests: []
evidence:
- stage: delivery
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/756d8e1f4593e9675298cba05bec131e540dcb4d/.agents/skills/docbokki/scripts/docbokki/locking.py.snapshot
- stage: acceptance
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/756d8e1f4593e9675298cba05bec131e540dcb4d/tests/hooks.py.snapshot
  command: UV_OFFLINE=true sh tests/run.sh
- stage: acceptance
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/4048bf3a1732d9ad2e560ee2c8602b68add22f8d/tests/hooks.py.snapshot
  command: uvx --python 3.13.5 --from <candidate-wheel> docbokki check
- stage: acceptance
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/b1b171835de8968f521ad7993dca40ab33beb307/tests/hooks.py.snapshot
  command: git ls-files --eol -- records
- stage: acceptance
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/b1b171835de8968f521ad7993dca40ab33beb307/tests/hooks.py.snapshot
  command: docbokki check
---

# Run the docbokki command across platforms

Provide one packaged command for users and agents. Retire the historical migration commands and shell launchers. Coordinate writers across linked worktrees on supported operating systems and preserve the existing register. Verify the wheel from a clean Linux clone and deliver the exact artifact for a separate native Windows smoke test.

## Verification notes

### Delivery 1

CLI and Skill version 0.3.0 expose one console entry point and eleven subcommands. Linux retains the shared Git-directory lock and the native Windows backend identifies a kernel mutex by that directory. The former user launchers and historical migration commands were removed.

### Acceptance 2

Linux regression passed in a clean clone, including original record and receipt verification, isolated Skill installation, real Git hooks and independent-clone collisions. The handoff wheel was also run with uvx in an empty Git repository and in two linked worktrees with eight concurrent registrations. Artifact size 21541 bytes; SHA-256 bc00f6171cece2fec4467203342be3380a328030a6a25762305047a29f004921. Native Windows verification is pending.

### Acceptance 3

The 0.3.1 candidate permits CPython 3.13.5 through the 3.13 series. The same wheel passed initialization, link, conflict and parallel-worktree smoke tests on Linux with 3.13.5 and 3.13.18. The full regression groups passed with the pinned development interpreter. SHA-256 84db923e9ddc1b07ec82bf64a656bf1aa9ff6ca16b9fcbf45c0350a7c6d3e77d. All runtime dependencies resolved offline for Windows x64 CPython 3.13.5 using official wheels checked against the lock. Native Windows execution remains pending.

### Acceptance 4

The Windows 11 tester reproduced CRLF worktree checkouts with 0.3.1 and verified eight unique concurrent Term allocations after manually applying local LF attributes. The 0.3.2 candidate now initializes scoped attributes. On Linux with core.autocrlf=true, fresh worktrees kept the reviewed blob and LF bytes, auxiliary notes checked out as CRLF, and manual CRLF edits to the approved record were rejected. An older checkout reported recovery guidance without modifying files. The same 0.3.2 wheel passed the checkout and concurrency tests on Linux CPython 3.13.5 and 3.13.18. Candidate SHA-256 2e2e5bfd497c24179dabf54f68adac648b0c773be103b0f81e44a6d251bdb37d. The native Windows rerun of this exact candidate is pending.

### Acceptance 5

An independent native Windows 11 run used offline uvx, CPython 3.13.5 and the 0.3.2 wheel with SHA-256 2e2e5bfd497c24179dabf54f68adac648b0c773be103b0f81e44a6d251bdb37d. Init dry-run made no writes. Init, repeated init, Feature registration, show and check passed. With repository-local core.autocrlf=true, both new worktrees checked out the formal Feature as i/lf w/lf. Each concurrently registered four Terms. The eight distinct Term IDs covered sequence numbers 00001 through 00008 and check reported five records in each worktree.
