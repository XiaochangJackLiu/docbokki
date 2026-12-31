# Release a reviewed version

The [release automation Feature](F-00013-release-automation.md "F-00013") applies to stable releases after 0.3.3.

## Prepare a version bump

Start a [draft release PR](../../../CONTRIBUTING.md#start-a-branch-before-editing) from current main.
Choose an unused, higher stable version. Compare the last published tag with main
and list user-visible changes, compatibility limits and any required migration.
Use the same target throughout the PR. The examples below use `0.5.0`.

### Review the documentation first

| File | What to update and check |
| --- | --- |
| [README.md](../../../README.md) | Update the CLI pin, expected version, skill tag and local wheel filename. Check document counts, defaults, prerequisites and upgrade steps. Run changed examples in order in a disposable Git project. Create every input and ID before using it. |
| [packaging/README.md](../../../packaging/README.md) | Check the short PyPI walkthrough against the same CLI. Pin CLI and skill installs. Point walkthrough links at the new tag and check each heading in the checkout. |
| [CHANGELOG.md](../../../CHANGELOG.md) | Move the changes being shipped from Unreleased into one nonempty English `## X.Y.Z` section. Describe the outcome, how to try it and any migration or opt-in. Keep older entries intact. The publisher turns relative Markdown links into tagged URLs. |
| [Agent skill](../../../.agents/skills/docbokki/SKILL.md) and [record reference](../../../.agents/skills/docbokki/references/records.md) | Update quoted `metadata.version`, compatibility, CLI pin and skill tag. Check supported commands, examples, formats and review rules against the CLI. Preserve historical versions that explain compatibility. |

Before changing `pyproject.toml`, run these commands from the repository root.
Read the rendered release notes and inspect every version reference. A matching
pin alone cannot confirm that a walkthrough works. Use the checkout's CLI for
examples until the new package and tag are public.

```sh
uv run --locked python scripts/check_release_docs.py 0.5.0
git grep -nE '[0-9]+\.[0-9]+\.[0-9]+' -- README.md packaging/README.md .agents/skills/docbokki
```

### Verify the version PR

Resolve documentation issues first. Set `[project].version` in `pyproject.toml`,
run `uv lock` and review `git diff -- uv.lock` for unexpected dependency changes.
Commit the documentation and version updates on the release branch. From the
clean branch, check the exact transition against the current target.

```sh
git fetch origin main
uv lock --check
uv run --locked python scripts/check_release_docs.py 0.5.0 --base origin/main
uv run --locked docbokki --version
uv run --locked docbokki check
uv run --locked docbokki check-merge origin/main
uv run --locked python tests/markdown.py
uv run --locked python tests/version_gate.py -v
uv run --locked python tests/release_flow.py -v
uv run --locked python tests/native_ci.py darwin
```

Use `linux`, `darwin` or `win32` for the host running the last command. It builds
and checks both distributions and exercises isolated installs. Confirm the CLI
prints the target version. Record the reviewed commit, documentation checks,
notes preview and test results in the PR. Fix any mismatch and repeat the
checks on the updated commit. Wait for all three native jobs before merging.

## Version-changing merges

**Pause other merges from the version bump until the public Release is verified.** This is an operating procedure. The workflow can detect a changed main but cannot lock the branch. Finish or explicitly abandon any earlier release first.

The repository owner (`XiaochangJackLiu`) reviews the final diff and personally merges the version PR. That merge authorizes automatic preparation, including tag and draft creation. Both workflows check GitHub's recorded merger on the exact PR. A merge by another account, including a bot, stops before building. The owner can merge their own PR. This check does not establish independent review or protect workflow files from edits by other writers.

Every push to main runs native CI. The [version-change handoff](../F-00014/F-00014-version-bump-cd.md "F-00014") checks the previous and resulting commits recorded by that push, including multi-commit merges. An unchanged package version ends the check. A stable numeric increase with its own changelog section can proceed only for a merged PR on current main whose exact commit passed all three native jobs.

After CI, **Check merged package version** starts **Publish reviewed distributions** once for the eligible commit. The coordinator identifies a previous handoff by the exact native run ID and commit. A skipped handoff for an older push can share the new main commit without blocking its release. The dispatch job has no checkout. It uses the built-in token for an explicit workflow dispatch, which GitHub permits even though ordinary token-generated pushes do not start another run. The publisher independently checks the source, native run and version change before building. Tag or Release events cannot start the publisher. [GitHub workflow trigger rules](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow)

The publisher builds one wheel and one source distribution. Its summary identifies the sealed manifest and immutable artifact. Subsequent jobs download that artifact by ID and verify its source, run and file digests.

| Gate | What the operator reviews | What happens on success |
| --- | --- | --- |
| Tag and draft | The reviewed version bump reached main and its exact commit passed native CI. | Create or verify its annotated tag. Derive the release notes from that version's changelog section and retain the draft's ID. |
| TestPyPI | The owner approves the main-only `testpypi` deployment. | Upload the sealed package pair, verify the index files and provenance, install the exact downloaded wheel and test the CLI with the tagged Skill. Dependencies resolve from PyPI. |
| Production | The owner approves the main-only `pypi` deployment after inspecting the rehearsal and digests. This authorizes both production upload and subsequent GitHub Release publication. | Promote the same bytes. Download and check both production files. Install the exact version by name from production PyPI in an empty tool directory and exercise the CLI and Skill. |
| Public Release | The production install job and both index checks passed. | A separate repository-write job publishes the verified draft with the canonical tag and reads it back. No second release click is required. |

Each run needs its own approvals. Keep the two existing Trusted Publishers bound to `XiaochangJackLiu/docbokki`, workflow filename `publish.yml` and the corresponding environment. Both environments must require the owner and limit deployments to the main branch. The upload jobs also read the run's human approval history. Only those two jobs receive OIDC permission. Only draft preparation and final publication receive repository write permission. All external actions are pinned. [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/) · [GitHub environment protections](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)

## Failures and recovery

### When a new version takes time to appear

After each upload, the installation job checks the version on TestPyPI or PyPI
immediately. If the version endpoint returns HTTP 404, it waits 5, 10, 15, 30
and 60 seconds between checks. The log shows each delay and attempt number.
The sixth miss stops verification after two minutes of waiting plus request time.
These checks never repeat an upload. A partial upload, file download error,
digest mismatch or invalid provenance stops the job immediately.

If the version is still missing, compare the upload log and the live index
with the reviewed manifest before selecting a recovery option below. If the
final job reports a missing approval, check the run's approval history. A
successful installation alone does not authorize publication.

### When main still points to the version bump

1. For a transient native CI failure, use **Re-run failed jobs**. The latest result for each platform must pass within the same run and commit. If the history is incomplete, use **Re-run all jobs**.
2. Check both workflow histories. The coordinator never redispatches on a rerun. The publisher serializes promotions. Compare the approval history, manifest, artifact, draft ID and both indexes before retrying.
3. If the original artifact is available, prefer a failed-job rerun after owner review. To diagnose without publishing, select **Publish reviewed distributions** on main with `operation=preview`, the original stable `version`, full reviewed `source` and matching `native_run` ID.
4. If a fresh build is necessary, the owner can dispatch `operation=recover` with those same inputs. Recovery requires a completed handoff for that native run, even after a failed publisher. An active or successful promotion blocks it. Complete uploads are reused only after checking the exact files and source-bound [index provenance](https://docs.pypi.org/api/integrity/).

### If main moved

Stop and inspect the original run. A later push that leaves the version unchanged cannot start a release. Neither a rerun nor `recover` can promote the old commit after main advances. Never rewind main, move a tag or substitute a newer commit in the original request.

- If production has no files for the interrupted version, preserve any existing draft, tag and TestPyPI files. Record the interruption and prepare a new reviewed PR with a higher, unused stable version and complete release notes.
- If production has any files, first reconcile both indexes, provenance, installation results and the original tag against the sealed manifest. Treat partial or conflicting uploads as a release incident. Leave any draft unpublished until the owner has reviewed the discrepancies and authorized a separate resolution.

A changed CI result, altered tag, edited draft, partial upload, wrong digest, missing provenance or unsuccessful install stops promotion. After an index has accepted any file, preserve what was uploaded for investigation. If production installation fails, the GitHub Release stays in draft. The workflow checks live state before each write. GitHub and the two indexes are independent services, so a successful earlier step remains visible when a later step fails.

### Historical verification

The completed 0.3.3 release retains its historical sources. The checksum-only dispatch syntax verifies the original files and publisher on the selected index without uploading again. A new promotion rejects 0.3.3. Review the [first distribution Feature](../F-00011/F-00011-first-pypi-release.md "F-00011") for the original procedure.

## Local regression

From the repository root, run `uv run --locked python tests/version_gate.py -v` and `uv run --locked python tests/release_flow.py -v` for the offline release scenarios. The fixtures simulate GitHub and the indexes, including conflicting remote state, mismatched files and refused approvals. The repository's POSIX regression suite includes these scenarios.
