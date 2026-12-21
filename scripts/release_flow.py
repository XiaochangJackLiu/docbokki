"""Orchestrate one reviewed release. All writes are confined to explicit release phases."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import tomllib
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

from check_release import check, require
from release_index import INDEXES, REPO, fetch, indexed, verify_install

EXPECTED_JOBS = {"Native / ubuntu-24.04", "Native / windows-2025", "Native / macos-15"}
REVIEWER = "XiaochangJackLiu"
STALE_MAIN = "main moved; stop promotion and follow the moved-main procedure in the release runbook"
BUNDLE = Path("release-bundle")
DIST = BUNDLE / "dist"
MANIFEST = BUNDLE / "manifest.json"


def github(path, data=None, *, method=None, optional=False):
    url = f"https://api.github.com/repos/{REPO}/{path}"
    headers = {"Accept": "application/vnd.github+json", "Authorization": "Bearer " + os.environ["GH_TOKEN"]}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(
        url, data=None if data is None else json.dumps(data).encode(), headers=headers, method=method
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if optional and exc.code == 404:
            return None
        raise


def guard(source):
    require(
        os.environ["GITHUB_REPOSITORY"] == REPO
        and os.environ["GITHUB_REF"] == "refs/heads/main"
        and os.environ["GITHUB_EVENT_NAME"] == "workflow_dispatch",
        "expected dispatch on repository main",
    )
    require(
        re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", source)
        and os.environ["GITHUB_SHA"] == source
        and subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == source,
        "source must match the dispatch and checkout",
    )
    main = github("git/ref/heads/main")["object"]
    require(main["type"] == "commit" and main["sha"] == source, STALE_MAIN)
    run_id = native_ci(source)["id"]
    if os.environ.get("NATIVE_RUN"):
        require(str(run_id) == os.environ["NATIVE_RUN"], "native CI identity changed")
    return run_id


def native_ci(source):
    runs = github(
        "actions/workflows/native-ci.yml/runs?branch=main&event=push&per_page=100&head_sha=" + source
    )
    run = max(runs["workflow_runs"], key=lambda item: item["id"], default=None)
    require(
        run
        and (run["head_sha"], run["event"], run["head_branch"], run["status"], run["conclusion"])
        == (source, "push", "main", "completed", "success"),
        "latest native main CI is not green",
    )
    # Partial reruns only replace the jobs they execute. Never fall back past a newer failure.
    missing = EXPECTED_JOBS.copy()
    for attempt in range(run["run_attempt"], 0, -1):
        page = github(f"actions/runs/{run['id']}/attempts/{attempt}/jobs?per_page=100")
        jobs = page["jobs"]
        names = {j["name"] for j in jobs}
        require(
            0 < page["total_count"] == len(jobs) == len(names) and names <= EXPECTED_JOBS,
            "unexpected or incomplete native job list",
        )
        for job in jobs:
            require(
                (job["run_id"], job["run_attempt"], job["head_sha"], job["status"])
                == (run["id"], attempt, source, "completed"),
                "unexpected native job identity",
            )
            if job["name"] in missing:
                require(job["conclusion"] == "success", "three successful native jobs required")
                missing.remove(job["name"])
        if not missing:
            break
    require(not missing, "three successful native jobs required")
    return run


def protection(index):
    # These are public read APIs. Checking the branch policy must not require an admin credential.
    base = f"https://api.github.com/repos/{REPO}/environments/{index}"
    env = json.loads(fetch(base))
    branches = json.loads(fetch(base + "/deployment-branch-policies"))
    reviewers = [
        r
        for rule in env["protection_rules"]
        if rule["type"] == "required_reviewers"
        for r in rule["reviewers"]
    ]
    require(
        [(r["type"], r["reviewer"].get("login")) for r in reviewers] == [("User", REVIEWER)],
        f"{index} must require the owner as reviewer",
    )
    require(
        env["deployment_branch_policy"] == {"protected_branches": False, "custom_branch_policies": True}
        and branches["total_count"] == 1
        and [(p["type"], p["name"]) for p in branches["branch_policies"]] == [("branch", "main")],
        f"{index} must be restricted to main",
    )
    return env["id"]


def approved(index, run):
    environment = protection(index)
    history = github(f"actions/runs/{run}/approvals")
    reviews = [r for r in history if any(e["id"] == environment for e in r["environments"])]
    require(
        any(r["state"] == "approved" and r["user"]["login"] == REVIEWER for r in reviews)
        and not any(r["state"] == "rejected" for r in reviews),
        f"missing human {index} approval",
    )


def notes(version):
    text = Path("CHANGELOG.md").read_text()
    matches = re.findall(r"^## " + re.escape(version) + r"[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    require(len(matches) == 1 and matches[0].strip(), "expected one nonempty version section in CHANGELOG")
    base = f"https://github.com/{REPO}/blob/v{version}/"
    # Changelog entries use inline Markdown links. Anchor relative links to the tagged source.
    return re.sub(r"(\]\()([^)\s]+)(\))", lambda m: m[1] + urljoin(base, m[2]) + m[3], matches[0].strip())


def filenames(version):
    return [f"docbokki-{version}-py3-none-any.whl", f"docbokki-{version}.tar.gz"]


def versions(version):
    require(
        re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version)
        and (
            tuple(map(int, version.split("."))) > (0, 3, 3)
            or (version == "0.3.3" and os.environ["OPERATION"] == "preview")
        ),
        "expected a stable version after 0.3.3",
    )
    require(
        tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"] == version,
        "project version differs",
    )
    # Parse with the locked development environment in the build job.
    import yaml

    skill = yaml.safe_load(Path(".agents/skills/docbokki/SKILL.md").read_text().split("---\n", 2)[1])
    require(
        skill["name"] == "docbokki" and skill["metadata"]["version"] == version, "Skill version differs"
    )
    for doc in ("README.md", "packaging/README.md", ".agents/skills/docbokki/SKILL.md"):
        require(f"'docbokki=={version}'" in Path(doc).read_text(), f"{doc} install version differs")
    notes(version)


def file_specs(version):
    require(
        sorted(p.name for p in DIST.iterdir()) == sorted(filenames(version)), "unexpected release files"
    )
    require(all(p.is_file() and not p.is_symlink() for p in DIST.iterdir()), "expected regular archives")
    return {
        n: {
            "size": (DIST / n).stat().st_size,
            "sha256": hashlib.sha256((DIST / n).read_bytes()).hexdigest(),
        }
        for n in filenames(version)
    }


def emit(key, value):
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as out:
        print(f"{key}={value}", file=out)


def manifest_digest():
    return hashlib.sha256(MANIFEST.read_bytes()).hexdigest()


def bundle(version, source, run):
    require(
        set(BUNDLE.iterdir()) == {MANIFEST, DIST} and not any(p.is_symlink() for p in BUNDLE.iterdir()),
        "unexpected artifact layout",
    )
    require(manifest_digest() == os.environ["MANIFEST_SHA"], "unreviewed manifest")
    m = json.loads(MANIFEST.read_bytes())
    require(
        (m["version"], m["source"], m["repository"], m["run_id"]) == (version, source, REPO, run)
        and m["files"] == file_specs(version),
        "wrong artifact identity or package bytes",
    )
    return m


def tag_object(version, source):
    tag = "v" + version
    ref = github(f"git/ref/tags/{tag}", optional=True)
    if ref is None:
        return None
    obj = ref["object"]
    require(obj["type"] == "tag", "existing tag is not annotated")
    details = github("git/tags/" + obj["sha"])
    require(
        details["tag"] == tag
        and details["message"].rstrip("\n") == f"Docbokki {version}"
        and (details["object"]["type"], details["object"]["sha"]) == ("commit", source),
        "conflicting annotated tag",
    )
    return obj["sha"]


def releases_for(tag):
    found = []
    page = 1
    while True:
        rows = github(f"releases?per_page=100&page={page}")
        found.extend(r for r in rows if r["tag_name"] == tag)
        if len(rows) < 100:
            break
        page += 1
    require(len(found) <= 1, "conflicting GitHub Releases")
    return found[0] if found else None


def release_fields(version, source):
    return {
        "tag_name": "v" + version,
        "target_commitish": source,
        "name": "Docbokki " + version,
        "body": notes(version),
        "prerelease": False,
    }


def matching_release(release, fields):
    require(
        release and all(release[k] == v for k, v in fields.items()) and not release["assets"],
        "GitHub Release identity, notes or attachments differ",
    )


def prepare_draft(m):
    v, source = m["version"], m["source"]
    fields = release_fields(v, source)
    tag = fields["tag_name"]
    guard(source)
    oid = tag_object(v, source)
    release = releases_for(tag)
    exists = {i: indexed(m, i) for i in INDEXES}
    require(not exists["pypi"] or exists["testpypi"], "production exists without a verified rehearsal")
    if release:
        matching_release(release, fields)
        require(oid and (release["draft"] or all(exists.values())), "inconsistent existing release")
    else:
        require(not any(exists.values()), "indexed files without a matching release")
    if not oid:
        guard(source)
        obj = github(
            "git/tags",
            {
                "tag": tag,
                "message": fields["name"],
                "object": source,
                "type": "commit",
                "tagger": {"name": "docbokki", "email": "docbokki@example.invalid"},
            },
        )
        guard(source)
        github("git/refs", {"ref": "refs/tags/" + tag, "sha": obj["sha"]})
        oid = tag_object(v, source)
        require(oid == obj["sha"], "tag readback differs")
    if not release:
        guard(source)
        release = github("releases", {**fields, "draft": True})
        release = github(f"releases/{release['id']}")
        matching_release(release, fields)
        require(release["draft"], "expected a draft")
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as summary:
        print(
            f"Reviewed source `{source}`, annotated tag object `{oid}`, "
            f"[GitHub Release {release['id']}]({release['html_url']}).",
            file=summary,
        )
    emit("release_id", release["id"])
    emit("tag_oid", oid)


def confirm_tag(m):
    require(tag_object(m["version"], m["source"]) == os.environ["TAG_OID"], "version tag changed")


def finalize(m):
    v, source = m["version"], m["source"]
    guard(source)
    confirm_tag(m)
    approved("pypi", m["run_id"])
    require(all(indexed(m, i) for i in INDEXES), "indexed release missing")
    fields = release_fields(v, source)
    route = "releases/" + str(int(os.environ["RELEASE_ID"]))
    release = github(route)
    matching_release(release, fields)
    if release["draft"]:
        guard(source)
        confirm_tag(m)
        # Supply the canonical tag explicitly; GitHub may otherwise use its temporary draft tag.
        github(route, {"tag_name": fields["tag_name"], "draft": False}, method="PATCH")
    public = github("releases/tags/" + fields["tag_name"])
    matching_release(public, fields)
    require(
        public["id"] == release["id"]
        and not public["draft"]
        and public["published_at"]
        and public["html_url"] == f"https://github.com/{REPO}/releases/tag/v{v}",
        "public readback differs",
    )
    print(public["html_url"])


def select_protocol():
    """Keep historical checksum dispatches read-only after the completed first release."""
    version, source = os.environ["VERSION"], os.environ["SOURCE"]
    operation = os.environ["OPERATION"]
    index = os.environ["LEGACY_INDEX"] or "automatic"
    wheel, sdist = os.environ["WHEEL_SHA"], os.environ["SDIST_SHA"]
    if version or source:
        require(
            version
            and source
            and operation in {"preview", "promote"}
            and index == "automatic"
            and not (wheel or sdist),
            "supply version and source without historical checksum inputs",
        )
        emit("protocol", "release")
        return
    require(operation == "preview" and index in {"automatic", *INDEXES}, "invalid historical dispatch")
    expected = [
        "02555c6cab2c6614092606071be7da7da3c305f6115dcc12552f5e7a1d2fd58d",
        "b1c5e17aa00f1783b221379a38ef572ea990d66813b0ee89108e8b8d3aef7a55",
    ]
    require([wheel, sdist] == expected, "supply a reviewed source and version or the exact 0.3.3 checksums")
    index = "testpypi" if index == "automatic" else index
    original = {
        "testpypi": "27f784009ebac6eed418eb91ae9dba4502dea990fb29821f7aa23c77e86b9ab7",
        "pypi": "302523a75724a26916125d229b89ff13e002f2557876e660961e818ecec144db",
    }
    files = {
        name: {"sha256": digest, "size": size}
        for name, digest, size in zip(filenames("0.3.3"), expected, (29210, 24698), strict=True)
    }
    require(
        indexed({"version": "0.3.3", "source": original[index], "files": files}, index),
        "historical 0.3.3 upload missing; manual investigation required",
    )
    print(f"Verified the original 0.3.3 publication on {index}.")
    emit("protocol", "historical")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "phase", choices=["select", "preflight", "seal", "draft", "upload-check", "install", "finalize"]
    )
    p.add_argument("index", nargs="?", choices=INDEXES)
    args = p.parse_args()
    if args.phase == "select":
        select_protocol()
        return
    v, source, run = os.environ["VERSION"], os.environ["SOURCE"], os.environ["GITHUB_RUN_ID"]
    require(
        args.phase in {"preflight", "seal"} or os.environ.get("OPERATION") == "promote",
        "write phases require explicit promotion",
    )
    ci = guard(source)
    if args.phase == "preflight":
        require(
            os.environ["OPERATION"] == "preview" or os.environ["GITHUB_RUN_ATTEMPT"] == "1",
            "refusing to rebuild a promotion on rerun; reuse the original artifact or review a new dispatch",
        )
        require(not BUNDLE.exists() and not BUNDLE.is_symlink(), "release build directory already exists")
        versions(v)
        for i in INDEXES:
            protection(i)
        return
    if args.phase == "seal":
        versions(v)
        check(DIST, (None, None), False)
        m = {
            "repository": REPO,
            "version": v,
            "source": source,
            "run_id": run,
            "ci_run_id": ci,
            "files": file_specs(v),
        }
        MANIFEST.write_text(json.dumps(m, sort_keys=True, indent=2) + "\n")
        emit("manifest_sha", manifest_digest())
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as summary:
            if os.environ["OPERATION"] == "promote":
                print("**Pause merges to main until publication and verification finish.**", file=summary)
            print("### Reviewed release manifest\n```json\n" + MANIFEST.read_text() + "```", file=summary)
        return
    m = bundle(v, source, run)
    require(m["ci_run_id"] == ci, "native CI run changed since build")
    if args.phase == "draft":
        for i in INDEXES:
            protection(i)
        prepare_draft(m)
    elif args.phase == "finalize":
        finalize(m)
    else:
        require(args.index in INDEXES, "index required")
        confirm_tag(m)
        if args.phase == "install":
            verify_install(m, args.index)
            with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as summary:
                print(
                    f"Verified both **{args.index}** files and installed CLI and Skill for "
                    f"`{v}` from reviewed source `{source}`. Manifest SHA-256: `{manifest_digest()}`.",
                    file=summary,
                )
                if args.index == "testpypi":
                    print(
                        "Approving the production deployment authorizes upload and automatic publication "
                        "of the draft after the production install check passes.",
                        file=summary,
                    )
            if args.index == "testpypi":
                protection("pypi")
        else:
            approved(args.index, run)
            if args.index == "pypi":
                require(indexed(m, "testpypi"), "missing verified TestPyPI version")
            exists = indexed(m, args.index)
            guard(source)
            confirm_tag(m)
            emit("upload", "false" if exists else "true")


if __name__ == "__main__":
    main()
