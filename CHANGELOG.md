# Changelog

## Unreleased

## 0.7.0

Find the instructions behind a change and verify what the team reviewed. Try `docbokki search "CSV"` in your project, then use `docbokki context F-00001` with one of your Feature IDs. Existing projects can use all three queries without migration.

- [Trace a Feature](README.md#trace-a-feature) with `docbokki context FEATURE` or `--json`. Follow cited Designs, Decisions, Guides and Milestones with their review states. Inspect the original evidence commit, file and recorded command without executing it. Both views report omissions and work without a register upgrade.
- [Find a procedure](README.md#find-a-procedure) with `docbokki search` and trace direct citations and formal relationships with `docbokki backlinks`. Both offer terminal and JSON results with paths and source lines.
- Maintain procedures as [Guides](README.md#give-a-procedure-its-own-review-history) when they need independent review. Only active Guides are current instructions. Draft and retired Guides remain visible with their state.
- Guide creation requires an explicit upgrade to register v5. Update every client and CI job before running `docbokki init --guides --dry-run` and then `docbokki init --guides` on an existing v2, v3 or v4 project. Older clients including 0.5.0 cannot validate v5. Ordinary runbooks keep their paths.

## 0.5.0

[Hand off unfinished work](README.md#hand-off-unfinished-work) to a teammate or coding agent from a clean Git checkout. Plans and Tasks bring the total to nine document types.

- Use `docbokki next` to find an open Task, explain blockers and show paused work. Filter by Feature or follow the order in a reviewed Plan. Use `--json` for the same information in an agent workflow.
- Record prerequisites across Features, a reason and next step when pausing, and the observed outcome of a command or manual check. A Task needs a current passing result before it can finish.
- The CLI uses a [bundled ontology](docs/architecture/A-00004-document-ontology.md) to validate document types, lifecycles, review requirements and relationships.

**Upgrading from 0.4.0** — Existing registers keep their format. Update all clients, agent skills and CI jobs to 0.5.0 before enabling execution. In a v2 or v3 `docs/` register, run `docbokki init --execution --dry-run` to preview, then `docbokki init --execution` to opt into v4. Older clients cannot read v4.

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
