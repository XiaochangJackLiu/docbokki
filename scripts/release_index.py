"""Read-only checks for indexed distributions and their installed CLI."""

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

from check_release import require

REPO = "XiaochangJackLiu/docbokki"
INDEXES = {
    "testpypi": ("test.pypi.org", "test-files.pythonhosted.org"),
    "pypi": ("pypi.org", "files.pythonhosted.org"),
}


def fetch(url, *, missing_ok=False):
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            require(urlsplit(response.url).netloc == urlsplit(url).netloc, "unexpected file host")
            return response.read()
    except urllib.error.HTTPError as exc:
        if missing_ok and exc.code == 404:
            return None
        raise


def check_origin(provenance, index, name, digest, source):
    """Check Warehouse's validated publisher, statement and signing identity over HTTPS."""
    bundles = provenance["attestation_bundles"]
    expected = {"kind": "GitHub", "repository": REPO, "workflow": "publish.yml", "environment": index}
    require(provenance["version"] == 1 and len(bundles) == 1, "unexpected provenance bundles")
    require(bundles[0]["publisher"] == expected, "wrong Trusted Publisher")
    for attestation in bundles[0]["attestations"]:
        statement = json.loads(base64.b64decode(attestation["envelope"]["statement"], validate=True))
        if statement["predicateType"] != "https://docs.pypi.org/attestations/publish/v1":
            continue
        require(statement["subject"] == [{"name": name, "digest": {"sha256": digest}}], "wrong subject")
        cert = base64.b64decode(attestation["verification_material"]["certificate"], validate=True)
        description = subprocess.check_output(
            ["openssl", "x509", "-inform", "DER", "-text", "-noout"], input=cert
        ).decode()
        signer = f"URI:https://github.com/{REPO}/.github/workflows/publish.yml@refs/heads/main"
        require(
            signer in description.split()
            and re.search(r"1\.3\.6\.1\.4\.1\.57264\.1\.3:\s+" + re.escape(source) + r"\s", description),
            "wrong workflow or source commit in index provenance",
        )
        return
    raise ValueError("missing PyPI publish attestation")


def indexed(manifest, index, download_to=None):
    """Return False only for an absent version. A partial or mismatched version raises."""
    host, file_host = INDEXES[index]
    version = manifest["version"]
    raw = fetch(f"https://{host}/pypi/docbokki/{version}/json", missing_ok=True)
    if raw is None:
        return False
    release = json.loads(raw)
    info = release["info"]
    require(
        (info["name"], info["version"], info["yanked"]) == ("docbokki", version, False),
        "wrong or yanked index version",
    )
    files = manifest["files"]
    require(sorted(f["filename"] for f in release["urls"]) == sorted(files), "partial or unexpected upload")
    for item in release["urls"]:
        name = item["filename"]
        spec = files[name]
        require(not item["yanked"] and item["digests"]["sha256"] == spec["sha256"], "wrong indexed digest")
        url = urlsplit(item["url"])
        require(url.scheme == "https" and url.netloc == file_host, "unexpected download location")
        data = fetch(item["url"])
        require(
            len(data) == spec["size"] and hashlib.sha256(data).hexdigest() == spec["sha256"],
            "downloaded file differs",
        )
        proof = fetch(f"https://{host}/integrity/docbokki/{version}/{name}/provenance")
        check_origin(json.loads(proof), index, name, spec["sha256"], manifest["source"])
        if download_to is not None:
            (download_to / name).write_bytes(data)
    return True


def wait_for_index(manifest, index, root):
    """Only wait for a missing version after upload. All validation errors propagate."""
    delays = (0, 5, 10, 15, 30, 60)
    version = manifest["version"]
    for attempt, delay in enumerate(delays, start=1):
        if delay:
            print(
                f"docbokki {version} not yet visible on {index}. "
                f"Waiting {delay}s before attempt {attempt}/{len(delays)}.",
                flush=True,
            )
            time.sleep(delay)
        if indexed(manifest, index, root):
            return
    raise ValueError(f"docbokki {version} still missing on {index} after {len(delays)} attempts")


def verify_install(manifest, index):
    version = manifest["version"]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        wait_for_index(manifest, index, root)
        (wheel,) = root.glob("*.whl")
        spec = str(wheel) if index == "testpypi" else f"docbokki=={version}"
        # Fresh state; never combine production and test indexes for dependency resolution.
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in {"PATH", "HOME", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "SSL_CERT_FILE", "LANG"}
        }
        env["HOME"] = str(root / "home")
        Path(env["HOME"]).mkdir()
        env.update(
            UV_NO_CONFIG="true",
            UV_DEFAULT_INDEX="https://pypi.org/simple",
            UV_CACHE_DIR=str(root / "cache"),
            UV_TOOL_DIR=str(root / "tools"),
            UV_TOOL_BIN_DIR=str(root / "bin"),
            UV_NO_BUILD="true",
            UV_SYSTEM_CERTS="true",
        )
        if "UV_PYTHON_INSTALL_DIR" in os.environ:
            env["UV_PYTHON_INSTALL_DIR"] = os.environ["UV_PYTHON_INSTALL_DIR"]
        subprocess.run(["uv", "tool", "install", "--python", "3.13", spec], env=env, cwd=root, check=True)
        python = root / "tools/docbokki/bin/python"
        library = Path(
            subprocess.check_output(
                [python, "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"], text=True, env=env
            ).strip()
        )
        with zipfile.ZipFile(wheel) as archive:
            for name in archive.namelist():
                if not name.endswith(("/", "/RECORD")):
                    require((library / name).read_bytes() == archive.read(name), "installed file differs")
        repo = root / "consumer"
        subprocess.run(["git", "init", "-q", str(repo)], check=True, env=env)
        skill = Path(".agents/skills/docbokki")
        shutil.copytree(skill, repo / skill)
        subprocess.run(
            [
                python,
                "-c",
                "import sys,yaml,pathlib; p=pathlib.Path('.agents/skills/docbokki'); "
                "m=yaml.safe_load((p/'SKILL.md').read_text().split('---',2)[1]); "
                "assert m['name']=='docbokki' and m['metadata']['version']==sys.argv[1]; "
                "assert (p/'references/records.md').is_file()",
                version,
            ],
            cwd=repo,
            env=env,
            check=True,
        )

        def cli(*args):
            return subprocess.check_output(
                [root / "bin/docbokki", *args], cwd=repo, text=True, env=env
            ).strip()

        require(cli("--version") == f"docbokki {version}", "wrong installed version")
        cli("init", "--dry-run")
        require(not (repo / "docs").exists(), "dry run wrote register")
        cli("init")
        uid = cli("new", "feature", "--title", "Release verification", "--text", "Verify installation.")
        require(uid == "F-00001" and json.loads(cli("show", uid, "--json"))["uid"] == uid, "wrong Feature")
        require(cli("check") == "OK: 1 records", "invalid fresh register")
        print(f"Verified {index} installation of docbokki {version} ({sys.platform})")
