#!/usr/bin/env python3
"""Fetch a pinned K3 EC archive and safely stage its Fastboot bundle."""
import argparse
import hashlib
import http.client
import lzma
import os
from pathlib import Path
import re
import tarfile
import tempfile
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

MAX_ARCHIVE_SIZE = 128 * 1024 * 1024
MAX_BUNDLE_SIZE = 64 * 1024 * 1024
RELEASE_RE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
SHA256_RE = re.compile(r"[0-9a-fA-F]{64}")


class FetchError(Exception):
    pass


def sha256_value(value):
    if not isinstance(value, str) or not SHA256_RE.fullmatch(value):
        raise FetchError("expected a 64-digit SHA-256 value")
    return value.lower()


def source_location(base, filename):
    url = urlsplit(base)
    if not url.scheme:
        return Path(base).expanduser() / filename
    if url.scheme not in {"https", "http", "file"} or url.username or url.password:
        raise FetchError("base URL must be HTTP(S), file, or a local path without URL credentials")
    return url._replace(path=f"{url.path.rstrip('/')}/{filename}", fragment="").geturl()


def verify_file(path, digest, limit):
    total = 0
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            total += len(chunk)
            if total > limit:
                raise FetchError(f"{path.name} exceeds the size limit")
            checksum.update(chunk)
    if not total or checksum.hexdigest() != digest:
        raise FetchError(f"{path.name} SHA-256 mismatch")


def cache_archive(args, archive_name, digest):
    cache = args.cache_dir / f"{digest}-{archive_name}"
    try:
        verify_file(cache, digest, MAX_ARCHIVE_SIZE)
        return cache
    except (FileNotFoundError, FetchError) as exc:
        if args.offline:
            raise FetchError("offline cache unavailable or invalid for EC archive") from exc
    source = source_location(args.base_url, archive_name)
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    try:
        if isinstance(source, Path):
            stream = source.open("rb")
        else:
            request = Request(source, headers={"User-Agent": "k3-ec-release/1"})
            stream = urlopen(request, timeout=60)
        with stream, tempfile.NamedTemporaryFile(
            dir=args.cache_dir, prefix=f".{archive_name}.", delete=False
        ) as handle:
            temporary = Path(handle.name)
            total, checksum = 0, hashlib.sha256()
            try:
                while chunk := stream.read(1024 * 1024):
                    total += len(chunk)
                    if total > MAX_ARCHIVE_SIZE:
                        raise FetchError("EC archive exceeds the size limit")
                    checksum.update(chunk)
                    handle.write(chunk)
                if not total or checksum.hexdigest() != digest:
                    raise FetchError("EC archive SHA-256 mismatch")
                handle.flush()
                os.fsync(handle.fileno())
                os.chmod(temporary, 0o644)
                os.replace(temporary, cache)
            finally:
                temporary.unlink(missing_ok=True)
    except (OSError, http.client.HTTPException, ValueError) as exc:
        raise FetchError(f"cannot fetch EC archive: {type(exc).__name__}") from exc
    return cache


def extract_bundle(archive, release, output):
    member_name = f"ec.{release}/ec.bin"
    try:
        with tarfile.open(archive, mode="r:xz") as tar:
            members = [member for member in tar.getmembers() if member.name == member_name]
            if len(members) != 1 or not members[0].isfile():
                raise FetchError("EC archive must contain one regular expected ec.bin")
            member = members[0]
            if not 0 < member.size <= MAX_BUNDLE_SIZE:
                raise FetchError("archived ec.bin size is invalid")
            stream = tar.extractfile(member)
            if stream is None:
                raise FetchError("cannot read archived ec.bin")
            output.parent.mkdir(parents=True, exist_ok=True)
            with stream, tempfile.NamedTemporaryFile(
                dir=output.parent, prefix=f".{output.name}.", delete=False
            ) as handle:
                temporary = Path(handle.name)
                total = 0
                try:
                    while chunk := stream.read(1024 * 1024):
                        total += len(chunk)
                        handle.write(chunk)
                    if total != member.size:
                        raise FetchError("archived ec.bin size mismatch")
                    handle.flush()
                    os.fsync(handle.fileno())
                    os.chmod(temporary, 0o644)
                    os.replace(temporary, output)
                finally:
                    temporary.unlink(missing_ok=True)
    except (tarfile.TarError, lzma.LZMAError, EOFError, OSError) as exc:
        raise FetchError(f"cannot read EC archive: {type(exc).__name__}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("fetch", help="fetch and verify the pinned EC archive")
    fetch.add_argument("--base-url", required=True)
    fetch.add_argument("--release", required=True)
    fetch.add_argument("--archive-sha256", required=True)
    fetch.add_argument("--cache-dir", type=Path, required=True)
    fetch.add_argument("--output", type=Path, required=True)
    fetch.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    try:
        if not RELEASE_RE.fullmatch(args.release):
            raise FetchError("release must be a version such as 1.0.0")
        digest = sha256_value(args.archive_sha256)
        archive_name = f"ec.{args.release}.tar.xz"
        archive = cache_archive(args, archive_name, digest)
        extract_bundle(archive, args.release, args.output)
        print(f"staged {args.output} from verified {archive_name}")
    except (FetchError, OSError, ValueError) as exc:
        parser.exit(1, f"error: {exc}\n")


if __name__ == "__main__":
    main()
