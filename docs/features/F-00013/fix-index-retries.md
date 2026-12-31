# Wait for the uploaded version to appear

During [0.4.0 promotion](https://github.com/XiaochangJackLiu/docbokki/actions/runs/52901804617),
both [TestPyPI](https://github.com/XiaochangJackLiu/docbokki/actions/runs/52901804617/job/163781033841)
and [PyPI](https://github.com/XiaochangJackLiu/docbokki/actions/runs/52901804617/job/163787305357)
returned a missing version immediately after a successful upload. Both installation
checks later passed on rerun.

For [release automation](F-00013-release-automation.md), retry the exact version
lookup during post-upload verification on either index. Check immediately, then
wait 5, 10, 15, 30 and 60 seconds between attempts. Log the wait and stop if the
sixth check still reports an absent version.

Offline tests must cover immediate visibility, delayed visibility, exhaustion and
invalid uploads. Keep partial uploads, wrong bytes and invalid provenance fatal.
Leave upload decisions, approval checks and publication permissions unchanged.
