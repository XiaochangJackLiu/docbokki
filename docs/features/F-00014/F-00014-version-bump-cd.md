---
schema: 3
uid: F-00014
type: feature
slug: version-bump-cd
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/9
evidence:
- stage: delivery
  commit: 4e5b724bad4a5151c1560e321f6d315e133fbfbb88479ef700d2011b8be0f428
  path: .github/workflows/version-handoff.yml
- stage: acceptance
  commit: 4e5b724bad4a5151c1560e321f6d315e133fbfbb88479ef700d2011b8be0f428
  path: tests/version_gate.py
  command: uv run --locked python tests/version_gate.py -v
- stage: acceptance
  commit: 4e5b724bad4a5151c1560e321f6d315e133fbfbb88479ef700d2011b8be0f428
  path: tests/run.sh
  command: sh tests/run.sh && uv run --locked python tests/native_ci.py linux
- stage: acceptance
  commit: f442057be8114626ec1a87cfac6467ffa57f8d76739c67a4e64d2ca4c5efbefd
  path: tests/version_gate.py
  command: sh tests/run.sh && uv run --locked python tests/native_ci.py darwin
---

# Start CD after a version bump merges

## Scope

When a reviewed merge advances the package version on main, enter the [reviewed release flow](../F-00013/F-00013-release-automation.md "F-00013") automatically after native CI. Ordinary changes keep their native checks. A manual recovery must identify the exact eligible merge.

## Acceptance

- Compare the parsed project.version at the main push's previous and resulting commits. Ignore unchanged values including dependency-only edits. Reject a regression, unsupported version, missing changelog entry, untrusted source or stale main.
- Require successful Ubuntu, Windows and macOS jobs for the exact resulting SHA. Hand off once, handle duplicate events and reruns safely, and stop on an ambiguous outcome. Document how GitHub triggers the handoff with its built-in credentials.
- Keep the existing single reviewed artifact, annotated tag and draft checks, independent TestPyPI and production approvals, index verification, installation tests and conditional public Release. Retain fixed-source recovery and historical read-only verification.
- Exercise trusted and untrusted events, version comparisons, failed CI, duplicate handoffs and stable release identities in offline fixtures. Validate the workflows and rerun the existing release and register tests. This change itself keeps the current package version.

## Verification notes

### Delivery 1

The controller compares the exact native main push boundary, checks the merged PR and dispatches the existing protected publisher. The publisher independently verifies the source and rejects duplicate automatic requests before building.

### Acceptance 2

Eleven offline scenarios using actual Git commits passed, covering unchanged and dependency-only changes, multi-commit merges, invalid versions and changelogs, failed CI, source identity, duplicate handoffs and fixed-source recovery. The workflow shell with an offline gh substitute issued one exact request on the eligible path and none when main moved.

### Acceptance 3

A clean Linux clone passed the full regression, installed-wheel smoke, fifteen existing release scenarios, staged hooks and historical approvals. actionlint 1.7.12 and Ruff passed. Rebuilt 0.3.3 wheel and sdist matched the published digests. Release dispatch, real uploads and publication were not exercised.

### Acceptance 4

The full macOS regression and installed-wheel checks passed, including 16 handoff tests and 15 release tests. Offline cases cover overlapping pushes, owner authorization, partial CI retries, mismatched run history and recovery after main advances. The runbook asks maintainers to pause merges until publication finishes. No hosted dispatch or upload was attempted.
