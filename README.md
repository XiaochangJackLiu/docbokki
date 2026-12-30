<p align="center">
  <img src="assets/brand/docbokki-icon.png" width="200" alt="A bowl of tteokbokki with three documents marked accepted, pending and LGTM">
</p>

<h1 align="center">docbokki</h1>

<p align="center">Keep project documentation in Git, linked to the code it describes.</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> ·
  <a href="docs/roadmaps/R-00001-product.md">Product roadmap</a> ·
  <a href="docs/index.md">Example index</a> ·
  <a href=".agents/skills/docbokki/references/records.md">Record guide</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

## Five document types in 0.3.3

Docbokki is a CLI and an optional agent skill. Each document is a Markdown file with a stable ID, so you can link related records and review them in a pull request.

| Type | Question it answers | Example from a CSV export |
| --- | --- | --- |
| Architecture (`A`) | How do the parts of the system fit together? | The reporting service reads data and sends it to an export worker. |
| Feature (`F`) | What should users be able to do? | Download a report as a CSV file with column headings. |
| Design (`DS`) | How will we implement a feature? | Write one row at a time to limit memory use. |
| Decision (`D`) | Why did we choose this approach? | We chose CSV over XLSX because the importer only accepts plain text. |
| Term (`T`) | What does a word mean in this project? | A “report row” represents one order that matches the active filters. |

The development CLI supports seven types. It adds [Roadmaps](#try-roadmaps-in-a-development-checkout) to order outcomes and [Milestones](#track-a-milestone) to track which Features still need acceptance.

## Quickstart

Try it by documenting a CSV export feature and linking it to a design. Start at the root of **your own Git repository** with full history. You’ll need [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/).

<a name="install-the-cli"></a>

### 1. Install the CLI

```sh
uv tool install --python 3.13 'docbokki==0.3.3'
docbokki --version
```

Expect `docbokki 0.3.3`. The CLI requires CPython 3.13.5 or later in the 3.13 series. If your shell can’t find `docbokki`, run `uv tool update-shell` and open a new terminal.

### 2. Install the agent skill (optional)

Skip to [step 3](#3-initialize-your-project) if you only use the CLI. To give a coding agent the same workflow, use [GitHub CLI](https://cli.github.com/manual/gh_skill_install) from your project root.

```sh
gh skill install XiaochangJackLiu/docbokki --allow-hidden-dirs
```

Select **docbokki**, choose your agent, then choose **Project**. Use Space to toggle a selection and Enter to confirm. The flag lets GitHub CLI find the skill in [`.agents/skills/docbokki/`](.agents/skills/docbokki/).

<details>
<summary>Install the matching version for Codex without prompts</summary>

```sh
gh skill install XiaochangJackLiu/docbokki docbokki@v0.3.3 --allow-hidden-dirs --agent codex
```

Check that the version in `.agents/skills/docbokki/SKILL.md` matches `docbokki --version` and that the agent can run `docbokki`.

</details>

### 3. Initialize your project

```sh
docbokki init --dry-run
docbokki init
```

The first command previews the files. The second creates them.

```text
docs/
├── docbokki.toml    # Project configuration
├── index.md         # Links to your records
└── .gitattributes   # Git line-ending rules
```

Review and commit these files before adding your first feature.

### 4. Create a feature

```sh
docbokki new feature --title "Export reports as CSV" --text "Include column headings."
```

The command prints the feature ID. A new project starts with `F-00001`. If you get a different ID, use it in the next commands.

### 5. Link a design and check the result

```sh
docbokki new design --feature F-00001 --title "Stream CSV rows" --text "Write one row at a time."
docbokki list
docbokki show F-00001
docbokki check
```

In a new project, the final command prints `OK: 2 records`. Open `docs/index.md` and follow **Export reports as CSV** to **Stream CSV rows**. The design links back to the feature. Review the changes with `git status` and commit the records and updated index together.

**Using an agent?** Try this prompt after creating the records.

> Use the docbokki skill to find the CSV export feature. Follow its design link, explain how it limits memory use, and run the register checks.

## Explore an existing project

| Task | Command |
| --- | --- |
| Browse records by ID, state and title | `docbokki list` |
| Read a record as Markdown | `docbokki show F-00001` |
| Read the same record as JSON | `docbokki show F-00001 --json` |
| Validate the files staged for commit | `docbokki check --staged` |
| See the options for a command | `docbokki new --help` |

### Inspect docbokki’s 0.4 plan

Read the [Product roadmap](docs/roadmaps/R-00001-product.md) for priorities and the [0.4 Milestone](docs/milestones/M-00001-0-4-release-planning.md) for the Features in scope. This repository uses register version 3. Run the checkout’s CLI from the root of a full clone.

```sh
uv run --locked docbokki roadmap
uv run --locked docbokki milestone M-00001
uv run --locked docbokki show F-00016
uv run --locked docbokki check
```

The Milestone lists each Feature and its acceptance state. Use `show F-00016` to trace the Milestone implementation to its tests and approval receipt. For an agent, `uv run --locked docbokki milestone M-00001 --json` includes outstanding Feature IDs and whether the goal is ready for review. Completion requires a separate maintainer decision.

Browse the [document index](docs/index.md) for the [runtime architecture](docs/architecture/A-00002-runtime.md) and [first Feature](docs/features/F-00001/F-00001-self-host-the-docbokki-register.md). The [record guide](.agents/skills/docbokki/references/records.md) covers links, exact revision approval and ID collisions across clones.

<details>
<summary>Existing registers, initialization conflicts and Git history</summary>

- Running `init` again verifies the scaffold. If a file conflicts, inspect the reported paths and any staged changes. Preserve existing attributes by appending the scoped LF rules before retrying.
- Older `records/` registers retain their paths, IDs and approvals. Use `new` directly. If both roots contain register data, resolve the ambiguity first. See the [LF checkout instructions](.agents/skills/docbokki/references/records.md#lf-checkouts-and-existing-registers) before adding a worktree on a system that converts line endings.
- After resolving a merge, use `docbokki list --markdown` to regenerate the index. Review the output, save it at the existing index path, run `docbokki check` and stage the result.
- To inspect evidence, run `git show <commit>:<path>` with the pair from the record. The [relocation notes](https://github.com/XiaochangJackLiu/docbokki/blob/500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150/history/README.md), [evidence manifest](https://github.com/XiaochangJackLiu/docbokki/blob/500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150/history/objects.json) and [pre-move register](https://github.com/XiaochangJackLiu/docbokki/tree/50104c0ff657342d48cbfc836140619ffdd2954b6585c2cbd677b92cc996c581/records) preserve this repository’s earlier history.

</details>

## Develop the CLI

Read [CONTRIBUTING.md](CONTRIBUTING.md) for the branch and review workflow. From the root of a full clone of this repository, use CPython 3.13.18 and the locked dependencies.

```sh
scripts/install-hooks
uv run --locked docbokki check
uv run --locked ruff format --check src scripts tests
uv run --locked ruff check src scripts tests
sh tests/run.sh
uv build
uvx --from ./dist/docbokki-0.3.3-py3-none-any.whl docbokki --version
```

The hooks check staged Python files, whitespace, conflict markers and the staged register. They report errors without editing files. To install your checkout locally, run `uv tool install --python 3.13 .`.

## Try Roadmaps in a development checkout

Roadmaps are available from this branch. The published 0.3.3 CLI cannot validate a planning register. Try the development CLI in a disposable Git repository first. From the root of the docbokki checkout, run the following in a POSIX shell.

```sh
uv sync --locked
export PATH="$PWD/.venv/bin:$PATH"
cd "$(mktemp -d)"
git init
docbokki init
docbokki init --planning --dry-run
docbokki init --planning
docbokki new roadmap --title Product --text "Help teams plan a release."
docbokki roadmap R-00001
```

Open `docs/roadmaps/R-00001-product.md` and add a bullet under **Now**, such as `- Choose the reports to export.` Put lower priorities under **Next** and **Later**, or leave those sections empty. Then commit the draft and read it in full.

```sh
docbokki check
git add docs
git commit -m "Draft the product roadmap"
docbokki show R-00001
```

If you approve the committed text, activate it. The first active plan becomes the primary.

```sh
docbokki state R-00001 active --reviewed HEAD
docbokki roadmap
docbokki roadmap --json
git add docs
docbokki check --staged
git commit -m "Activate the product roadmap"
```

Read the [Roadmap guide](.agents/skills/docbokki/references/records.md#roadmaps-in-the-development-cli) to switch plans or revise priorities. Ordinary `init` keeps the five-type register format.

## Track a Milestone

Continue in the development checkout’s disposable repository. Give the Milestone a goal and link the Features it covers. Substitute the IDs printed by the CLI if yours differ.

```sh
docbokki new feature --title "Export reports" --text "Download a CSV with column headings."
docbokki new feature --title "Save filters" --text "Reuse the same filters on the next export."
docbokki new milestone --title Reporting --text "Export exactly the rows a user selected." --feature F-00001 --feature F-00002
docbokki state M-00001 active
docbokki milestone M-00001
docbokki milestone M-00001 --json
git add docs
docbokki check --staged
git commit -m "Define the reporting milestone"
```

The initial count is **0 of 2 accepted**. The count changes as each Feature passes review. At 2 of 2 the Milestone stays active and becomes **ready for review**. A maintainer checks that the result meets the goal before confirming completion against the reviewed commit.

The [Milestone guide](.agents/skills/docbokki/references/records.md#milestones-in-the-development-cli) shows how to link a Milestone from a Roadmap and confirm completion. Completing a Milestone never publishes a package.

## License

[MIT License](LICENSE) © 2026 Xiaochang Jack Liu
