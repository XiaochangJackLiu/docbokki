# docbokki

Docbokki is a Python CLI for maintaining linked project records in Git. Register Features, Architecture, Designs, Decisions and Terms as readable Markdown files. Enable planning to organize priorities in Roadmaps and track Feature acceptance in Milestones. Enable execution to share Tasks and order them in Plans. Use Guides to review procedures independently. The CLI assigns stable IDs, generates the index and checks that links, delivery evidence and review receipts resolve against the repository history.

## Install and try it

With Git, uv and CPython 3.13.5 or later in the 3.13 series, install the CLI from PyPI.

```sh
uv tool install --python 3.13 'docbokki==0.7.0'
docbokki --version
```

Try it from the root of a Git repository with full history.

```sh
docbokki init --dry-run
docbokki init
docbokki new feature --title "Offline install" --text "Install from a local cache."
docbokki list
docbokki check
```

Open the generated `docs/index.md` to browse the records. Use `docbokki show ID` with the ID printed by registration. Add `--json` for its machine-readable projection.

## Plan a release

The default register supports five document types. Roadmaps and Milestones require docbokki 0.4.0 or later on every checkout and in CI. In a version 2 `docs/` register, preview the change with `docbokki init --planning --dry-run`, then run `docbokki init --planning`. This upgrades the register to version 3. [Planning walkthrough](https://github.com/XiaochangJackLiu/docbokki/blob/v0.7.0/README.md#plan-a-release)

## Hand off work

Update every client and CI job to 0.5.0 or later before opting into register v4. Older clients cannot validate that format. In an existing v2 or v3 project, preview with `docbokki init --execution --dry-run` and apply with `docbokki init --execution`. Use `docbokki next --json` to find an open Task whose prerequisites are done. [Walkthrough](https://github.com/XiaochangJackLiu/docbokki/blob/v0.7.0/README.md#hand-off-unfinished-work)

## Trace a Feature and find procedures

In a new project, the example above creates `F-00001`. In that project, link a Design to the Feature and inspect the result. Substitute your own ID in an existing project.

```sh
docbokki new design --feature F-00001 --title "Read the cache" --text "Load the offline package from disk."
docbokki search "offline"
docbokki backlinks F-00001
docbokki context F-00001 --json
```

Search finds matching text. Backlinks show the new Design linking to the Feature. Context brings together a Feature, its sources, their review states and historical evidence. All three work on existing registers. [Feature context walkthrough](https://github.com/XiaochangJackLiu/docbokki/blob/v0.7.0/README.md#trace-a-feature)

Guides bring the total to ten document types. To review a procedure independently, update all clients and CI to 0.7.0 or later and preview the v5 upgrade with `docbokki init --guides --dry-run`. Apply it with `docbokki init --guides` only when the project is ready. [Guide walkthrough](https://github.com/XiaochangJackLiu/docbokki/blob/v0.7.0/README.md#give-a-procedure-its-own-review-history)

## Use the matching Agent Skill

With the CLI on PATH, install the matching skill for Codex from your project root using GitHub CLI.

```sh
gh skill install XiaochangJackLiu/docbokki docbokki@v0.7.0 --allow-hidden-dirs --agent codex
```

Compare the version in `SKILL.md` with `docbokki --version`. The Skill provides instructions and references and delegates record changes to this console command. The release's PyPI provenance identifies the Git revision used to build the CLI.

[Source and installation guide](https://github.com/XiaochangJackLiu/docbokki) · [Issue tracker](https://github.com/XiaochangJackLiu/docbokki/issues)
