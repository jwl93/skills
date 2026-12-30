#!/usr/bin/env python3
"""Sync skill metadata from SKILL.md and build dist/<id>.zip.

Usage: python3 scripts/build.py [--check]

Reads catalog.json, refreshes each entry's version/requires/dependsOn from
skills/<id>/SKILL.md, and writes dist/<id>.zip (flat archive: SKILL.md at the
root, ready for ~/.agents/skills/<id>/). With --check it validates only and
exits non-zero when catalog.json or dist/ is stale.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog.json"
SKILLS_DIR = ROOT / "skills"
DIST_DIR = ROOT / "dist"
FIXED_ZIP_TIME = (2026, 1, 1, 0, 0, 0)


def parse_frontmatter(text: str) -> dict:
    match = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not match:
        return {}
    lines = match.group(1).splitlines()
    data: dict[str, str] = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", lines[i])
        if not m:
            i += 1
            continue
        key, value = m.group(1), m.group(2).strip()
        if value in (">", "|", ">-", "|-"):
            style = value[0]
            block: list[str] = []
            i += 1
            while i < len(lines) and (lines[i].startswith(" ") or lines[i].startswith("\t")):
                block.append(lines[i].strip())
                i += 1
            data[key] = " ".join(x for x in block if x) if style == ">" else "\n".join(block)
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
            if m.group(2).strip().startswith('"'):
                value = value.replace('\\"', '"').replace("\\\\", "\\")
        data[key] = value
        i += 1
    return data


def parse_list(frontmatter_text: str, key: str) -> list[str]:
    m = re.search(rf"{key}:\s*\[(.*?)\]", frontmatter_text, re.S)
    if not m:
        return []
    return [item.strip().strip("\"'") for item in m.group(1).split(",") if item.strip()]


def skill_meta(skill_id: str) -> tuple[dict, str | None]:
    path = SKILLS_DIR / skill_id / "SKILL.md"
    if not path.is_file():
        return {}, f"missing {path.relative_to(ROOT)}"
    text = path.read_text(encoding="utf-8")
    fm = parse_frontmatter(text)
    fm_all = text.split("---", 2)[1] if text.startswith("---") and text.count("---") >= 2 else ""
    bins = parse_list(fm_all, "bins")
    skill_deps = parse_list(fm_all, "skills")
    return {
        "description": fm.get("description", ""),
        "version": fm.get("version", ""),
        "bins": bins,
        "skillDeps": skill_deps,
        "usesShared": "../lark-shared/SKILL.md" in text,
    }, None


def build_zip(skill_id: str, dest: Path) -> None:
    src = SKILLS_DIR / skill_id
    files = sorted(
        p for p in src.rglob("*") if p.is_file() and p.name not in (".DS_Store",)
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            rel = path.relative_to(src).as_posix()
            info = zipfile.ZipInfo(rel, FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if path.suffix == ".sh" else 0o644) << 16
            zf.writestr(info, path.read_bytes())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="validate only, do not write")
    args = parser.parse_args()

    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    entries = catalog.get("skills", [])
    ids = {e["id"] for e in entries}
    disk_ids = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir()}
    warnings: list[str] = []
    for extra in sorted(disk_ids - ids):
        warnings.append(f"skills/{extra} is not listed in catalog.json")
    for missing in sorted(ids - disk_ids):
        warnings.append(f"catalog.json lists {missing} but skills/{missing} is missing")

    changed = False
    for entry in entries:
        sid = entry["id"]
        meta, err = skill_meta(sid)
        if err:
            warnings.append(err)
            continue
        version = meta["version"]
        if version and entry.get("version") != version:
            entry["version"] = version
            changed = True
        requires: dict[str, list[str]] = {}
        if meta["bins"]:
            requires["bins"] = meta["bins"]
        if meta["skillDeps"]:
            requires["skills"] = meta["skillDeps"]
        if requires and entry.get("requires") != requires:
            entry["requires"] = requires
            changed = True
        deps = list(entry.get("dependsOn") or [])
        for dep in meta["skillDeps"]:
            if dep not in deps:
                deps.append(dep)
        if sid != "lark-shared" and meta["usesShared"] and "lark-shared" not in deps:
            deps.append("lark-shared")
        if deps != (entry.get("dependsOn") or []):
            entry["dependsOn"] = deps
            changed = True
        for dep in deps:
            if dep not in ids:
                warnings.append(f"{sid} depends on {dep}, which is not in catalog.json")

    if args.check:
        for sid in sorted(ids & disk_ids):
            zip_path = DIST_DIR / f"{sid}.zip"
            if not zip_path.is_file():
                warnings.append(f"missing dist/{sid}.zip")
        for w in warnings:
            print(f"warning: {w}", file=sys.stderr)
        if changed:
            print("catalog.json is stale; run python3 scripts/build.py", file=sys.stderr)
            return 1
        stale = [w for w in warnings if w.startswith("missing dist/")]
        return 1 if stale else 0

    today = dt.date.today().isoformat()
    if changed or catalog.get("updatedAt") != today:
        catalog["updatedAt"] = today
    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    DIST_DIR.mkdir(exist_ok=True)
    built: set[str] = set()
    for sid in sorted(ids & disk_ids):
        build_zip(sid, DIST_DIR / f"{sid}.zip")
        built.add(f"{sid}.zip")
    for old in DIST_DIR.glob("*.zip"):
        if old.name not in built:
            old.unlink()

    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    print(f"catalog: {len(entries)} skills, dist: {len(built)} zips, updatedAt: {catalog['updatedAt']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
