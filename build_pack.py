#!/usr/bin/env python3
"""Build and verify LiargameBGM-26.3-26.4.zip from pack.mcmeta and assets/."""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT_ZIP = ROOT / "LiargameBGM-26.3-26.4.zip"


def build_pack(output_path: Path = OUTPUT_ZIP) -> Path:
    pack_meta = ROOT / "pack.mcmeta"
    assets_dir = ROOT / "assets"
    if not pack_meta.is_file():
        raise FileNotFoundError(f"Missing pack.mcmeta: {pack_meta}")
    if not assets_dir.is_dir():
        raise FileNotFoundError(f"Missing assets directory: {assets_dir}")

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(pack_meta, "pack.mcmeta")
        for path in sorted(assets_dir.rglob("*")):
            if path.is_file():
                arcname = path.relative_to(ROOT).as_posix()
                zf.write(path, arcname)

    verify_pack(output_path)
    return output_path


def verify_pack(zip_path: Path) -> None:
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        required = {
            "pack.mcmeta",
            "assets/liargame/sounds.json",
            "assets/liargame/sounds/bgm/seteon.ogg",
        }
        missing = required - names
        if missing:
            raise ValueError(f"Missing entries in resource pack: {sorted(missing)}")

        for name in names:
            if name != "pack.mcmeta" and not name.startswith("assets/"):
                raise ValueError(f"Unexpected entry in resource pack: {name}")

        meta = json.loads(zf.read("pack.mcmeta").decode("utf-8"))
        pack = meta.get("pack", {})
        if pack.get("pack_format") != 88:
            raise ValueError(f"Unexpected pack_format: {pack.get('pack_format')}")
        if pack.get("min_format") != [88, 0] or pack.get("max_format") != [104, 99]:
            raise ValueError(f"Unexpected min/max_format: {pack}")
        supported = pack.get("supported_formats", {})
        if supported.get("min_inclusive") != 88 or supported.get("max_inclusive") != 104:
            raise ValueError(f"Unexpected supported_formats: {supported}")

        sounds = json.loads(zf.read("assets/liargame/sounds.json").decode("utf-8"))
        if "bgm.seteon" not in sounds:
            raise ValueError("Missing bgm.seteon in assets/liargame/sounds.json")

        ogg_bytes = zf.read("assets/liargame/sounds/bgm/seteon.ogg")
        if len(ogg_bytes) < 4 or ogg_bytes[:4] != b"OggS":
            raise ValueError("Invalid OggS header in assets/liargame/sounds/bgm/seteon.ogg")

        bad_file = zf.testzip()
        if bad_file is not None:
            raise ValueError(f"Corrupt ZIP entry: {bad_file}")

    print(f"OK: {zip_path} ({zip_path.stat().st_size:,} bytes, {len(names)} entries)")


def main() -> int:
    output = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else OUTPUT_ZIP
    build_pack(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
