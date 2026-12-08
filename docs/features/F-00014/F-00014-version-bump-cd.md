---
schema: 3
uid: F-00014
type: feature
slug: version-bump-cd
state: active
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/9
evidence: []
---

# Start CD after a version bump merges

## Scope

When a reviewed merge advances the package version on main, enter the [reviewed release flow](../F-00013/F-00013-release-automation.md "F-00013") automatically after native CI. Ordinary changes keep their native checks. A manual recovery must identify the exact eligible merge.

## Acceptance

- Compare the parsed project.version at the main push's previous and resulting commits. Ignore unchanged values including dependency-only edits. Reject a regression, unsupported version, missing changelog entry, untrusted source or stale main.
- Require successful Ubuntu, Windows and macOS jobs for the exact resulting SHA. Hand off once, handle duplicate events and reruns safely, and stop on an ambiguous outcome. Document how GitHub triggers the handoff with its built-in credentials.
- Keep the existing single reviewed artifact, annotated tag and draft checks, independent TestPyPI and production approvals, index verification, installation tests and conditional public Release. Retain fixed-source recovery and historical read-only verification.
- Exercise trusted and untrusted events, version comparisons, failed CI, duplicate handoffs and stable release identities in offline fixtures. Validate the workflows and rerun the existing release and register tests. This change itself keeps the current package version.
