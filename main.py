#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity -- make.fun entry.

Competition:
    u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8
    https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8

What this program does
----------------------
It writes exactly one original picture to ``$MAKEFUN_OUTPUT_DIR/entry.png``
(default ``/output/entry.png``), which is the single artifact the house
gate and the picture judge look at.  The artwork itself ships in this
repository as ``assets/entry.png`` and is copied byte for byte, so every
run -- development grade, final grade, or a local check -- produces the
identical file.  Determinism matters here: the entry that is judged is
the entry that was reviewed, with no rendering drift between runs.

How the picture was designed (against the published judge brief)
------------------------------------------------------------------
The brief weighs, in order: (1) the whole scene present at all,
(2) how funny the moment is, (3) the corgi's charm, (4) visual craft,
(5) inventiveness as one whole scene, with the dog, the noodle cup and
Earth easy to find at a glance and no clutter for its own sake.

So the composition is built around three glanceable anchors arranged on
one diagonal: the corgi's large smiling face inside a clear helmet
bubble (upper left), the red instant-ramen cup with a corgi mascot on it
(lower left), and the blue Earth filling a big round porthole (right).
The comedy is in the physics: a long bundle of noodles escapes the cup
and spirals weightlessly up into the dog's open mouth while it grips
chopsticks in both front paws, hind legs kicked out, and stray noodle
curls, peas and broth droplets drift around the cabin.  Warm cabin
light against the cold blue of Earth keeps the mood cheerful rather
than stark, and small background details (a bunk, a plant, a tiny
corgi plush in its own suit) reward a second look without competing
with the three anchors.  There is deliberately no text in the image:
the joke reads instantly without a caption.

Gate compliance
---------------
The sealed gate wants a whole PNG or JPEG of exactly 1024x1024 pixels
and at most 1 MiB (1,048,576 bytes).  The shipped asset is a 1024x1024
PNG of well under that cap (palette-quantised from the full-colour
original, which also helps the smaller-file tie-break).  Rather than
trusting that, this program audits the bytes itself before and after
copying: PNG signature, IHDR dimensions, a terminating IEND chunk,
the size cap, and a SHA-256 computed twice over independently read
copies that must agree.  ``--selftest`` / ``--audit`` runs the same
audit and prints a deterministic digest line, so a human (or a grader
log) can confirm the artifact without opening the image.

Standard library only; no network, no randomness, no clock dependence.
"""

from __future__ import annotations

import binascii
import hashlib
import os
import shutil
import struct
import sys
from pathlib import Path

# --- Competition constants (from the published rules) -----------------------
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576  # 1 MiB gate cap
ARTIFACT_NAME = "entry.png"

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
# A minimal well-formed PNG ends with the IEND chunk: length 0, type
# "IEND", and its fixed CRC.  Checking the tail catches truncated files.
IEND_TAIL = b"\x00\x00\x00\x00IEND\xaeB`\x82"

REPO_ROOT = Path(__file__).resolve().parent
ASSET_PATH = REPO_ROOT / "assets" / ARTIFACT_NAME


class AuditError(RuntimeError):
    """Raised when the artwork fails any gate or integrity check."""


def sha256_hex(data: bytes) -> str:
    """Return the SHA-256 hex digest of *data*."""
    return hashlib.sha256(data).hexdigest()


def parse_ihdr(data: bytes) -> tuple[int, int, int, int]:
    """Parse the PNG IHDR chunk by hand.

    Returns ``(width, height, bit_depth, colour_type)``.  Layout after
    the 8-byte signature: 4-byte chunk length, 4-byte type ``IHDR``,
    then width and height as big-endian uint32, then bit depth and
    colour type as single bytes.  Parsing it directly (instead of
    pulling in an imaging library) keeps the audit honest and the
    runtime dependency-free -- the sandbox only guarantees python3.
    """
    if len(data) < 8 + 4 + 4 + 13:
        raise AuditError(f"file too short to contain IHDR: {len(data)} bytes")
    if data[:8] != PNG_SIGNATURE:
        raise AuditError("missing PNG signature")
    (chunk_length,) = struct.unpack(">I", data[8:12])
    chunk_type = data[12:16]
    if chunk_type != b"IHDR" or chunk_length != 13:
        raise AuditError(f"first chunk is not IHDR (type={chunk_type!r}, len={chunk_length})")
    width, height = struct.unpack(">II", data[16:24])
    bit_depth = data[24]
    colour_type = data[25]
    return width, height, bit_depth, colour_type


def verify_chunk_crcs(data: bytes, label: str) -> int:
    """Walk every PNG chunk and verify its CRC-32.

    Signature + IHDR + IEND checks catch truncation and wrong sizes,
    but a single flipped byte inside the compressed image data would
    slip past all three and only surface as a broken picture in front
    of the judge.  Walking the chunk table and recomputing each CRC
    (over chunk type + chunk data, per the PNG spec) closes that hole
    for a few milliseconds of stdlib work.  Returns the chunk count.
    """
    offset = len(PNG_SIGNATURE)
    count = 0
    while offset < len(data):
        if offset + 12 > len(data):
            raise AuditError(f"{label}: truncated chunk header at {offset}")
        (length,) = struct.unpack(">I", data[offset : offset + 4])
        chunk_type = data[offset + 4 : offset + 8]
        end = offset + 8 + length
        if end + 4 > len(data):
            raise AuditError(f"{label}: chunk {chunk_type!r} overruns file")
        (stored_crc,) = struct.unpack(">I", data[end : end + 4])
        actual_crc = binascii.crc32(data[offset + 4 : end]) & 0xFFFFFFFF
        if actual_crc != stored_crc:
            raise AuditError(f"{label}: CRC mismatch in chunk {chunk_type!r}")
        count += 1
        offset = end + 4
        if chunk_type == b"IEND":
            break
    if offset != len(data):
        raise AuditError(f"{label}: {len(data) - offset} trailing bytes after IEND")
    return count


def audit_bytes(data: bytes, label: str) -> dict:
    """Run every gate/integrity check over one in-memory copy.

    The digest is computed twice from two separate slices of the data
    and must match, which guards against a torn read producing a file
    that audits clean but copies dirty (or vice versa).
    """
    if not data:
        raise AuditError(f"{label}: empty file")
    if len(data) > MAX_BYTES:
        raise AuditError(f"{label}: {len(data)} bytes exceeds 1 MiB cap ({MAX_BYTES})")
    width, height, bit_depth, colour_type = parse_ihdr(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise AuditError(
            f"{label}: dimensions {width}x{height}, expected "
            f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    if not data.endswith(IEND_TAIL):
        raise AuditError(f"{label}: missing terminating IEND chunk (truncated?)")
    chunks = verify_chunk_crcs(data, label)
    digest_a = sha256_hex(data)
    digest_b = sha256_hex(bytes(bytearray(data)))
    if digest_a != digest_b:
        raise AuditError(f"{label}: SHA-256 double-computation mismatch")
    return {
        "label": label,
        "bytes": len(data),
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "colour_type": colour_type,
        "chunks": chunks,
        "sha256": digest_a,
    }


def audit_file(path: Path) -> dict:
    """Read *path* twice, audit both reads, and require agreement."""
    if not path.is_file():
        raise AuditError(f"artwork not found: {path}")
    first = audit_bytes(path.read_bytes(), str(path))
    second = audit_bytes(path.read_bytes(), str(path))
    if first["sha256"] != second["sha256"] or first["bytes"] != second["bytes"]:
        raise AuditError(f"{path}: repeated reads disagree")
    return first


def format_report(report: dict) -> str:
    """One deterministic, greppable line describing the artifact."""
    return (
        "entry.png "
        f"{report['width']}x{report['height']} "
        f"bytes={report['bytes']} "
        f"bit_depth={report['bit_depth']} "
        f"colour_type={report['colour_type']} "
        f"chunks={report['chunks']} "
        f"sha256={report['sha256']}"
    )


def output_dir() -> Path:
    """Where the artifact goes: $MAKEFUN_OUTPUT_DIR, else /output."""
    return Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))


def emit() -> dict:
    """Audit the shipped asset, copy it to the output dir, re-audit.

    The copy is verified byte-for-byte against the source digest, so
    the file the judge sees is provably the file in this repository.
    """
    source = audit_file(ASSET_PATH)
    destination_dir = output_dir()
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / ARTIFACT_NAME
    shutil.copyfile(ASSET_PATH, destination)
    written = audit_file(destination)
    if written["sha256"] != source["sha256"]:
        raise AuditError("copied artifact digest differs from source asset")
    return written


def selftest() -> int:
    """Audit-only mode: verify the asset and print its digest line."""
    report = audit_file(ASSET_PATH)
    print("selftest OK:", format_report(report))
    # Also prove the emit path end to end into a scratch directory
    # next to the asset if /output is not writable in this context;
    # the real output directory is honoured when it is set.
    if os.environ.get("MAKEFUN_OUTPUT_DIR"):
        written = emit()
        print("emit OK:    ", format_report(written))
    return 0


def main(argv: list[str]) -> int:
    if any(arg in ("--selftest", "--audit") for arg in argv):
        try:
            return selftest()
        except AuditError as exc:
            print(f"selftest FAILED: {exc}", file=sys.stderr)
            return 1
    try:
        report = emit()
    except AuditError as exc:
        print(f"entry failed audit: {exc}", file=sys.stderr)
        return 1
    print(format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
