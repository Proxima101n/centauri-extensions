# Centauri Extensions

Self-hosted [Aniyomi](https://github.com/aniyomiorg/aniyomi) extension repository by Proxima101n. Currently ships the **Anikoto** anime source, with in-app settings.

## Add the repository to Aniyomi

In Aniyomi: **Settings → Browse → Extension repos → Add repo**, and enter:

```
https://raw.githubusercontent.com/Proxima101n/centauri-extensions/repo/index.min.json
```

Then go to **Browse → Anime extensions** and install **Anikoto**.

Alternatively open this deeplink on your device:

```
aniyomi://add-repo?url=https://raw.githubusercontent.com/Proxima101n/centauri-extensions/repo/index.min.json
```

## Extension settings

Inside Aniyomi: **Settings → Browse → Anikoto** (or the gear icon next to the source):

| Setting | Description |
|---|---|
| Preferred Title Language | Show titles in romaji / English / native |
| Preferred Quality | Pick the preferred stream quality (`1080p`, `720p`, …) |
| Preferred Server | Pick the preferred hoster (Vidstream, HD, VidPlay, …) |
| Preferred Type | Sub / Dub preference |
| Score Display Position | Where the score appears in titles |
| Exclude Servers | Hide specific hosters |
| Exclude Types | Hide sub/dub/other types |

Settings are stored per source and applied automatically to every episode.

## Features

- Popular / Latest / Search browsing with filters (genre, status, year, season, type, …)
- Anime details, episode list, optional filler/skip info
- Multi-server video resolution (Sub/Dub, multiple quality variants)
- Mirror list with automatic domain fallback
- Auto-detects the live Anikoto/MegaPlay domain

## Release identity

- **Package name:** `com.centauri.anikoto` (custom `packageName` in `src/en/anikoto/build.gradle.kts`)
- **Displayed version:** `1.0` (custom `versionName`; the internal `code` still tracks upstream: theme `baseVersionCode` 13 + module `versionCode` 3 = 16)
- **Icon:** Anikoto favicon, generated into `src/en/anikoto/res/mipmap-*/ic_launcher.png`
- To ship an update: bump `versionCode` (internal update check) and `versionName` (what the app shows).

## Repository layout

```
src/en/anikoto            Extension entry point (package com.centauri.anikoto)
lib-multisrc/anikototheme Shared Anikoto scraper + settings
lib/megaplayextractor     MegaPlay stream resolver (encrypted payload)
lib/playlistutils         HLS/m3u8 helpers
core, extensions-lib      Aniyomi/Keiyoushi source API shims
compiler                  KSP source generator
scripts/publish.py        Builds the `repo` branch (index.min.json, repo.json, index.json, apk/, icon/)
.github/workflows         CI: build -> sign -> publish `repo` branch
```

## Building

The build needs the Android SDK, so it runs on GitHub Actions.

- Every push to `main` builds `:src:en:anikoto:assembleRelease`, signs it with the repository signing key, and force-pushes the result to the `repo` branch.
- Required repository secrets: `SIGNING_KEY` (base64 of `signingkey.jks`), `ALIAS`, `KEY_STORE_PASSWORD`, `KEY_PASSWORD`.
- Bump `versionCode` in `src/en/anikoto/build.gradle.kts` to ship an update (the effective version code is the theme's `baseVersionCode` + this number).

## Credits / license

Scraper, theme and build scaffolding adapted from [yuzono/anime-extensions](https://github.com/yuzono/anime-extensions) (Apache-2.0). See `LICENSE`.
