#!/usr/bin/env python3
"""Make `aws s3 sync` skip objects whose bytes are already in the bucket.

The publish-aws job in deploy.yml runs this on `dist/` (the staged site, see
tools/stage_site.sh) before its two `aws s3 sync` passes. It lists the bucket
with the AWS CLI, so it needs credentials that can list it, and it changes
one thing: the modification time (mtime) of files in `dist/`. It writes
nothing to the bucket.

    python3 tools/prepare_s3_sync.py dist --bucket NAME
    python3 tools/prepare_s3_sync.py --self-test   # planted cases, no AWS call

deploy.yml runs the self-test before the real run, and lint.yml runs it with
the other tools' self-tests.

`aws s3 sync` uploads a file when the local size differs or the local mtime
is newer than the object's LastModified. A GitHub checkout, and the `dist/`
copy made from it, gives every file the current time, so a plain sync
re-uploads the whole site on every deploy.

Rewinding mtimes to the last git commit is the usual fix, and it is the wrong
one here. The build rewrites HTML after checkout (SRI hashes, the next-session
date) without a new commit. Those pages would keep an old commit time, look
older than the object already in the bucket, and be skipped, leaving new
assets beside the previous deploy's HTML.

This compares each staged file's MD5 to the object's ETag (the checksum S3
reports for an object) and rewinds the mtime only on a match. SSE-S3, the
S3-managed encryption this bucket uses (infra/terraform/aws/s3.tf), stores a
single-part upload's ETag as the MD5 of the bytes. A multipart ETag contains
a hyphen and is not an MD5, so those objects are always uploaded. A same-size
edit has a different MD5, so it is uploaded too. `--size-only` is not used.

This script replaces neither `aws s3 sync` pass in deploy.yml. Assets still
go up before HTML, and the second pass still prunes keys that are gone. A
file this script rewound is not newer than the object, so both passes skip
it.

The script refuses a `dist/` that is far smaller than the bucket. The second
pass uses `--delete`, and a partial artifact would otherwise remove the keys
it failed to contain.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

# A single-part SSE-S3 ETag is 32 hex characters. Anything else (a multipart
# ETag, which looks like "<md5>-<part count>", or an unexpected shape) is
# treated as "do not skip". Re-uploading is the safe direction.
_MD5_HEX = frozenset("0123456789abcdef")

# How far behind the object's LastModified a matching file is stamped.
# `aws s3 sync` uploads when the source mtime is strictly newer. Stamping
# equal to the second can still look newer once both sides round, so the
# match sits two seconds earlier and cannot.
SKEW_SECONDS = 2

# Below this, dist/ is not a build of this site. Refuse rather than let
# `--delete` prune the bucket down to a handful of files.
MIN_LOCAL_FILES = 100

# A build that lost half its files must not be treated as a deletion.
# Ordinary deploys remove a handful of keys, never half the bucket.
MAX_SHRINK = 0.5


@dataclass(frozen=True)
class Remote:
    etag: str
    size: int
    last_modified: int  # epoch seconds


def etag_md5(etag: str) -> str | None:
    """Return the hex MD5 when `etag` is a single-part digest, else None."""
    value = etag.strip().strip('"').lower()
    if len(value) == 32 and set(value) <= _MD5_HEX:
        return value
    return None


def file_md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def should_skip(local_md5: str, local_size: int, remote: Remote | None) -> bool:
    """True when the local bytes are the object already stored.

    False means the file keeps its fresh mtime and `aws s3 sync` uploads it.
    """
    if remote is None:
        return False
    digest = etag_md5(remote.etag)
    if digest is None:
        return False
    if remote.size != local_size:
        return False
    return digest == local_md5


def check_counts(local_count: int, remote_count: int) -> None:
    """Raise before a sync that would delete the live site by mistake."""
    if local_count < MIN_LOCAL_FILES:
        raise RuntimeError(
            f"dist/ has {local_count} files, under the {MIN_LOCAL_FILES} minimum. "
            "Refusing to sync, because the HTML pass deletes keys that are absent locally."
        )
    if remote_count and local_count < remote_count * MAX_SHRINK:
        raise RuntimeError(
            f"dist/ has {local_count} files and the bucket has {remote_count} objects. "
            "Refusing to sync, because that would delete more than half the live site."
        )


def iter_files(root: Path):
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            path = Path(dirpath) / name
            # A symlink is not hashed. Leaving it out of the plan keeps its
            # fresh mtime, so the sync uploads it instead of skipping it.
            if path.is_symlink() or not path.is_file():
                continue
            yield path


def plan(root: Path, remotes: dict[str, Remote]) -> tuple[list[tuple[Path, int]], list[str]]:
    """Split the tree into (path, mtime-to-stamp) skips and relative uploads."""
    skips: list[tuple[Path, int]] = []
    uploads: list[str] = []
    for path in iter_files(root):
        rel = path.relative_to(root).as_posix()
        size = path.stat().st_size
        remote = remotes.get(rel)
        if should_skip(file_md5(path), size, remote):
            assert remote is not None
            skips.append((path, max(0, remote.last_modified - SKEW_SECONDS)))
        else:
            uploads.append(rel)
    return skips, uploads


def apply_plan(skips: list[tuple[Path, int]]) -> None:
    for path, when in skips:
        os.utime(path, (when, when))


def parse_listing(payload: dict) -> dict[str, Remote]:
    remotes: dict[str, Remote] = {}
    for obj in payload.get("Contents") or []:
        modified = obj["LastModified"]
        if isinstance(modified, (int, float)):
            epoch = int(modified)
        else:
            text = str(modified).replace("Z", "+00:00")
            epoch = int(datetime.fromisoformat(text).timestamp())
        remotes[obj["Key"]] = Remote(etag=str(obj["ETag"]), size=int(obj["Size"]), last_modified=epoch)
    return remotes


def list_bucket(bucket: str) -> dict[str, Remote]:
    """Every current object. Pagination is required: one page is 1,000 keys,
    and a short list would look like those keys were new and, worse, like the
    rest of the bucket had been deleted."""
    remotes: dict[str, Remote] = {}
    token: str | None = None
    pages = 0
    while True:
        cmd = [
            "aws", "s3api", "list-objects-v2",
            "--bucket", bucket,
            "--output", "json",
        ]
        endpoint = os.environ.get("AWS_ENDPOINT_URL")
        if endpoint:
            cmd += ["--endpoint-url", endpoint]
        if token:
            cmd += ["--continuation-token", token]
        # Keep stderr off stdout. A warning on the same stream is not JSON,
        # and parsing it as the listing would either fail the deploy or, worse,
        # be read as an empty bucket.
        result = subprocess.run(cmd, text=True, capture_output=True)
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()
            raise RuntimeError(detail or f"list-objects-v2 exited {result.returncode}")
        payload = json.loads(result.stdout)
        remotes.update(parse_listing(payload))
        pages += 1
        if not payload.get("IsTruncated"):
            break
        token = payload.get("NextContinuationToken")
        if not token:
            raise RuntimeError(
                f"S3 listing was truncated after {pages} pages with no continuation token. "
                "Refusing to guess which keys exist."
            )
        if pages > 100:
            raise RuntimeError("S3 listing exceeded 100 pages. Refusing to continue.")
    return remotes


def prepare(root: Path, bucket: str) -> tuple[int, int, int]:
    remotes = list_bucket(bucket)
    local_count = sum(1 for _ in iter_files(root))
    check_counts(local_count, len(remotes))
    skips, uploads = plan(root, remotes)
    apply_plan(skips)
    non_md5 = sum(1 for remote in remotes.values() if etag_md5(remote.etag) is None)
    print(
        f"prepare_s3_sync: {local_count} local files, {len(remotes)} objects, "
        f"skip {len(skips)}, upload {len(uploads)}, non-md5 etags {non_md5}"
    )
    if remotes and not skips and non_md5 == len(remotes):
        print(
            "::warning::No object had an MD5 ETag, so nothing was skipped. "
            "The sync will re-upload the tree, which is the previous behavior."
        )
    return len(skips), len(uploads), non_md5


def self_test() -> int:
    same = b"hello-world"
    other = b"hello-earth"  # same length, different bytes
    assert len(same) == len(other)
    same_md5 = hashlib.md5(same).hexdigest()
    other_md5 = hashlib.md5(other).hexdigest()
    assert same_md5 != other_md5

    remote = Remote(etag=f'"{same_md5}"', size=len(same), last_modified=1_700_000_000)
    assert should_skip(same_md5, len(same), remote), "a matching MD5 must skip"
    assert should_skip(same_md5, len(same), Remote(etag=same_md5, size=len(same), last_modified=1)), \
        "an unquoted ETag must skip"
    assert not should_skip(other_md5, len(other), remote), "same size, different bytes must upload"
    assert not should_skip(same_md5, len(same) + 1, remote), "a size mismatch must upload"
    assert not should_skip(same_md5, len(same), None), "a missing key must upload"
    multipart = Remote(etag=f'"{same_md5}-2"', size=len(same), last_modified=1)
    assert etag_md5(multipart.etag) is None
    assert not should_skip(same_md5, len(same), multipart), "a multipart ETag must upload"

    # The plant has to move a real mtime, or a no-op rewind would pass.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        match = root / "img" / "same.webp"
        match.parent.mkdir()
        match.write_bytes(same)
        changed = root / "page.html"
        changed.write_bytes(other)
        fresh = root / "img" / "new.png"
        fresh.write_bytes(b"brand-new")
        now = int(time.time())
        os.utime(match, (now, now))
        os.utime(changed, (now, now))
        before = match.stat().st_mtime
        remotes = {
            "img/same.webp": remote,
            "page.html": Remote(etag=f'"{same_md5}"', size=len(same), last_modified=1_700_000_000),
        }
        skips, uploads = plan(root, remotes)
        assert [p.name for p, _ in skips] == ["same.webp"], skips
        assert sorted(uploads) == ["img/new.png", "page.html"], uploads
        apply_plan(skips)
        assert match.stat().st_mtime == remote.last_modified - SKEW_SECONDS
        assert match.stat().st_mtime < before, "plant did nothing: the match was not rewound"
        assert changed.stat().st_mtime == now, "a changed page was rewound"

    check_counts(4000, 4200)
    try:
        check_counts(50, 0)
    except RuntimeError:
        pass
    else:
        raise AssertionError("a tiny dist/ was accepted")
    try:
        check_counts(1000, 4000)
    except RuntimeError:
        pass
    else:
        raise AssertionError("a dist/ under half the bucket was accepted")

    listing = parse_listing({
        "Contents": [{
            "Key": "a.txt",
            "ETag": f'"{same_md5}"',
            "Size": len(same),
            "LastModified": "2026-01-02T03:04:05+00:00",
        }]
    })
    assert listing["a.txt"].etag == f'"{same_md5}"'
    assert listing["a.txt"].size == len(same)
    assert listing["a.txt"].last_modified > 0

    print("prepare_s3_sync self-test: ok")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    if len(argv) == 3 and argv[1] == "--bucket":
        root = Path(argv[0])
        bucket = argv[2]
    elif len(argv) == 2 and argv[0] == "--bucket":
        print("usage: prepare_s3_sync.py DIST --bucket BUCKET", file=sys.stderr)
        return 2
    else:
        print("usage: prepare_s3_sync.py DIST --bucket BUCKET | --self-test", file=sys.stderr)
        return 2
    if not root.is_dir():
        print(f"dist directory not found: {root}", file=sys.stderr)
        return 1
    if not bucket or "/" in bucket or bucket.startswith("s3:"):
        print(f"bucket must be a bare name, got {bucket!r}", file=sys.stderr)
        return 2
    try:
        prepare(root, bucket)
    except subprocess.CalledProcessError as exc:
        detail = (exc.output or "").strip() or exc
        print(f"::error::{detail}", file=sys.stderr)
        return 1
    except (RuntimeError, json.JSONDecodeError, OSError) as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
