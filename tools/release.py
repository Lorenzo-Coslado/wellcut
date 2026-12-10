"""Build unsigned source and npm archives strictly from the reviewed file inventory."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

from check_source import SOURCE, public_files

PACKAGE = json.loads((SOURCE / "package.json").read_text())
NAME, VERSION = PACKAGE["name"], PACKAGE["version"]


def source_archive(output, names):
    with output.open("wb") as stream, gzip.GzipFile(fileobj=stream, filename="", mode="wb", compresslevel=9, mtime=0) as zipped:
        with tarfile.open(fileobj=zipped, mode="w", format=tarfile.PAX_FORMAT) as tar:
            for name in names:
                path = SOURCE / name
                content = path.read_bytes()
                info = tarfile.TarInfo(f"wellcut-{VERSION}/{name}")
                info.mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
                info.size = len(content)
                tar.addfile(info, io.BytesIO(content))


def package_files(names):
    return {name for name in names if name in {"package.json", "LICENSE", "README.md"} or any(
        name == entry or entry.endswith("/") and name.startswith(entry) for entry in PACKAGE["files"])}


def check_archive(archive, prefix, expected):
    remaining = set(expected)
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            name = member.name.removeprefix(prefix)
            if member.name != prefix + name or not member.isfile() or name not in remaining:
                raise ValueError(f"Unexpected member in {archive.name}: {member.name}")
            path = SOURCE / name
            mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
            if (member.mode != mode or member.size != path.stat().st_size
                    or tar.extractfile(member).read() != path.read_bytes()):
                raise ValueError(f"Release content or permissions differ: {name}")
            remaining.remove(name)
    if remaining:
        raise ValueError(f"Missing files in {archive.name}: {sorted(remaining)}")


def check_release(destination):
    names = public_files()
    check_archive(destination / f"{NAME}-{VERSION}.tgz", "package/", package_files(names))
    check_archive(destination / f"{NAME}-{VERSION}-source.tar.gz", f"{NAME}-{VERSION}/", names)


def build(destination):
    names = public_files()
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        stage = tmp / "source"
        for name in names:
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SOURCE / name, target)
        output = subprocess.check_output(["npm", "pack", "--json", "--offline", "--ignore-scripts",
                                          "--pack-destination", str(tmp), "--cache", str(tmp/"cache")], cwd=stage)
        pkg, = json.loads(output)
        expected = package_files(names)
        if {f["path"] for f in pkg["files"]} != expected:
            raise ValueError("npm contents differ from the approved package inventory.")
        archive = tmp / pkg["filename"]
        source = tmp / f"wellcut-{VERSION}-source.tar.gz"
        source_archive(source, names)
        check_release(tmp)
        checksums = []
        for path in (archive, source):
            checksums.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
            shutil.copyfile(path, destination / path.name)
        (destination / "SHA256SUMS").write_text("\n".join(checksums) + "\n")
        print("\n".join(checksums))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--check", action="store_true", help="compare both archives with the source inventory")
    args = parser.parse_args()
    (check_release if args.check else build)(args.destination.resolve())
