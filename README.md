# Centauri Extensions

Self-hosted [Aniyomi](https://github.com/aniyomiorg/aniyomi) extension repository by Proxima101n. Currently ships the **Anikoto**, **Gotaku**, and **Re:ANIME** anime sources, with in-app settings.

## Add the repository to Aniyomi

In Aniyomi: **Settings → Browse → Extension repos → Add repo**, and enter:

```
https://raw.githubusercontent.com/Proxima101n/centauri-extensions/repo/index.min.json
```

Then go to **Browse → Anime extensions** and install **Anikoto**, **Gotaku**, or **Re:ANIME**.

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

Inside Aniyomi: **Settings → Browse → Gotaku** (or the gear icon next to the source):

| Setting | Description |
|---|---|
| Preferred Type For Latest | Sub / Dub / other preference for the Latest feed |
| Preferred Title Language | Show titles in romaji / English / native |
| Preferred Quality | Pick the preferred stream quality |
| Preferred Server | Pick the preferred hoster |
| Preferred Audio Type | Sub / Dub preference |
| Exclude Audio Types | Hide specific audio types |
| Use Download Servers | Prefer download servers when available |
| Hide NSFW Entries | Hide NSFW entries from listings |

Inside Aniyomi: **Settings → Browse → Re:ANIME** (or the gear icon next to the source):

| Setting | Description |
|---|---|
| Preferred Title Language | Show titles in romaji / English / native |
| Preferred Type For Latest | All / Sub / Dub preference for the Latest feed |
| Preferred Quality | Pick the preferred stream quality (`1080p`, `720p`, `480p`, `360p`) |
| Preferred Server | Preferred hoster (`HD-1`, `HD-2`, `H-SUB`, download variants) |
| Exclude Servers | Hide specific hosters |
| Preferred Audio Type | Sub / Dub preference |
| Exclude Audio Types | Hide specific audio types |
| Include Direct Downloads | Also list direct-download servers |

## Features

- Popular / Latest / Search browsing with filters (genre, status, year, season, type, …)
- Anime details, episode list, optional filler/skip info
- Multi-server video resolution (Sub/Dub, multiple quality variants)
- Mirror list with automatic domain fallback
- Auto-detects the live Anikoto/MegaPlay domain

## Release identity

- **Anikoto:** package `com.centauri.anikoto`, displayed version `1.0`, internal code 16 (theme `baseVersionCode` 13 + module `versionCode` 3), Anikoto favicon icons in `src/en/anikoto/res/mipmap-*/ic_launcher.png`.
- **Gotaku:** package `com.centauri.gotaku`, displayed version `1.0`, internal code 13, Gotaku icons in `src/en/gotaku/res/mipmap-*/ic_launcher.png`.
- **Re:ANIME:** package `com.centauri.reanime`, displayed version `1.0`, internal code 22, Re:ANIME icons in `src/en/reanime/res/mipmap-*/ic_launcher.png`. Official domain mirrors come from https://reindex.to/.
- **Repository icon:** `assets/repo-icon.png` (512×512), published as `icon/repo.png`, and advertised through `meta.icon` in `repo.json` and `index.json`. AniZen shows it in the extension repos list after a repo refresh.
- Custom `packageName`/`versionName` live in each module's `src/en/<module>/build.gradle.kts`.
- To ship an update: bump `versionCode` (internal update check) and `versionName` (what the app shows).

## Repository layout

```
src/en/anikoto            Anikoto extension (package com.centauri.anikoto)
src/en/gotaku             Gotaku extension (package com.centauri.gotaku)
src/en/reanime            Re:ANIME extension (package com.centauri.reanime)
lib-multisrc/anikototheme Shared Anikoto scraper + settings
lib/megaplayextractor     MegaPlay stream resolver (encrypted payload)
lib/playlistutils         HLS/m3u8 helpers
core, extensions-lib      Aniyomi/Keiyoushi source API shims
compiler                  KSP source generator
assets/repo-icon.png      Repository icon (published as icon/repo.png)
scripts/publish.py        Builds the `repo` branch (index.min.json, repo.json, index.json, apk/, icon/)
.github/workflows         CI: build -> sign -> publish `repo` branch
```

## Building

The build needs the Android SDK, so it runs on GitHub Actions.

- Every push to `main` builds `:src:en:anikoto:assembleRelease`, `:src:en:gotaku:assembleRelease`, and `:src:en:reanime:assembleRelease`, signs them with the repository signing key, and force-pushes the result to the `repo` branch.
- Required repository secrets: `SIGNING_KEY` (base64 of `signingkey.jks`), `ALIAS`, `KEY_STORE_PASSWORD`, `KEY_PASSWORD`.
- Bump `versionCode` in the module's `build.gradle.kts` to ship an update (for Anikoto the effective version code is the theme's `baseVersionCode` + this number; Gotaku uses the module value directly).

## Credits / license

Scraper, theme and build scaffolding adapted from [yuzono/anime-extensions](https://github.com/yuzono/anime-extensions) (Apache-2.0). See `LICENSE`.
