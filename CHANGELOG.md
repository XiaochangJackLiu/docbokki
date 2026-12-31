# Changelog

## Unreleased

- [Hand off unfinished work](README.md#hand-off-unfinished-work) with standalone Tasks, independently reviewed Plans and `docbokki next`. Inspect blockers across Features, pause with a next step and record manual or command verification.
- Preview the optional v4 upgrade with `docbokki init --execution --dry-run`. Upgrade v2 or v3 directly after updating all clients. Existing register formats remain readable.
- The CLI now uses a bundled ontology for document types, lifecycles, approval rules and typed relationships. Checks use the package’s own rules and the selected Git tree.

## 0.4.0

Plan releases in Git with two optional document types, Roadmaps and Milestones. Existing projects can keep their current register format.

- Follow the [planning walkthrough](README.md#plan-a-release) or ask the matching agent skill to trace Feature acceptance to evidence in the [0.4 Milestone](docs/milestones/M-00001-0-4-release-planning.md).
- Group Features into Milestones and show outstanding scope with `docbokki milestone ID`. Link Milestones from Roadmaps to see distinct Feature counts. A maintainer confirms completion against a reviewed revision.
- Opt in to Roadmaps with `docbokki init --planning` in an existing version 2 `docs/` register. Publish multiple reviewed plans, select a primary and read Now, Next and Later in Markdown or JSON. Before upgrading the register to version 3, update the CLI on every checkout and in CI. Version 0.3.3 cannot read the new format.

## 0.3.3

This entry covers the first distribution of the CLI and matching Agent Skill.

- Initialize a Git-backed document register with `docbokki init`. Preview the changes with `--dry-run` and browse linked records in `docs/index.md`. Existing `records/` registers keep their paths.
- Track Features, Architecture, Designs, Decisions and Terms as Markdown with YAML front matter. Each type has its own sequence of five-digit IDs. A standalone Design can link to several Features.
- Validate document links, commit-backed delivery evidence and approvals for the exact reviewed content with `docbokki check`. Use `check --staged` to inspect the register as it will be committed.
- Install the CLI for CPython 3.13.5 or later in the 3.13 series. To use it with an agent, copy the matching Skill separately from the reviewed source. [Installation guide](README.md#install-the-cli)

Native CI passed on Linux, Windows and macOS. The wheel and source distribution on TestPyPI matched the reviewed digests, and the downloaded wheel passed a fresh Linux installation and CLI smoke test. [Native CI](https://github.com/XiaochangJackLiu/docbokki/actions/runs/48069524692) · [TestPyPI rehearsal](https://github.com/XiaochangJackLiu/docbokki/actions/runs/48071136757)
