# Release a reviewed version

The [release automation Feature](F-00013-release-automation.md "F-00013") applies to stable releases after 0.3.3. Prepare the package version, lockfile, Skill version, installation examples and an English `## <version>` section in the root changelog in a reviewed PR.

## Version-changing merges

Every push to main runs native CI. The [version-change handoff](../F-00014/F-00014-version-bump-cd.md "F-00014") checks the previous and resulting commits recorded by that push, including multi-commit merges. An unchanged package version ends the check. A stable numeric increase with its own changelog section can proceed only for a merged PR on current main whose exact commit passed all three native jobs.

After CI, **Check merged package version** starts **Publish reviewed distributions** once for the eligible commit. The write job has no checkout. It uses the built-in token for an explicit workflow dispatch, which GitHub permits even though ordinary token-generated pushes do not start another run. The publisher independently checks the source, native run and version change before building. Tag or Release events cannot start the publisher. [GitHub workflow trigger rules](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow)

The publisher builds one wheel and one source distribution. Its summary identifies the sealed manifest and immutable artifact. Subsequent jobs download that artifact by ID and verify its source, run and file digests.

| Gate | What the operator reviews | What happens on success |
| --- | --- | --- |
| Tag and draft | The reviewed version bump reached main and its exact commit passed native CI. | Create or verify its annotated tag. Derive the release notes from that version's changelog section and retain the draft's ID. |
| TestPyPI | The owner approves the main-only `testpypi` deployment. | Upload the sealed package pair, verify the index files and provenance, install the exact downloaded wheel and test the CLI with the tagged Skill. Dependencies resolve from PyPI. |
| Production | The owner approves the main-only `pypi` deployment after inspecting the rehearsal and digests. This authorizes both production upload and subsequent GitHub Release publication. | Promote the same bytes. Download and check both production files. Install the exact version by name from production PyPI in an empty tool directory and exercise the CLI and Skill. |
| Public Release | The production install job and both index checks passed. | A separate repository-write job publishes the verified draft with the canonical tag and reads it back. No second release click is required. |

Each run needs its own approvals. Keep the two existing Trusted Publishers bound to `XiaochangJackLiu/docbokki`, workflow filename `publish.yml` and the corresponding environment. Both environments must require the owner and limit deployments to the main branch. The upload jobs also read the run's human approval history. Only those two jobs receive OIDC permission. Only draft preparation and final publication receive repository write permission. All external actions are pinned. [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/) · [GitHub environment protections](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)

## Failures and recovery

The repository-wide concurrency group serializes promotions. Check the existing run before dispatching again. Use the approval history, manifest, draft ID, immutable artifact and both indexes to determine which mutations completed. With the original artifact still available, a failed-job rerun can reconcile state after the owner authorizes recovery. If the handoff outcome is uncertain, inspect both workflow histories before taking action. A coordinator rerun never automatically dispatches again. If a fresh build is necessary after interruption, select **Publish reviewed distributions** on main with `operation=recover`, the original stable `version`, full reviewed `source` and matching `native_run` ID. Recovery rechecks the original push boundary, live main and prior attempts. An active or successful promotion blocks it. Use `operation=preview` with the same fixed coordinates for read-only diagnostics. Matching complete uploads are skipped only after reading back the exact files and their index-hosted, source-bound publishing provenance. [PyPI integrity API](https://docs.pypi.org/api/integrity/)

A moved main, changed CI result, altered tag, edited draft, partial upload, wrong digest, missing provenance or unsuccessful install stops promotion. After an index has accepted any file, preserve what was uploaded for investigation. If production installation fails, the GitHub Release stays in draft. The workflow checks live state before each write. GitHub and the two indexes are independent services, so a successful earlier step remains visible when a later step fails.

The completed 0.3.3 release retains its historical sources. The checksum-only dispatch syntax verifies the original files and publisher on the selected index without uploading again. A new promotion rejects 0.3.3. Review the [first distribution Feature](../F-00011/F-00011-first-pypi-release.md "F-00011") for the original procedure.

## Local regression

From the repository root, run `uv run --locked python tests/version_gate.py -v` and `uv run --locked python tests/release_flow.py -v` for the offline release scenarios. The fixtures simulate GitHub and the indexes, including conflicting remote state, mismatched files and refused approvals. The repository's POSIX regression suite includes these scenarios.
