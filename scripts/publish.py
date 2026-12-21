#!/usr/bin/env python3
"""Build the `repo` branch from the freshly built extension APKs.

Produces both the classic Aniyomi extension repository layout and the newer
store layout used by AniZen / recent Aniyomi builds:

    index.min.json   - legacy extension catalogue (array of legacy entries)
    repo.json        - repo metadata + signing key fingerprint (+ index_v2)
    index.json       - modern extension store JSON (protocol-JSON shape)
    apk/<file>.apk   - the signed extensions
    icon/<pkg>.png   - extension icons
    icon/repo.png    - repository icon (assets/repo-icon.png)
    index.html       - human friendly listing
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
REPO_ICON_SRC = ROOT / "assets" / "repo-icon.png"
REPO_ICON_NAME = "repo.png"

REPO_NAME = os.environ.get("REPO_NAME", "Proxima101n/centauri-extensions")
REPO_TITLE = os.environ.get("REPO_TITLE", "Centauri Extensions")
REPO_SHORT = os.environ.get("REPO_SHORT", "Centauri")
WEBSITE = f"https://github.com/{REPO_NAME}"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO_NAME}/repo"

CONTENT_WARNING_NAMES = {
    0: "CONTENT_WARNING_UNSPECIFIED",
    1: "CONTENT_WARNING_SAFE",
    2: "CONTENT_WARNING_MIXED",
    3: "CONTENT_WARNING_NSFW",
}


def run(cmd: list[str], cwd: Path | None = None) -> str:
    print("+", " ".join(cmd))
    return subprocess.run(cmd, cwd=cwd, check=True, text=True, capture_output=True).stdout


def find_apk(module_dir: Path) -> Path:
    candidates = sorted((module_dir / "build" / "outputs" / "apk" / "release").glob("*.apk"))
    if not candidates:
        sys.exit(f"No release APK found for module {module_dir.relative_to(ROOT)}")
    return candidates[0]


def find_icon(module_dir: Path) -> Path:
    for density in ("xxxhdpi", "xxhdpi", "xhdpi", "hdpi", "mdpi"):
        icon = module_dir / "res" / f"mipmap-{density}" / "ic_launcher.png"
        if icon.exists():
            return icon
    sys.exit(f"No launcher icon found for module {module_dir.relative_to(ROOT)}")


def discover_extensions() -> list[dict]:
    extensions = []
    for info_file in sorted(SRC_DIR.glob("*/*/build/keiyoushi-source-info.json")):
        module_dir = info_file.parent.parent
        info = json.loads(info_file.read_text(encoding="utf-8"))
        apk = find_apk(module_dir)
        icon = find_icon(module_dir)
        extensions.append(
            {
                "module": f"{module_dir.parent.name}:{module_dir.name}",
                "info": info,
                "apk": apk,
                "icon": icon,
                "apk_name": apk.name.replace("-release.apk", ".apk"),
            }
        )
    if not extensions:
        sys.exit("No built extension metadata found under src/*/*/build/keiyoushi-source-info.json")
    return extensions


def signing_fingerprint() -> str:
    keystore = ROOT / "signingkey.jks"
    if not keystore.exists():
        sys.exit("signingkey.jks missing - cannot compute fingerprint")
    out = run(
        [
            "keytool",
            "-list",
            "-v",
            "-keystore",
            str(keystore),
            "-storepass",
            os.environ["KEY_STORE_PASSWORD"],
            "-alias",
            os.environ["ALIAS"],
        ]
    )
    match = re.search(r"SHA256:\s*([0-9A-Fa-f:]+)", out)
    if not match:
        sys.exit("Could not read SHA256 fingerprint from keytool output")
    return match.group(1).replace(":", "").lower()


def legacy_entry(info: dict, apk_name: str) -> dict:
    proto_warning = int(info.get("contentWarning") or 0)
    lang = info["sources"][0]["lang"] if info["sources"] else "en"
    return {
        "name": f"Aniyomi: {info['name']}",
        "pkg": info["packageName"],
        # Legacy apps prepend "<repo>/apk/" to this value, so keep it a bare filename.
        "apk": apk_name,
        "lang": lang,
        "code": info["versionCode"],
        "version": info["versionName"],
        # AniZen's legacy parser prefers extensionLib over parsing versionName.
        "extensionLib": info["extensionLib"],
        # Legacy contentWarning encoding: 0=unspecified/safe, 1=mixed, 2=nsfw.
        "contentWarning": max(0, proto_warning - 1),
        "nsfw": 1 if proto_warning > 1 else 0,
        "torrent": 1 if info.get("isTorrent") else 0,
        "sources": [
            {
                "name": source["name"],
                "lang": source["lang"],
                "id": str(source["id"]),
                "baseUrl": source["baseUrl"],
            }
            for source in info["sources"]
        ],
    }


def modern_extension(info: dict, apk_name: str) -> dict:
    package = info["packageName"]
    proto_warning = int(info.get("contentWarning") or 0)
    sources = []
    for source in info.get("sources", []):
        entry = {
            "id": source["id"],
            "name": source["name"],
            "language": source["lang"],
            "homeUrl": source["baseUrl"],
        }
        mirrors = source.get("mirrorUrls") or []
        if mirrors:
            entry["mirrorUrls"] = mirrors
        sources.append(entry)

    return {
        "name": info["name"],
        "packageName": package,
        "resources": {
            "apkUrl": f"{RAW_BASE}/apk/{apk_name}",
            "iconUrl": f"{RAW_BASE}/icon/{package}.png",
        },
        "extensionLib": info["extensionLib"],
        "versionCode": info["versionCode"],
        "versionName": info["versionName"],
        "contentWarning": CONTENT_WARNING_NAMES.get(
            proto_warning, "CONTENT_WARNING_UNSPECIFIED"
        ),
        "isTorrent": bool(info.get("isTorrent", False)),
        "sources": sources,
    }


def repo_meta_block(fingerprint: str, icon_url: str) -> dict:
    return {
        "name": REPO_TITLE,
        "shortName": REPO_SHORT,
        "website": WEBSITE,
        "signingKeyFingerprint": fingerprint,
        "icon": icon_url,
    }


def store_meta_block(fingerprint: str, icon_url: str) -> dict:
    """Embedded repo metadata for AniZen's parser.

    AniZen checks for a `meta` object before falling back to
    NetworkExtensionStore, which lets it pick up the repo icon and resolve
    baseUrl to the repo root. `signingKey` (not `signingKeyFingerprint`) is
    deliberate: official Aniyomi's NetworkLegacyAnimeExtensionRepo requires
    `signingKeyFingerprint`, so its probe fails and it falls through to
    NetworkAnimeExtensionStore (which ignores the extra `meta` key).
    """
    return {
        "name": REPO_TITLE,
        "shortName": REPO_SHORT,
        "website": WEBSITE,
        "signingKey": fingerprint,
        "icon": icon_url,
    }


def modern_store(extensions: list[dict], fingerprint: str, icon_url: str) -> dict:
    return {
        "name": REPO_TITLE,
        "badgeLabel": REPO_SHORT,
        "signingKey": fingerprint,
        "contact": {
            "website": WEBSITE,
            "discord": None,
        },
        "extensionList": {"extensions": extensions},
        "extensionListUrl": None,
        "meta": store_meta_block(fingerprint, icon_url),
    }


def main() -> None:
    modules = discover_extensions()
    fingerprint = signing_fingerprint()
    if not REPO_ICON_SRC.exists():
        sys.exit(f"Repository icon missing: {REPO_ICON_SRC.relative_to(ROOT)}")
    icon_url = f"{RAW_BASE}/icon/{REPO_ICON_NAME}"

    staging = Path(tempfile.mkdtemp(prefix="repo-branch-"))
    (staging / "apk").mkdir(parents=True)
    (staging / "icon").mkdir(parents=True)
    shutil.copy2(REPO_ICON_SRC, staging / "icon" / REPO_ICON_NAME)

    index = []
    modern_extensions = []
    html_links = []
    for entry in modules:
        info = entry["info"]
        apk_name = entry["apk_name"]
        shutil.copy2(entry["apk"], staging / "apk" / apk_name)
        shutil.copy2(entry["icon"], staging / "icon" / f"{info['packageName']}.png")
        index.append(legacy_entry(info, apk_name))
        modern_extensions.append(modern_extension(info, apk_name))
        html_links.append(f'<a href="apk/{apk_name}">Aniyomi: {info["name"]}</a>')

    (staging / "index.min.json").write_text(
        json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )

    store = modern_store(modern_extensions, fingerprint, icon_url)
    (staging / "index.json").write_text(
        json.dumps(store, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    repo_meta = {
        "index_v2": f"{RAW_BASE}/index.json",
        "meta": repo_meta_block(fingerprint, icon_url),
    }
    (staging / "repo.json").write_text(json.dumps(repo_meta, indent=2) + "\n", encoding="utf-8")

    (staging / "index.html").write_text(
        "<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>apks</title></head>\n<body><pre>\n"
        + "\n".join(html_links)
        + "\n</pre></body></html>\n",
        encoding="utf-8",
    )

    print(
        json.dumps(
            {
                "extensions": [
                    {
                        "module": entry["module"],
                        "apk": entry["apk_name"],
                        "package": entry["info"]["packageName"],
                        "version": entry["info"]["versionName"],
                        "code": entry["info"]["versionCode"],
                    }
                    for entry in modules
                ],
                "fingerprint": fingerprint,
                "repo_icon": icon_url,
                "legacy_index": index,
            },
            indent=2,
        )
    )

    git = ["git", "-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com"]
    run(["git", "init", "-q", "-b", "repo"], cwd=staging)
    run(["git", "add", "-A"], cwd=staging)
    summary = ", ".join(
        f"{entry['info']['name']} v{entry['info']['versionName']} ({entry['info']['versionCode']})"
        for entry in modules
    )
    run([*git, "commit", "-q", "-m", f"Publish {summary}"], cwd=staging)

    token = os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("GH_TOKEN is not set")
    remote = f"https://x-access-token:{token}@github.com/{REPO_NAME}.git"
    run(["git", "push", "-f", remote, "repo:repo"], cwd=staging)
    print("Published to repo branch of", REPO_NAME)


if __name__ == "__main__":
    main()
