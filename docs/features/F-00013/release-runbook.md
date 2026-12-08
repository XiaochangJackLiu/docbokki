# Release a reviewed version

The [release automation Feature](F-00013-release-automation.md "F-00013") applies to stable releases after 0.3.3. Prepare the package version, lockfile, Skill version, installation examples and an English `## <version>` section in the root changelog in a reviewed PR. After merge, copy the full main commit ID. Wait for the Ubuntu, Windows and macOS jobs of the native main push workflow to pass.

## Preview and promotion

In GitHub Actions, select **Publish reviewed distributions** on `main`. Supply `version` and `source`. A dispatch defaults to `operation=preview`: it checks current main, CI, version metadata and environment protections, builds both distributions, exercises the installed CLI and reports the manifest. Preview stops before storing a promotion artifact or writing a tag, Release or index file.

When a maintainer authorizes a release, dispatch once with the same inputs and `operation=promote`. The run builds one wheel and one source distribution. Record the artifact ID, artifact digest and manifest from its summary. The subsequent jobs download that artifact by ID and check the manifest digest, source, run and both file digests. Ordinary pushes, tags and releases do not dispatch the publisher.

| Gate | What the operator reviews | What happens on success |
| --- | --- | --- |
| Tag and draft | The maintainer chose the exact green main commit at dispatch. | Create or verify its annotated tag. Derive the release notes from that version's changelog section and retain the draft's ID. |
| TestPyPI | The owner approves the main-only `testpypi` deployment. | Upload the sealed package pair, verify the index files and provenance, install the exact downloaded wheel and test the CLI with the tagged Skill. Dependencies resolve from PyPI. |
| Production | The owner approves the main-only `pypi` deployment after inspecting the rehearsal and digests. This authorizes both production upload and subsequent GitHub Release publication. | Promote the same bytes. Download and check both production files. Install the exact version by name from production PyPI in an empty tool directory and exercise the CLI and Skill. |
| Public Release | The production install job and both index checks passed. | A separate repository-write job publishes the verified draft with the canonical tag and reads it back. No second release click is required. |

Each run needs its own approvals. Keep the two existing Trusted Publishers bound to `XiaochangJackLiu/docbokki`, workflow filename `publish.yml` and the corresponding environment. Both environments must require the owner and limit deployments to the main branch. The upload jobs also read the run's human approval history. Only those two jobs receive OIDC permission. Only draft preparation and final publication receive repository write permission. All external actions are pinned. [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/) · [GitHub environment protections](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)

## Failures and recovery

The repository-wide concurrency group serializes promotions. Check the existing run before dispatching again. Use the approval history, manifest, draft ID, immutable artifact and both indexes to determine which mutations completed. With the original artifact still available, a failed-job rerun can reconcile state after the owner authorizes recovery. If the artifact expired, review a new dispatch. Matching complete uploads are skipped only after reading back the exact files and their index-hosted, source-bound publishing provenance. [PyPI integrity API](https://docs.pypi.org/api/integrity/)

A moved main, changed CI result, altered tag, edited draft, partial upload, wrong digest, missing provenance or unsuccessful install stops promotion. After an index has accepted any file, preserve what was uploaded for investigation. If production installation fails, the GitHub Release stays in draft. The workflow checks live state before each write. GitHub and the two indexes are independent services, so a successful earlier step remains visible when a later step fails.

The completed 0.3.3 release retains its historical sources. The checksum-only dispatch syntax verifies the original files and publisher on the selected index without uploading again. A new promotion rejects 0.3.3. Review the [first distribution Feature](../F-00011/F-00011-first-pypi-release.md "F-00011") for the original procedure.

## Local regression

From the repository root, run `uv run --locked python tests/release_flow.py -v` for the offline release scenarios. The fixtures simulate GitHub and the indexes, including conflicting remote state, mismatched files and refused approvals. The repository's POSIX regression suite includes these scenarios.
