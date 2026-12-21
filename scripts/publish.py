#!/usr/bin/env python3
"""Build the `repo` branch from the freshly built Anikoto APK.

Produces the classic Aniyomi extension repository layout:

    index.min.json   - extension catalogue (array of legacy entries)
    repo.json        - repo metadata + signing key fingerprint
    apk/<file>.apk   - the signed extension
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
MODULE_DIR = ROOT / "src" / "en" / "anikoto"

REPO_NAME = os.environ.get("REPO_NAME", "Proxima101n/centauri-extensions")
REPO_TITLE = os.environ.get("REPO_TITLE", "Centauri Extensions")
REPO_SHORT = os.environ.get("REPO_SHORT", "Centauri")
WEBSITE = f"https://github.com/{REPO_NAME}"


def run(cmd: list[str], cwd: Path | None = None) -> str:
    print("+", " ".join(cmd))
    return subprocess.run(cmd, cwd=cwd, check=True, text=True, capture_output=True).stdout


def find_apk() -> Path:
    candidates = sorted((MODULE_DIR / "build" / "outputs" / "apk" / "release").glob("*.apk"))
    if not candidates:
        sys.exit("No release APK found under build/outputs/apk/release")
    return candidates[0]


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
    return {
        "name": f"Aniyomi: {info['name']}",
        "pkg": info["packageName"],
        "apk": f"apk/{apk_name}",
        "lang": info["sources"][0]["lang"] if info["sources"] else "en",
        "code": info["versionCode"],
        "version": info["versionName"],
        "nsfw": 1 if info["contentWarning"] > 1 else 0,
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


def main() -> None:
    info = json.loads((MODULE_DIR / "build" / "keiyoushi-source-info.json").read_text(encoding="utf-8"))
    apk = find_apk()
    apk_name = apk.name.replace("-release.apk", ".apk")
    fingerprint = signing_fingerprint()

    staging = Path(tempfile.mkdtemp(prefix="repo-branch-"))
    (staging / "apk").mkdir(parents=True)
    shutil.copy2(apk, staging / "apk" / apk_name)

    index = [legacy_entry(info, apk_name)]
    (staging / "index.min.json").write_text(
        json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )

    repo_meta = {
        "meta": {
            "name": REPO_TITLE,
            "shortName": REPO_SHORT,
            "website": WEBSITE,
            "signingKeyFingerprint": fingerprint,
        }
    }
    (staging / "repo.json").write_text(json.dumps(repo_meta, indent=2) + "\n", encoding="utf-8")

    (staging / "index.html").write_text(
        "<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>apks</title></head>\n<body><pre>\n"
        f'<a href="apk/{apk_name}">Aniyomi: {info["name"]}</a>\n'
        "</pre></body></html>\n",
        encoding="utf-8",
    )

    print(json.dumps({"apk": apk_name, "fingerprint": fingerprint, "index": index}, indent=2))

    git = ["git", "-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com"]
    run(["git", "init", "-q", "-b", "repo"], cwd=staging)
    run(["git", "add", "-A"], cwd=staging)
    run([*git, "commit", "-q", "-m", f"Publish {info['name']} v{info['versionName']} ({info['versionCode']})"], cwd=staging)

    token = os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("GH_TOKEN is not set")
    remote = f"https://x-access-token:{token}@github.com/{REPO_NAME}.git"
    run(["git", "push", "-f", remote, "repo:repo"], cwd=staging)
    print("Published to repo branch of", REPO_NAME)


if __name__ == "__main__":
    main()
