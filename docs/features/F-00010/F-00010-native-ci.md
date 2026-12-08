---
schema: 3
uid: F-00010
type: feature
slug: native-ci
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/5
evidence:
- stage: delivery
  commit: f0d4850cf45c47f4901a2b834e73ef97e32ff9d19591d6382fabd97310bab494
  path: .github/workflows/native-ci.yml
- stage: acceptance
  commit: f0d4850cf45c47f4901a2b834e73ef97e32ff9d19591d6382fabd97310bab494
  path: tests/native_ci.py
  command: GitHub Actions Native regression, run 47955900511
---

# Test main on three native operating systems

Run the project’s regression checks on GitHub-hosted Linux, native Windows and macOS after changes reach main. Validate the same workflow on the repository’s CI task branch during draft review.

## Acceptance

- Each platform starts with a clean full-history checkout, installs the pinned uv and managed CPython, resolves the locked development environment and checks the real register.
- Build and install the wheel and exercise its console command on each native OS. Verify new documents, exact receipts or historical evidence, staged validation and concurrent worktree allocations. Label POSIX-only shell and hook coverage explicitly.
- Use immutable action pins, read-only permissions and no repository secrets or publishing steps. Report the actual job conclusions and any runner or permission blockers.

## Verification notes

### Delivery 1

The workflow selects three hosted operating systems for pushes to main and for same-repository workflow review. Each runner installs the pinned uv, managed CPython and locked environment, builds the wheel and exercises its native CLI.

### Acceptance 2

All three jobs in the [hosted regression run](https://github.com/XiaochangJackLiu/docbokki/actions/runs/47955900511) passed. Ubuntu 24.04 and macOS 15 each ran the complete POSIX suite with real commit hooks. Windows Server 2025 ran the wheel console executable, concurrent worktrees, Architecture and Design, register relocation, historical approvals and archived evidence under native CPython. This run used the draft pull request event.
