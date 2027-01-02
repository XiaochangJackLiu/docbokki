# Prepare docbokki 0.7.0

Use the [version handoff](F-00014-version-bump-cd.md) to ship
[discovery and reviewed Guides](../../milestones/M-00005-0-6-discovery.md)
and [Feature context](../../milestones/M-00007-0-7-context.md) together.
The previous public release was 0.5.0. Existing projects can search, follow
backlinks and inspect context without changing their register. Only projects
choosing Guides need to enable v5. New projects still start at v2.

- Review both READMEs, the skill and the rendered changelog before changing the package version.
- Try the examples in a disposable project and verify the cited handoff in a full clone.
- Check the lockfile, release transition, installed wheel and source distribution on the native matrix.

The owner reviews and merges the version PR, then follows the
[release runbook](../F-00013/release-runbook.md) for TestPyPI and PyPI.
Feature acceptance and Milestone completion remain separate decisions.
