---
schema: 3
uid: F-00010
type: feature
slug: native-ci
state: active
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/5
evidence: []
---

# Test main on three native operating systems

Run the project’s regression checks on GitHub-hosted Linux, native Windows and macOS after changes reach main. Validate the same workflow on the repository’s CI task branch during draft review.

## Acceptance

- Each platform starts with a clean full-history checkout, installs the pinned uv and managed CPython, resolves the locked development environment and checks the real register.
- Build and install the wheel and exercise its console command on each native OS. Verify new documents, exact receipts or historical evidence, staged validation and concurrent worktree allocations. Label POSIX-only shell and hook coverage explicitly.
- Use immutable action pins, read-only permissions and no repository secrets or publishing steps. Report the actual job conclusions and any runner or permission blockers.
