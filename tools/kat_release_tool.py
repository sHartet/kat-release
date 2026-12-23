#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KAT release folder maintenance.

Scans Release/theme and Release/custom theme for .kat-theme.zip packages, validates
them with the kat-theme-maker validator, extracts preview.png into previews/, and
writes index.json. Also writes Release/update.json for the newest KAT APK.

Never touches "theme - 待审核" or "custom theme - 待审核".
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
OWNER = "mumumumumumumu"
REPO = "kat-release"
RELEASES_BASE = f"https://gitee.com/{OWNER}/{REPO}/releases/download"
SKILL_KIT = Path.home() / ".dsh" / "skills" / "kat-theme-maker" / "scripts" / "kat_theme_kit.py"
AAPT_CANDIDATES = [
    Path(r"C:\andtools\build-tools\android-14\aapt.exe"),
    Path(r"C:\Android\sdk\build-tools\34.0.0\aapt.exe"),
]


def load_kit():
    if not SKILL_KIT.is_file():
        raise SystemExit(f"未找到主题校验器: {SKILL_KIT}")
    spec = importlib.util.spec_from_file_location("kat_theme_kit", SKILL_KIT)
    kit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kit)
    return kit


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def release_url(tag: str, filename: str) -> str:
    """Gitee Release attachment URL (raw blocks large files behind login)."""
    return f"{RELEASES_BASE}/{quote(tag)}/{quote(filename)}"


def build_catalog(folder: Path, label: str) -> dict:
    kit = load_kit()
    folder.mkdir(parents=True, exist_ok=True)
    previews = folder / "previews"
    if previews.exists():
        shutil.rmtree(previews)
    previews.mkdir(parents=True, exist_ok=True)
    themes = []
    asset_map = {}
    map_path = folder / "asset_urls.json"
    if map_path.is_file():
        asset_map = json.loads(map_path.read_text(encoding="utf-8"))
    for zpath in sorted(folder.glob("*.zip"), key=lambda p: p.name.lower()):
        try:
            files, kind = kit.read_files(zpath)
            spec = kit.load_spec(files)
            errors, warnings = kit.validate_all(spec, files, require_preview=True)
            if errors:
                print(f"[{label}] REJECT {zpath.name}: errors={len(errors)}")
                for e in errors[:8]:
                    print("    ERROR", e)
                continue
            tid = spec["id"]
            prev_bytes = files.get("preview.png")
            prev_name = ""
            if prev_bytes:
                prev_name = f"previews/{tid}.png"
                (folder / prev_name).write_bytes(prev_bytes)
            entry = {
                "id": tid,
                "name": spec["name"],
                "author": spec.get("author", ""),
                "file": zpath.name,
                "size": zpath.stat().st_size,
                "sha256": sha256_file(zpath),
            }
            if prev_name:
                entry["preview"] = prev_name
            # Large zip attachments must be served from Gitee Releases.
            # Future maintainers put {filename: full release URL} in asset_urls.json.
            if zpath.name in asset_map:
                entry["url"] = asset_map[zpath.name]
            themes.append(entry)
            print(f"[{label}] OK {tid} {zpath.name} ({len(spec.get('elements', []))} elements, warnings={len(warnings)})")
        except Exception as e:
            print(f"[{label}] REJECT {zpath.name}: {e}")
    obj = {
        "schema": "kat-theme-index/1",
        "category": label,
        "generatedAt": utc_now(),
        "themes": themes,
    }
    (folder / "index.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[{label}] index.json written ({len(themes)} themes)")
    return obj


def find_aapt() -> str | None:
    for p in AAPT_CANDIDATES:
        if p.is_file():
            return str(p)
    for name in ("aapt", "aapt.exe"):
        p = shutil.which(name)
        if p:
            return p
    return None


def apk_info(apk: Path) -> tuple[str, int]:
    aapt = find_aapt()
    if aapt:
        txt = subprocess.check_output([aapt, "dump", "badging", str(apk)], text=True, errors="replace")
        m = re.search(r"versionCode='(\d+)' versionName='([^']+)'", txt)
        if m:
            return m.group(2), int(m.group(1))
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", apk.name)
    if m:
        return m.group(1) + "." + m.group(2) + "." + m.group(3), int(m.group(1) + m.group(2) + m.group(3))
    raise SystemExit("无法从 APK/aapt 读取 versionName/versionCode")


def build_update(release: Path) -> None:
    apks = sorted(release.glob("HikariCluster-*.apk"))
    if not apks:
        raise SystemExit("Release 里没有 HikariCluster-*.apk")
    apk = apks[0]
    for a in apks[1:]:
        if a.stat().st_mtime > apk.stat().st_mtime:
            apk = a
    version_name, version_code = apk_info(apk)
    notes_path = release / "release-notes.txt"
    notes = notes_path.read_text(encoding="utf-8").strip() if notes_path.is_file() else ""
    obj = {
        "schema": "kat-update/1",
        "versionCode": version_code,
        "versionName": version_name,
        "file": apk.name,
        "size": apk.stat().st_size,
        "sha256": sha256_file(apk),
        "tag": "v" + version_name,
        "url": release_url("v" + version_name, apk.name),
        "notes": notes,
        "publishedAt": utc_now(),
    }
    (release / "update.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[update] {version_name} ({version_code}) {apk.name} {apk.stat().st_size}B")
    print(f"[update] sha256={obj['sha256']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["theme", "custom", "update", "all"])
    args = ap.parse_args()
    if args.what in ("theme", "all"):
        build_catalog(ROOT / "Release" / "theme", "builtin-online")
    if args.what in ("custom", "all"):
        build_catalog(ROOT / "Release" / "custom theme", "custom-online")
    if args.what in ("update", "all"):
        build_update(ROOT / "Release")


if __name__ == "__main__":
    main()
