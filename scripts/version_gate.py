"""Qualify a merged version change and authenticate the handoff to the publisher."""

import argparse
import os
import re
import subprocess
import tomllib

from release_flow import REPO, emit, github, native_ci, notes, require

OID = r"(?:[0-9a-f]{40}|[0-9a-f]{64})"
STABLE = r"(?:0|[1-9][0-9]*)"


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def transition(before, source):
    require(before != source and int(before, 16), "missing push boundary")
    subprocess.run(["git", "merge-base", "--is-ancestor", before, source], check=True)
    versions = [
        tomllib.loads(git("show", rev + ":pyproject.toml"))["project"]["version"]
        for rev in (before, source)
    ]
    require(all(isinstance(v, str) and v for v in versions), "expected a project.version string")
    old, new = versions
    if old == new:
        return None
    require(
        all(re.fullmatch(rf"{STABLE}\.{STABLE}\.{STABLE}", v) for v in versions),
        "expected stable major.minor.patch versions",
    )
    previous, current = (tuple(map(int, v.split("."))) for v in versions)
    require(current > max(previous, (0, 3, 3)), "release version must advance")
    notes(new)
    return new


def eligible(source, native_id):
    require(
        re.fullmatch(OID, source) and re.fullmatch(r"[1-9][0-9]*", native_id), "invalid source or CI ID"
    )
    require(
        os.environ["GITHUB_REPOSITORY"] == REPO
        and os.environ["GITHUB_REF"] == "refs/heads/main"
        and os.environ["GITHUB_SHA"] == source
        and git("rev-parse", "HEAD") == source,
        "expected the exact repository main checkout",
    )
    target = github("git/ref/heads/main")["object"]
    require((target["type"], target["sha"]) == ("commit", source), "main moved")
    run = native_ci(source)
    require(
        str(run["id"]) == native_id
        and run["path"] == ".github/workflows/native-ci.yml"
        and run["repository"]["full_name"] == run["head_repository"]["full_name"] == REPO,
        "unexpected native CI identity",
    )
    boundary = re.fullmatch(rf"CI ({OID})", run["display_title"])
    if not boundary:
        # Old runs and forced/created/deleted refs cannot supply a normal push boundary.
        return None
    version = transition(boundary[1], source)
    if version is not None:
        pulls = github(f"commits/{source}/pulls?per_page=100")
        require(
            any(
                pr["merged_at"]
                and pr["merge_commit_sha"] == source
                and pr["base"]["repo"]["full_name"] == REPO
                and pr["base"]["ref"] == "main"
                for pr in pulls
            ),
            "source is not a merged PR on repository main",
        )
    return version


def workflow_runs(workflow, source, event):
    page = 1
    while True:
        payload = github(
            f"actions/workflows/{workflow}/runs?head_sha={source}&event={event}"
            f"&branch=main&per_page=100&page={page}"
        )
        require(
            payload["total_count"] <= 1000, "workflow history exceeds GitHub query limit; inspect manually"
        )
        yield from payload["workflow_runs"]
        if len(payload["workflow_runs"]) < 100:
            return
        page += 1


def previously_requested(source, version, run_id):
    # A prior trusted coordinator could have posted successfully even if its response was lost.
    if any(
        r["id"] < run_id and re.fullmatch(r"CD via CI [1-9][0-9]*", r["display_title"])
        for r in workflow_runs("version-handoff.yml", source, "workflow_run")
    ):
        return True
    return bool(promotion_attempts(source, version))


def promotion_attempts(source, version):
    return [
        r
        for r in workflow_runs("publish.yml", source, "workflow_dispatch")
        if r["display_title"] in {f"promote docbokki {version}", f"recover docbokki {version}"}
    ]


def verify_recovery(source, version, native_id, current_id):
    attempts = [r for r in promotion_attempts(source, version) if r["id"] != current_id]
    if attempts:
        require(
            all(
                r["status"] == "completed" and r["conclusion"] in {"failure", "cancelled", "timed_out"}
                for r in attempts
            ),
            "a promotion is pending or already succeeded",
        )
    else:
        require(
            any(
                r["display_title"] == f"CD via CI {native_id}" and r["status"] == "completed"
                for r in workflow_runs("version-handoff.yml", source, "workflow_run")
            ),
            "no completed handoff to recover",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["qualify", "receive"])
    phase = parser.parse_args().phase
    expected_event = "workflow_run" if phase == "qualify" else "workflow_dispatch"
    require(os.environ["GITHUB_EVENT_NAME"] == expected_event, "unexpected workflow event")
    source = os.environ["SOURCE"]
    version = eligible(source, os.environ["NATIVE_RUN"])
    if phase == "receive":
        require(version and version == os.environ["VERSION"], "source is not the requested version bump")
        operation = os.environ["REQUESTED_OPERATION"]
        require(
            operation in {"recover", "preview"}
            or (operation == "promote" and os.environ["GITHUB_ACTOR"] == "github-actions[bot]"),
            "manual promotion must use fixed-source recovery",
        )
        if operation == "promote":
            require(
                not any(
                    r["id"] < int(os.environ["GITHUB_RUN_ID"]) for r in promotion_attempts(source, version)
                ),
                "duplicate automatic promotion; inspect the earlier attempt",
            )
        if operation == "recover":
            verify_recovery(source, version, os.environ["NATIVE_RUN"], int(os.environ["GITHUB_RUN_ID"]))
        return
    if not version:
        print("No qualifying version change.")
    elif os.environ["GITHUB_RUN_ATTEMPT"] != "1" or previously_requested(
        source, version, int(os.environ["GITHUB_RUN_ID"])
    ):
        print("An earlier handoff may have started. Inspect the publisher before fixed-source recovery.")
    else:
        emit("version", version)


if __name__ == "__main__":
    main()
