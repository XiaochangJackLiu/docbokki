# Prepare docbokki 0.5.0

Use the [version handoff](F-00014-version-bump-cd.md) to ship the
[execution workflow](../../milestones/M-00003-0-5-execution.md).
Keep existing registers readable and require explicit opt-in for Plans and Tasks.
The default register stays at v2. This repository keeps its v3 settings.

- Align the package, lockfile, skill, installation examples and changelog at 0.5.0.
- Verify the version transition, distribution contents, bundled ontology and installed handoff.
- Check register compatibility, release regressions and native CI on Linux, Windows and macOS.

The owner reviews and merges the release PR, then follows the
[release runbook](../F-00013/release-runbook.md) for TestPyPI and PyPI.
Feature acceptance and Milestone completion remain separate decisions.
