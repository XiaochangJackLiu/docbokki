# Working on docbokki

Use [CONTRIBUTING.md](CONTRIBUTING.md) for the branch, review and release workflow. Start with the [product roadmap](docs/roadmaps/R-00001-product.md) and the owning record. Check the current branch and preserve unrelated changes.

## Before coding

- Run the checkout’s CLI with `uv run --locked docbokki`. The globally installed release may lack commands under development.
- Follow the [repository skill](.agents/skills/docbokki/SKILL.md) for record changes. Let the CLI allocate IDs and regenerate the index. Keep reviewed versions intact.
- Turn each acceptance criterion into a specific check. Identify the failure case and any compatibility or data preservation risk before implementation.

## Before delivery

- Follow the [test requirements](CONTRIBUTING.md#testing-a-delivery). Add focused tests with each behavior change. Reproduce a bug before fixing it and keep the regression test.
- Run `uv run --locked python -m unittest discover -s tests/unit` for fast feedback. Run the applicable integration and installed-package checks too. Report skipped checks and remaining risks.
- At each milestone, compare actual behavior with the approved design and resolve discrepancies. Record the tested commit, path, command and observed result. Rerun affected checks after changes.
- Keep delivery, human acceptance, Milestone completion and publication separate. Only record approval for the revision the maintainer reviewed.
