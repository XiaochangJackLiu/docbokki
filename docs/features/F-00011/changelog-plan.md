# First-release changelog and installation guide

The [first distribution Feature](F-00011-first-pypi-release.md "F-00011") owns this documentation change. Give readers a versioned changelog and a single default CLI installation command in the repository README and Agent Skill.

## Acceptance

- Describe the user-visible 0.3.3 features in a root changelog and link to it from the README.
- Show the exact PyPI version pin and Python requirement. Explain when the command becomes usable and how to install the matching Skill separately from the reviewed release source. Keep contributor checkout instructions in the development section.
- Check the documentation links, staged register and normal commit hooks. Verify that the package description already covers the index install.
- Build the wheel and source distribution from a clean documentation revision. Compare their filenames, digests and bytes with the files downloaded from TestPyPI. Record both source revisions and the result in the review.
