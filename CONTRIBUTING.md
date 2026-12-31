# Contributing to docbokki

**Draft for maintainer review.** This workflow applies to contributions to docbokki itself. Projects using the CLI or installing the skill choose their own branch, commit and review conventions.

Use the checkout’s CLI for this repository. Run commands below with `uv run --locked`, for example `uv run --locked docbokki check`. Read the [Product roadmap](docs/roadmaps/R-00001-product.md) before choosing work.

## Start a branch before editing

1. Agree on the task, what is in scope and how a reviewer will know it is done. Use `docbokki list` and `docbokki show ID` to find the owning record. Keep one Feature per branch. A Decision or Term can own a documentation-only change.
2. Fetch the upstream repository and branch from its current `main` **before changing any tracked file**, including a formal record. For an existing record, use its full typed ID in the branch name. For new work, first create a temporary local branch, such as `git switch -c draft/cli-layout origin/main` (substitute your upstream remote). Run `docbokki new feature --title … --body-file …` there. Rename the branch with `git branch -m` using the ID printed by the CLI.
3. Make the **first commit documentation only**. Record the task, scope boundaries and observable acceptance criteria. For a new Feature these belong in its body. For a fix to an accepted Feature, leave its approved bytes and evidence intact. Put the new plan in an ordinary note such as `docs/features/<feature-id>/fix-<slug>.md` and link to the formal Feature. An independently reviewable new outcome gets its own Feature.
4. Push the planning commit to the topic branch and **open a Draft PR against main before implementation**. Include the ID, a link to the work record, the planned checks and the scope of review. For an open Feature, attach the PR with `docbokki link ID PR_URL` in a subsequent commit. For closed records, keep the link in the PR or planning note.

### Branch names

Use a short, lowercase, hyphenated slug. The numbers below illustrate the format. Only the registrar allocates an ID.

| Work | Pattern | Example |
| --- | --- | --- |
| New Feature | `feature/<feature-id>-<slug>` | `feature/F-00006-cli-layout` |
| Fix against an existing Feature | `fix/<feature-id>-<slug>` | `fix/F-00006-wheel-install` |
| Documentation for a Feature, Decision or Term | `docs/<record-id>-<slug>` | `docs/T-00001-clarify-definition` |

For small maintenance, use the existing record that actually owns the change. A typo can use a docs branch and a short planning note. A dependency adjustment serving an existing Feature can use its ID. If no record covers an independent maintenance task, register a small Feature with one checkable outcome.

## Commit and review

Use `type(scope): summary`. In this repository the scope is the **full owning record ID**, including its prefix and five digits. Write a short imperative summary. Choose the type for the actual change, for example `docs`, `feat`, `fix`, `refactor`, `test`, `build` or `chore`. [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/)

```text
docs(F-00006): define CLI layout
refactor(F-00006): move package to repository root
test(F-00006): verify installation from the root
```

After opening the Draft PR, commit implementation and verification in reviewable steps. Run the relevant regression tests, the normal commit hooks and `docbokki check`. For CLI changes, exercise the installed command. Record the actual command, result and evidence commit. Mark the PR ready and request review of the changes and the acceptance criteria. When a Feature needs formal acceptance, commit its delivered candidate, have that exact revision reviewed, then use `docbokki state ID accepted --reviewed REV` and commit the receipt. Attribute checks to whoever ran them.

## Merge and ID collisions

The [native CI workflow](.github/workflows/native-ci.yml) checks the proposed merge on Ubuntu, Windows and macOS for every PR targeting `main`, including documentation changes. A maintainer may need to authorize a fork's workflow run. Keep the branch up to date, resolve outstanding conversations and wait for all three checks. If a check is missing, check the workflow triggers and job names before retrying.

The [main branch ruleset](https://github.com/XiaochangJackLiu/docbokki/rules/30053003) requires a PR and a merge commit. It allows solo maintenance with zero required reviewer approvals. It blocks deletion and force pushes. Keep the three required GitHub Actions check names in sync with the native matrix when changing runners.

Fetch the current target and run `docbokki check-merge origin/main` from the clean, committed topic branch before merging. Linked worktrees on one OS share an allocator. Independent clones can issue the same ID even for different records with identical file contents.

If the check reports a collision, stop the merge. On the clean branch that owns the unmerged initial-state draft, run `docbokki renumber-draft ID --against origin/main`. Inspect the changed paths and links, commit the repair, update the branch and PR references to the replacement ID, then rerun both checks. Preserve prior commit history. If a record was approved, a dependent is closed, or a reference is ambiguous, ask the owners to resolve the specific conflict before integration. [Record and collision rules](.agents/skills/docbokki/references/records.md#independent-branches)

Before merging, check whether a version bump on main is still in CI or awaiting publication. Pause other merges until the owner confirms completion or abandonment.

After review and passing checks, merge with a method that preserves the original allocation, evidence and reviewed commits in the ancestry of `main`. A merge commit does this. Verify `docbokki check` against the merged result.

## Releases

Before editing the package version, follow the [version bump checklist](docs/features/F-00013/release-runbook.md#prepare-a-version-bump). Review both READMEs, the changelog and the agent skill together. Include the checks and release notes preview in the PR.

The repository owner personally merges release PRs to authorize automatic release preparation. The [release runbook](docs/features/F-00013/release-runbook.md) covers native CI, the two deployment approvals and fixed-commit recovery.
