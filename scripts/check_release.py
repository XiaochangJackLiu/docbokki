"""Compare release files with the reviewed checkout and, on promotion, with TestPyPI."""

import argparse
import configparser
import hashlib
import json
import tarfile
import tomllib
import urllib.request
import zipfile
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import urlsplit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(dist, expected, testpypi):
    root = Path(__file__).resolve().parents[1]
    config = tomllib.loads((root / "pyproject.toml").read_text())
    project = config["project"]
    name, version = project["name"], project["version"]
    stem = f"{name}-{version}"
    wheel, sdist = dist / f"{stem}-py3-none-any.whl", dist / f"{stem}.tar.gz"
    require(set(dist.iterdir()) == {wheel, sdist}, "expected exactly one wheel and one sdist")
    hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (wheel, sdist)}
    for path, digest in zip((wheel, sdist), expected, strict=True):
        if digest is not None:
            require(hashes[path.name] == digest, f"{path.name}: reviewed digest differs")

    modules = {
        p.relative_to(root / "src").as_posix(): p.read_bytes() for p in (root / "src" / name).glob("*.py")
    }
    modules[f"{name}/ontology.yaml"] = (root / "src" / name / "ontology.yaml").read_bytes()
    license_text = (root / "LICENSE").read_bytes()
    readme = (root / project["readme"]).read_bytes()
    info = f"{stem}.dist-info"
    shared = {
        "LICENSE": license_text,
        project["readme"]: readme,
        "pyproject.toml": (root / "pyproject.toml").read_bytes(),
    }
    with zipfile.ZipFile(wheel) as archive:
        meta = archive.read(f"{info}/METADATA")
        names = [f.filename for f in archive.infolist() if not f.is_dir()]
        files = {**modules, f"{info}/licenses/LICENSE": license_text}
        misc = {f"{info}/{f}" for f in ("METADATA", "WHEEL", "RECORD", "entry_points.txt")}
        require(sorted(names) == sorted(files.keys() | misc), "unexpected wheel inventory")
        for path, data in files.items():
            require(archive.read(path) == data, f"wheel differs at {path}")
        entries = configparser.ConfigParser()
        entries.read_string(archive.read(f"{info}/entry_points.txt").decode())
        require(
            entries.sections() == ["console_scripts"]
            and dict(entries["console_scripts"]) == project["scripts"],
            "console entry points differ",
        )
    with tarfile.open(sdist, "r:gz") as archive:
        files = {**shared, "PKG-INFO": meta, **{f"src/{p}": data for p, data in modules.items()}}
        members = [m for m in archive.getmembers() if not m.isdir()]
        if f"{stem}/pyproject.toml.orig" in archive.getnames():
            files["pyproject.toml.orig"] = shared["pyproject.toml"]
        require(
            sorted(m.name for m in members) == sorted(f"{stem}/{p}" for p in files),
            "unexpected sdist inventory",
        )
        for member in members:
            require(
                member.isfile()
                and archive.extractfile(member).read() == files[member.name.removeprefix(stem + "/")],
                f"sdist differs at {member.name}",
            )
    headers = BytesParser().parsebytes(meta)
    require(headers["Name"] == name and headers["Version"] == version, "name/version differ")
    require(
        headers["Requires-Python"].replace(" ", "") == project["requires-python"], "Python range differs"
    )
    require(
        sorted(headers.get_all("Requires-Dist", [])) == sorted(project["dependencies"]),
        "dependencies differ",
    )
    require(
        headers["License-Expression"] == "MIT" and headers.get_all("License-File") == ["LICENSE"],
        "license metadata differs",
    )
    require(
        headers["Description-Content-Type"] == "text/markdown"
        and headers.get_payload(decode=True).rstrip(b"\n") == readme.rstrip(b"\n"),
        "README differs",
    )

    if testpypi:
        with urllib.request.urlopen(
            f"https://test.pypi.org/pypi/{name}/{version}/json", timeout=30
        ) as response:
            published = json.load(response)["urls"]
        require(sorted(f["filename"] for f in published) == sorted(hashes), "TestPyPI file list differs")
        for file in published:
            digest = hashes[file["filename"]]
            url = urlsplit(file["url"])
            require(
                not file["yanked"] and file["digests"]["sha256"] == digest,
                "TestPyPI version differs or is yanked",
            )
            require(
                url.scheme == "https" and url.hostname == "test-files.pythonhosted.org",
                "unexpected TestPyPI file host",
            )
            with urllib.request.urlopen(file["url"], timeout=30) as response:
                require(
                    hashlib.file_digest(response, "sha256").hexdigest() == digest,
                    "TestPyPI download differs",
                )
    for filename, digest in hashes.items():
        print(digest, filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("--wheel-sha256")
    parser.add_argument("--sdist-sha256")
    parser.add_argument("--testpypi", action="store_true")
    args = parser.parse_args()
    check(args.dist, [args.wheel_sha256, args.sdist_sha256], args.testpypi)
