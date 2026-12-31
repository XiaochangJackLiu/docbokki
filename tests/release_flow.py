"""Offline release scenarios. No GitHub, index or OIDC writes occur in this suite."""

import base64
import importlib
import json
import os
import sys
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import call, patch
from urllib.error import HTTPError

import yaml

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "scripts"))
flow = importlib.import_module("release_flow")
index = importlib.import_module("release_index")
docs = importlib.import_module("check_release_docs")


class ReleaseDocsTest(unittest.TestCase):
    def test_review_before_bumping_package(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(temp))
        Path("pyproject.toml").write_text('[project]\nversion = "1.2.2"\n')
        Path("CHANGELOG.md").write_text("## 1.2.3\n\nTry the [guide](README.md).\n")
        skill = Path(".agents/skills/docbokki/SKILL.md")
        package = Path("packaging/README.md")
        readme = Path("README.md")
        install = "uv tool install 'docbokki==1.2.3'\ngh skill install owner/repo docbokki@v1.2.3\n"
        tag = f"https://github.com/{flow.REPO}/blob/v1.2.3/"
        for path in (skill, package, readme):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(install)
        skill.write_text('---\nmetadata:\n  version: "1.2.3"\n---\n' + install)
        package.write_text(install + f"[Guide]({tag}README.md)")
        self.assertEqual(docs.review("1.2.3"), f"Try the [guide]({tag}README.md).")
        for path, old, new in (
            (readme, install, install + "docbokki==1.2.2"),
            (package, "docbokki@v1.2.3", ""),
            (package, "/blob/v1.2.3/", "/blob/v1.2.2/"),
            (package, install, install + f"[Latest]({tag.replace('v1.2.3', 'main')}README.md)\n"),
            (skill, '"1.2.3"', '"1.2.2"'),
            (skill, "docbokki@v1.2.3", "docbokki@v1.2.2"),
            (Path("CHANGELOG.md"), "## 1.2.3", "## Unreleased"),
        ):
            with self.subTest(path=path, old=old):
                original = path.read_text()
                path.write_text(original.replace(old, new))
                with self.assertRaises(ValueError):
                    docs.review("1.2.3")
                path.write_text(original)


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(temp))
        self.source = "a" * 64
        self.version = "1.2.3"
        self.run = "17"
        self.tag = "v1.2.3"
        self.tag_source = self.source
        self.oid = "b" * 64
        self.ref = None
        self.release = None
        self.calls = []
        self.live = self.source
        self.jobs = [
            dict(
                name=job,
                conclusion="success",
                status="completed",
                run_id=21,
                run_attempt=1,
                head_sha=self.source,
            )
            for job in flow.EXPECTED_JOBS
        ]
        self.files_on_index = {name: {} for name in index.INDEXES}
        self.reviews = []
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "SOURCE": self.source,
                    "VERSION": self.version,
                    "GITHUB_SHA": self.source,
                    "GITHUB_RUN_ID": self.run,
                    "GITHUB_REF": "refs/heads/main",
                    "GITHUB_EVENT_NAME": "workflow_dispatch",
                    "GITHUB_REPOSITORY": flow.REPO,
                    "GITHUB_OUTPUT": str(Path("outputs").resolve()),
                    "GITHUB_STEP_SUMMARY": str(Path("summary").resolve()),
                    "OPERATION": "promote",
                },
            )
        )
        self.enterContext(patch.object(flow, "github", side_effect=self.github))
        self.enterContext(patch.object(flow.subprocess, "check_output", return_value=self.source))
        self.enterContext(patch.object(flow, "fetch", side_effect=self.protections))
        self.enterContext(patch.object(index, "fetch", side_effect=self.public_files))
        self.origin = self.enterContext(patch.object(index, "check_origin"))
        self.install = self.enterContext(patch.object(flow, "verify_install", side_effect=self.installed))
        # Fixture data substitutes for the real archives in the protocol simulation.
        flow.DIST.mkdir(parents=True)
        for name in flow.filenames(self.version):
            (flow.DIST / name).write_bytes(("fixture:" + name).encode())
        self.m = {
            "version": self.version,
            "repository": flow.REPO,
            "source": self.source,
            "run_id": self.run,
            "ci_run_id": 21,
            "files": flow.file_specs(self.version),
        }
        flow.MANIFEST.write_text(json.dumps(self.m))
        os.environ["MANIFEST_SHA"] = flow.manifest_digest()
        Path("CHANGELOG.md").write_text(
            "# Changelog\n\n## 1.2.3\n\nTry the [guide](README.md).\n\n## 1.2.2\n\nEarlier."
        )
        self.policy = {"protected_branches": False, "custom_branch_policies": True}
        self.reviewers = [{"type": "User", "reviewer": {"login": flow.REVIEWER}}]
        self.branches = [{"type": "branch", "name": "main"}]

    def protections(self, url):
        name = url.split("/environments/")[1].split("/")[0]
        identity = 1 if name == "testpypi" else 2
        if url.endswith("/deployment-branch-policies"):
            return json.dumps(
                {"total_count": len(self.branches), "branch_policies": self.branches}
            ).encode()
        return json.dumps(
            {
                "id": identity,
                "deployment_branch_policy": self.policy,
                "protection_rules": [{"type": "required_reviewers", "reviewers": self.reviewers}],
            }
        ).encode()

    def public_files(self, url, **kwargs):
        name = "testpypi" if "test" in url.split("/")[2] else "pypi"
        host, files_host = index.INDEXES[name]
        files = self.files_on_index[name]
        if "/integrity/" in url:
            return b"{}"
        if url.startswith("https://" + files_host + "/"):
            return files[url.rsplit("/", 1)[1]]
        self.assertEqual(url, f"https://{host}/pypi/docbokki/{self.version}/json")
        if not files:
            return None
        return json.dumps(
            {
                "info": {"name": "docbokki", "version": self.version, "yanked": False},
                "urls": [
                    {
                        "filename": n,
                        "url": f"https://{files_host}/{n}",
                        "digests": {"sha256": digest["sha256"]},
                        "yanked": False,
                    }
                    for n, digest in self.m["files"].items()
                    if n in files
                ],
            }
        ).encode()

    def github(self, path, data=None, **kwargs):
        if data is not None:
            self.calls.append(path)
        if path == "git/ref/heads/main":
            return {"object": {"type": "commit", "sha": self.live}}
        if path.startswith("actions/workflows/native-ci.yml/runs?"):
            return {
                "workflow_runs": [
                    {
                        "id": 21,
                        "run_attempt": 1,
                        "head_sha": self.source,
                        "event": "push",
                        "head_branch": "main",
                        "status": "completed",
                        "conclusion": "success",
                    }
                ]
            }
        if path.startswith("actions/runs/21/attempts/1/jobs?"):
            return {"total_count": len(self.jobs), "jobs": self.jobs}
        if path == f"actions/runs/{self.run}/approvals":
            return self.reviews
        if path.startswith("git/ref/tags/"):
            return self.ref
        if path.startswith("git/tags/"):
            return {
                "tag": self.tag,
                "message": "Docbokki " + self.version,
                "object": {"type": "commit", "sha": self.tag_source},
            }
        if path.startswith("releases?"):
            return [self.release] if self.release else []
        if path == "git/tags":
            self.assertEqual(data["object"], self.source)
            return {"sha": self.oid}
        if path == "git/refs":
            self.assertIsNone(self.ref)
            self.ref = {"object": {"type": "tag", "sha": data["sha"]}}
            return self.ref
        if path == "releases":
            self.assertIsNone(self.release)
            self.release = {
                **data,
                "id": 42,
                "assets": [],
                "published_at": None,
                "html_url": f"https://github.com/{flow.REPO}/releases/tag/{self.tag}",
            }
            return self.release
        if path in {"releases/42", "releases/tags/" + self.tag}:
            if data is not None:
                self.assertEqual(kwargs["method"], "PATCH")
                self.assertEqual(data, {"tag_name": self.tag, "draft": False})
                self.release.update(data, published_at="2026-12-08T00:00:00Z")
            return self.release
        self.fail("unexpected request " + path)

    def phase(self, *args):
        with patch.object(sys, "argv", ["release_flow", *args]):
            flow.main()

    def installed(self, m, index_name):
        self.assertTrue(flow.indexed(m, index_name))

    def draft(self):
        self.phase("draft")
        os.environ.update(TAG_OID=self.oid, RELEASE_ID="42")

    def approve(self, index_name):
        self.reviews.append(
            {
                "state": "approved",
                "user": {"login": flow.REVIEWER},
                "environments": [{"id": 1 if index_name == "testpypi" else 2}],
            }
        )

    def publish_index(self, index_name):
        self.approve(index_name)
        self.phase("upload-check", index_name)
        self.assertTrue(Path("outputs").read_text().endswith("upload=true\n"))
        self.files_on_index[index_name] = {p.name: p.read_bytes() for p in flow.DIST.iterdir()}
        self.phase("install", index_name)

    def test_complete_and_idempotent(self):
        self.draft()
        for name in index.INDEXES:
            self.publish_index(name)
        self.phase("finalize")
        writes = list(self.calls)
        self.assertEqual(writes, ["git/tags", "git/refs", "releases", "releases/42"])
        self.assertFalse(self.release["draft"])
        self.assertIn("blob/v1.2.3/README.md", self.release["body"])
        self.assertNotIn("Earlier", self.release["body"])
        self.draft()
        for name in index.INDEXES:
            self.phase("upload-check", name)
            self.assertTrue(Path("outputs").read_text().endswith("upload=false\n"))
        self.phase("finalize")
        self.assertEqual(self.calls, writes)

    def test_stale_source_or_missing_native_job(self):
        self.live = "f" * 64
        with self.assertRaisesRegex(ValueError, "main moved"):
            self.draft()
        self.live = self.source
        self.jobs[0]["conclusion"] = "skipped"
        with self.assertRaisesRegex(ValueError, "three successful"):
            self.draft()
        self.assertFalse(self.calls)

    def test_weakened_protections(self):
        self.branches.append({"type": "tag", "name": "*"})
        with self.assertRaisesRegex(ValueError, "restricted to main"):
            self.draft()
        self.branches.pop()
        self.reviewers.clear()
        with self.assertRaisesRegex(ValueError, "owner as reviewer"):
            self.draft()
        self.assertFalse(self.calls)

    def test_partial_or_conflicting_index(self):
        def reject_immediately(error):
            with patch.object(index.time, "sleep") as sleep:
                with self.assertRaisesRegex(ValueError, error):
                    self.draft()
                with self.assertRaisesRegex(ValueError, error):
                    index.verify_install(self.m, "testpypi")
                sleep.assert_not_called()

        wheel, sdist = flow.filenames(self.version)
        files = self.files_on_index["testpypi"]
        files[wheel] = (flow.DIST / wheel).read_bytes()
        reject_immediately("partial")
        files[sdist] = b"wrong"
        reject_immediately("downloaded file differs")
        files[sdist] = (flow.DIST / sdist).read_bytes()
        self.origin.side_effect = ValueError("wrong Trusted Publisher")
        reject_immediately("wrong Trusted Publisher")
        self.assertFalse(self.calls)

    def test_post_upload_waits_only_until_visible(self):
        files = {p.name: p.read_bytes() for p in flow.DIST.iterdir()}
        for name in index.INDEXES:
            for missing in (0, 2, 5):
                with self.subTest(index=name, missing=missing), tempfile.TemporaryDirectory() as tmp:
                    self.files_on_index[name] = files if not missing else {}
                    waits = []

                    def advance(seconds):
                        waits.append(seconds)
                        if len(waits) == missing:
                            self.files_on_index[name] = files

                    with patch.object(index.time, "sleep", side_effect=advance):
                        index.wait_for_index(self.m, name, Path(tmp))
                    self.assertEqual(waits, [5, 10, 15, 30, 60][:missing])
                    self.assertEqual({p.name: p.read_bytes() for p in Path(tmp).iterdir()}, files)
        self.assertFalse(self.calls)

    def test_missing_version_stops_before_install(self):
        with patch.object(index.time, "sleep") as sleep, patch.object(index.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, r"1\.2\.3 still missing on pypi after 6 attempts"):
                index.verify_install(self.m, "pypi")
            self.assertEqual(sleep.call_args_list, [call(s) for s in (5, 10, 15, 30, 60)])
            self.assertEqual(index.fetch.call_count, 6)
            run.assert_not_called()

    def test_missing_file_is_not_a_missing_version(self):
        self.files_on_index["pypi"] = {p.name: p.read_bytes() for p in flow.DIST.iterdir()}

        def fail_download(url, **kwargs):
            if url.startswith("https://files.pythonhosted.org/"):
                raise HTTPError(url, 404, "missing", {}, None)
            return self.public_files(url, **kwargs)

        index.fetch.side_effect = fail_download
        with patch.object(index.time, "sleep") as sleep:
            with self.assertRaises(HTTPError):
                index.verify_install(self.m, "pypi")
            sleep.assert_not_called()

    def test_upload_decisions_do_not_wait_for_missing_versions(self):
        with patch.object(index.time, "sleep") as sleep:
            self.draft()
            self.approve("testpypi")
            self.phase("upload-check", "testpypi")
            self.assertTrue(Path("outputs").read_text().endswith("upload=true\n"))
            sleep.assert_not_called()

    def test_conflicting_tag_or_draft(self):
        self.ref = {"object": {"type": "commit", "sha": self.source}}
        with self.assertRaisesRegex(ValueError, "not annotated"):
            self.draft()
        self.ref = None
        self.draft()
        self.release["body"] = "operator edit"
        with self.assertRaisesRegex(ValueError, "notes"):
            self.draft()
        self.assertEqual(len(self.calls), 3)

    def test_missing_artifact_and_changed_manifest(self):
        flow.MANIFEST.write_text("{}")
        with self.assertRaisesRegex(ValueError, "unreviewed manifest"):
            self.draft()
        flow.MANIFEST.write_text(json.dumps(self.m))
        next(flow.DIST.iterdir()).unlink()
        with self.assertRaisesRegex(ValueError, "unexpected release files"):
            self.draft()
        self.assertFalse(self.calls)

    def test_approval_scope_and_stale_source_after_wait(self):
        self.draft()
        self.publish_index("testpypi")
        with self.assertRaisesRegex(ValueError, "human pypi approval"):
            self.phase("upload-check", "pypi")
        self.approve("pypi")
        self.live = "f" * 64
        with self.assertRaisesRegex(ValueError, "main moved"):
            self.phase("upload-check", "pypi")
        self.assertTrue(self.release["draft"])

    def test_conflicting_annotated_target(self):
        self.ref = {"object": {"type": "tag", "sha": self.oid}}
        self.tag_source = "9" * 64
        with self.assertRaisesRegex(ValueError, "conflicting annotated tag"):
            self.draft()
        self.assertFalse(self.calls)

    def test_changed_package_same_name(self):
        wheel, _ = flow.filenames(self.version)
        path = flow.DIST / wheel
        path.write_bytes(b"!" * path.stat().st_size)
        with self.assertRaisesRegex(ValueError, "wrong artifact identity or package bytes"):
            self.draft()
        self.assertFalse(self.calls)

    def test_explicit_denial(self):
        self.draft()
        self.approve("testpypi")
        self.reviews[0]["state"] = "rejected"
        with self.assertRaisesRegex(ValueError, "human testpypi approval"):
            self.phase("upload-check", "testpypi")
        self.assertTrue(self.release["draft"])

    def test_rerun_cannot_rebuild_promoted_artifact(self):
        os.environ["GITHUB_RUN_ATTEMPT"] = "2"
        with self.assertRaisesRegex(ValueError, "refusing to rebuild"):
            self.phase("preflight")
        self.assertFalse(self.calls)

    def test_historical_and_new_inputs_cannot_mix(self):
        os.environ.update(LEGACY_INDEX="pypi", WHEEL_SHA="x", SDIST_SHA="y")
        with self.assertRaisesRegex(ValueError, "historical checksum inputs"):
            self.phase("select")
        os.environ.update(VERSION="", SOURCE="", OPERATION="promote")
        with self.assertRaisesRegex(ValueError, "invalid historical dispatch"):
            self.phase("select")
        self.assertFalse(self.calls)

    def test_preview_has_no_write_phase(self):
        os.environ["OPERATION"] = "preview"
        for phase in ("draft", "upload-check", "finalize"):
            with self.assertRaisesRegex(ValueError, "explicit promotion"):
                self.phase(phase)
        self.assertFalse(self.calls)

    def test_wrong_source_and_index_proof(self):
        name = flow.filenames(self.version)[0]
        digest = self.m["files"][name]["sha256"]
        subject = {
            "subject": [{"name": name, "digest": {"sha256": digest}}],
            "predicateType": "https://docs.pypi.org/attestations/publish/v1",
        }
        cert = {
            "envelope": {"statement": base64.b64encode(json.dumps(subject).encode()).decode()},
            "verification_material": {"certificate": "YQ=="},
        }
        proof = {
            "version": 1,
            "attestation_bundles": [
                {
                    "publisher": {
                        "kind": "GitHub",
                        "workflow": "publish.yml",
                        "environment": "testpypi",
                        "repository": flow.REPO,
                    },
                    "attestations": [cert],
                }
            ],
        }
        # Exercise the actual verifier outside the network mock.
        with patch.object(index.subprocess, "check_output", return_value=b"unrelated certificate"):
            with self.assertRaisesRegex(ValueError, "wrong workflow or source"):
                ORIGINAL_CHECK(proof, "testpypi", name, digest, self.source)
            with self.assertRaisesRegex(ValueError, "wrong Trusted Publisher"):
                ORIGINAL_CHECK(proof, "pypi", name, digest, self.source)

    def test_install_failure_blocks_final_job(self):
        self.draft()
        self.publish_index("testpypi")
        self.install.side_effect = ValueError("install failed")
        with self.assertRaisesRegex(ValueError, "install failed"):
            self.publish_index("pypi")
        self.assertTrue(self.release["draft"])
        self.assertEqual(len(self.calls), 3)
        workflow = yaml.load(
            (PROJECT / ".github/workflows/publish.yml").read_text(), Loader=yaml.BaseLoader
        )
        jobs = workflow["jobs"]
        self.assertEqual(set(workflow["on"]), {"workflow_dispatch"})
        self.assertFalse("if" in jobs["publish-release"])
        self.assertIn("verify-production", jobs["publish-release"]["needs"])
        self.assertNotIn("environment", jobs["publish-release"])
        self.assertEqual(jobs["production"]["environment"], "pypi")
        self.assertEqual(jobs["test-upload"]["environment"], "testpypi")
        self.assertIn("verify-test", jobs["production"]["needs"])
        self.assertEqual(
            {j for j, v in jobs.items() if v["permissions"].get("id-token") == "write"},
            {"test-upload", "production"},
        )
        self.assertEqual(
            {j for j, v in jobs.items() if v["permissions"].get("contents") == "write"},
            {"draft", "publish-release"},
        )


ORIGINAL_CHECK = index.check_origin
if __name__ == "__main__":
    unittest.main()
