"""Portable DVP writer. No Qt dependency."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile
import time
import zipfile

GAME_ID = r"[a-z0-9]+(?:-[a-z0-9]+)*"
VERSION = r"[0-9A-Za-z][0-9A-Za-z.+_-]{0,63}"
RESERVED = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)", re.I)


def check_name(name):
    if (name.endswith((" ", ".")) or RESERVED.match(name)
            or any(c in '<>:"|?*\\' or ord(c) < 32 for c in name)):
        raise ValueError(f"Unsupported DVP file name: {name}")


def build(source, output, name, exe, cover=None, game_id="", game_version="",
          workmods=False, progress=lambda done, total: None):
    root, target = Path(source).resolve(strict=True), Path(output).absolute()
    if not root.is_dir() or target.resolve().is_relative_to(root):
        raise ValueError("Select a game folder and an output path outside it.")
    if not name.strip() or not exe.strip():
        raise ValueError("Name and executable are required.")
    if game_id and (len(game_id) > 64 or not re.fullmatch(GAME_ID, game_id)
                    or game_id == "default" or RESERVED.match(game_id)):
        raise ValueError("Invalid game_id (example: mbo-demo)")
    if workmods and not game_id:
        raise ValueError("Workmods requires game_id.")
    if game_version and not re.fullmatch(VERSION, game_version):
        raise ValueError("Invalid game_version (example: 1.0.0)")
    files, seen = {}, set()

    def fail(error):
        raise error

    for folder, dirs, names in os.walk(root, onerror=fail):
        for leaf in sorted(dirs + names):
            path = Path(folder) / leaf
            rel = path.relative_to(root).as_posix()
            check_name(leaf)
            if rel.casefold() == "manifest.json":
                raise ValueError("manifest.json is reserved at the root of a DVP.")
            if (path.is_symlink() or not path.resolve().is_relative_to(root)
                    or getattr(path, "is_junction", lambda: False)()
                    or rel.casefold() in seen):
                raise ValueError(f"Unsupported link or duplicate: {rel}")
            seen.add(rel.casefold())
            if leaf in names:
                if not path.is_file():
                    raise ValueError(f"Not a regular file: {rel}")
                files[rel] = path

    wanted = exe.replace("\\", "/").casefold()
    matches = [f for f in files if f.casefold() == wanted]
    if not matches and "/" not in wanted:
        matches = [f for f in files if Path(f).name.casefold() == wanted]
    if len(matches) != 1 or not wanted.endswith(".exe"):
        raise ValueError(f"Specify a unique relative EXE path: {exe}")
    manifest = dict(name=name.strip(), exe=matches[0], version="1.0",
                    created=time.strftime("%Y-%m-%d %H:%M:%S"),
                    files_count=len(files), total_size=sum(p.stat().st_size for p in files.values()),
                    schema_version=2, integrations={"workmods": workmods})
    if game_id:
        manifest["game_id"] = game_id
    if game_version:
        manifest["game_version"] = game_version
    if cover:
        manifest.update(cover_data=Path(cover).read_bytes().hex(), cover_ext=".png")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        staging = Path(tmp.name)
    try:
        with zipfile.ZipFile(staging, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False))
            for i, (rel, path) in enumerate(files.items(), 1):
                archive.write(path, rel)
                if i % max(1, len(files) // 100) == 0 or i == len(files):
                    progress(i, len(files))
        os.replace(staging, target)
    finally:
        staging.unlink(missing_ok=True)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output")
    for option in ("name", "exe", "game-id", "game-version"):
        parser.add_argument("--" + option, required=option in ("name", "exe"), default="")
    parser.add_argument("--workmods", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = vars(parser.parse_args())
    if not args.pop("force") and Path(args["output"]).exists():
        parser.error("Output exists. Use --force to replace it.")
    try:
        print(json.dumps(build(**args)))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
