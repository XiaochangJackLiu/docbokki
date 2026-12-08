"""Exercise the version handoff with real Git history and offline Actions API fixtures."""

import importlib
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

flow = importlib.import_module("release_flow")
gate = importlib.import_module("version_gate")


class Handoff(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(chdir(temp.name))
        subprocess.run(["git", "init", "-q", "-b", "main"], check=True)
        self.before = self.commit("0.3.3")
        self.commit("0.3.4", deps="intermediate")
        self.after = self.commit("0.3.4")
        repo = {"full_name": flow.REPO}
        self.ci = dict(
            id=21,
            path=".github/workflows/native-ci.yml",
            event="push",
            head_branch="main",
            head_sha=self.after,
            run_attempt=1,
            status="completed",
            conclusion="success",
            display_title="CI " + self.before,
            repository=repo,
            head_repository=repo,
        )
        self.pull = dict(
            merged_at="2026-12-08", merge_commit_sha=self.after, base=dict(ref="main", repo=repo)
        )
        self.main_sha = self.after
        self.jobs = [dict(name=name, conclusion="success") for name in flow.EXPECTED_JOBS]
        self.old_controllers = []
        self.publishers = []
        self.env = self.enterContext(
            patch.dict(
                os.environ,
                {
                    "GITHUB_EVENT_NAME": "workflow_run",
                    "GITHUB_REPOSITORY": flow.REPO,
                    "GITHUB_REF": "refs/heads/main",
                    "SOURCE": self.after,
                    "GITHUB_SHA": self.after,
                    "NATIVE_RUN": "21",
                    "GITHUB_RUN_ATTEMPT": "1",
                    "GITHUB_RUN_ID": "31",
                    "GITHUB_OUTPUT": "output",
                    "VERSION": "0.3.4",
                    "REQUESTED_OPERATION": "promote",
                    "GITHUB_ACTOR": "github-actions[bot]",
                },
            )
        )
        for module in (gate, flow):
            self.enterContext(patch.object(module, "github", side_effect=self.github))

    def commit(self, version, deps="default", changelog="## 0.3.4\n\nChanged.\n"):
        Path("pyproject.toml").write_text(f'[project]\nversion="{version}"\ndependencies=["{deps}"]\n')
        Path("CHANGELOG.md").write_text(changelog)
        subprocess.run(["git", "add", "."], check=True)
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Docbokki",
                "-c",
                "user.email=docbokki@example.invalid",
                "commit",
                "-qm",
                "fixture",
            ],
            check=True,
        )
        return gate.git("rev-parse", "HEAD")

    def github(self, path):
        if path == "git/ref/heads/main":
            return {"object": {"type": "commit", "sha": self.main_sha}}
        if path.startswith("actions/workflows/native-ci.yml/runs?"):
            return {"workflow_runs": [self.ci]}
        if path == "actions/runs/21/attempts/1/jobs?per_page=100":
            return {"jobs": self.jobs, "total_count": len(self.jobs)}
        if path == f"commits/{self.after}/pulls?per_page=100":
            return [self.pull]
        for name, runs in (("version-handoff", self.old_controllers), ("publish", self.publishers)):
            if path.startswith(f"actions/workflows/{name}.yml/runs?"):
                return {"total_count": len(runs), "workflow_runs": runs}
        self.fail("Unexpected API request: " + path)

    def phase(self, name="qualify"):
        with patch.object(sys, "argv", ["version_gate", name]):
            gate.main()

    def test_multi_commit_merge_uses_push_boundary(self):
        self.phase()
        self.assertEqual(Path("output").read_text(), "version=0.3.4\n")
        self.assertIsNone(gate.transition(gate.git("rev-parse", "HEAD^"), self.after))

    def test_unchanged_and_only_dependencies(self):
        for before in (self.after, self.before):
            old = gate.git("show", before + ":pyproject.toml")
            version = gate.tomllib.loads(old)["project"]["version"]
            tip = self.commit(version, deps="changed", changelog="unrelated docs")
            self.assertIsNone(gate.transition(before, tip))

    def test_numeric_advance_and_invalid_versions(self):
        last = self.commit("0.9.9")
        tip = self.commit("0.10.0", changelog="## 0.10.0\n\nChanged.\n")
        self.assertEqual(gate.transition(last, tip), "0.10.0")
        for v in ("0.9.9", "0.11.0rc1", "00.11.0", "0.3.3"):
            with self.subTest(v=v):
                rev = self.commit(v)
                with self.assertRaises(ValueError):
                    gate.transition(tip, rev)

    def test_changelog_must_have_one_nonempty_exact_entry(self):
        for log in ("## 0.3.40\nwrong", "## 0.3.4\n\n", "## 0.3.4\nfirst\n## 0.3.4\nagain"):
            with self.subTest(log=log):
                rev = self.commit("0.3.4", changelog=log)
                with self.assertRaisesRegex(ValueError, "CHANGELOG"):
                    gate.transition(self.before, rev)

    def test_failed_missing_or_wrong_ci(self):
        self.jobs[0]["conclusion"] = "failure"
        with self.assertRaisesRegex(ValueError, "three successful"):
            self.phase()
        self.jobs.pop(0)
        with self.assertRaisesRegex(ValueError, "three successful"):
            self.phase()
        self.ci["conclusion"] = "cancelled"
        with self.assertRaisesRegex(ValueError, "not green"):
            self.phase()

    def test_untrusted_stale_unmerged_sources(self):
        for key, value in (
            ("path", "other.yml"),
            ("head_repository", {"full_name": "other/repo"}),
            ("head_branch", "topic"),
            ("event", "pull_request"),
            ("head_sha", self.before),
        ):
            with self.subTest(key=key), patch.dict(self.ci, {key: value}), self.assertRaises(ValueError):
                self.phase()
        self.pull["merged_at"] = None
        with self.assertRaisesRegex(ValueError, "merged PR"):
            self.phase()
        self.main_sha = self.before
        with self.assertRaisesRegex(ValueError, "main moved"):
            self.phase()

    def test_prior_runs_or_missing_boundary_never_guess(self):
        for title in ("Native regression (main)", "CI " + "X" * 40):
            self.ci["display_title"] = title
            self.phase()
            self.assertFalse(Path("output").exists())
        self.ci["display_title"] = "CI " + "0" * 40
        with self.assertRaisesRegex(ValueError, "boundary"):
            self.phase()

    def test_rerun_and_ambiguous_dispatch_are_suppressed(self):
        os.environ["GITHUB_RUN_ATTEMPT"] = "2"
        self.phase()
        os.environ["GITHUB_RUN_ATTEMPT"] = "1"
        self.old_controllers.append(dict(id=30, display_title="CD via CI 21"))
        self.phase()
        self.old_controllers.clear()
        self.publishers.append(dict(id=32, display_title="promote docbokki 0.3.4"))
        self.phase()
        self.assertFalse(Path("output").exists())

    def test_duplicate_publisher_does_not_build(self):
        os.environ["GITHUB_EVENT_NAME"] = "workflow_dispatch"
        self.publishers.append(dict(id=29, display_title="promote docbokki 0.3.4"))
        with self.assertRaisesRegex(ValueError, "duplicate automatic promotion"):
            self.phase("receive")

    def test_publisher_revalidates_and_pins_manual_recovery(self):
        os.environ["GITHUB_EVENT_NAME"] = "workflow_dispatch"
        self.phase("receive")
        os.environ["NATIVE_RUN"] = "20"
        with self.assertRaisesRegex(ValueError, "CI identity"):
            self.phase("receive")
        os.environ.update(NATIVE_RUN="21", GITHUB_ACTOR="maintainer")
        with self.assertRaisesRegex(ValueError, "manual promotion"):
            self.phase("receive")
        os.environ["REQUESTED_OPERATION"] = "recover"
        with self.assertRaisesRegex(ValueError, "no completed handoff"):
            self.phase("receive")
        self.old_controllers.append(dict(id=30, display_title="CD via CI 21", status="completed"))
        self.phase("receive")
        prior = dict(id=32, display_title="promote docbokki 0.3.4", status="in_progress", conclusion=None)
        self.publishers.append(prior)
        for state, result in (("in_progress", None), ("completed", "success")):
            prior.update(status=state, conclusion=result)
            with self.assertRaisesRegex(ValueError, "pending or already succeeded"):
                self.phase("receive")
        prior.update(status="completed", conclusion="failure")
        self.phase("receive")
        os.environ["VERSION"] = "0.3.5"
        with self.assertRaisesRegex(ValueError, "requested version"):
            self.phase("receive")

    def test_workflow_privileges_and_trigger(self):
        def read(name):
            return yaml.load((ROOT / ".github/workflows" / name).read_text(), Loader=yaml.BaseLoader)

        ci = read("native-ci.yml")
        controller = read("version-handoff.yml")
        publisher = read("publish.yml")
        self.assertIn("github.event.before", ci["run-name"])
        self.assertEqual(
            controller["on"],
            {"workflow_run": {"workflows": [ci["name"]], "branches": ["main"], "types": ["completed"]}},
        )
        jobs = controller["jobs"]
        self.assertEqual(set(jobs["qualify"]["permissions"].values()), {"read"})
        self.assertEqual(jobs["dispatch"]["permissions"], {"actions": "write", "contents": "read"})
        self.assertFalse(any("uses" in s for s in jobs["dispatch"]["steps"]))
        self.assertEqual(set(publisher["on"]), {"workflow_dispatch"})
        self.assertEqual(publisher["jobs"]["test-upload"]["environment"], "testpypi")
        self.assertEqual(publisher["jobs"]["production"]["environment"], "pypi")


if __name__ == "__main__":
    unittest.main()
