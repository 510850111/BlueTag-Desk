# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""Create the UTF-8 named portable zip from dist/BlueTagDesk."""
from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from bluetag import __version__  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "dist" / "BlueTagDesk")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "dist" / f"BlueTagDesk-{__version__}-win-x64.zip",
    )
    args = parser.parse_args()
    source = args.source.resolve()
    if not (source / "BlueTagDesk.exe").is_file():
        raise SystemExit(f"Build first: {source / 'BlueTagDesk.exe'} is missing")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        args.output.unlink()
    with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                # Path.as_posix keeps non-ASCII names and forces the UTF-8 flag.
                archive.write(path, "BlueTagDesk/" + path.relative_to(source).as_posix())
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    print(f"Archive: {args.output}")
    print(f"Size:    {args.output.stat().st_size:,} bytes")
    print(f"SHA-256: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
