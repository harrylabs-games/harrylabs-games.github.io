# harrylabs-games.github.io

Public site for **HarryLabs Games** (GitHub Pages, custom domain [harrylabsgames.com](https://harrylabsgames.com)).

The home page presents the studio and its games. Legal documents, `app-ads.txt` and the custom-domain `CNAME` stay at the same URLs used by Google Play and AdMob.

| Path | Role |
|---|---|
| `/`, `/es.html`, `/pt-br.html`, `/de.html` | Studio home (English, Spanish, Portuguese, German) |
| `/tubiluz/`, `/gumbloc/`, `/arenaaces/`, `/wallmere/` (and `es.html`, `pt-br.html`, `de.html`) | Game pages with one feature image and legal links |
| `/tubiluz/privacy/` (+ `es.html`, `pt-br.html`, `de.html`) | Tubiluz privacy policy (Play Console and in-app link) |
| `/tubiluz/terms/` (+ `es.html`, `pt-br.html`, `de.html`) | Tubiluz terms of use |
| `/gumbloc/privacy/`, `/gumbloc/terms/` (same 4 languages) | Gumbloc legal pages |
| `/arenaaces/privacy/`, `/arenaaces/terms/` (same 4 languages) | Arena Aces legal pages |
| `/wallmere/privacy/`, `/wallmere/terms/` (same 4 languages) | Wallmere legal pages |
| `/app-ads.txt` | Required by AdMob at the domain root |
| `/404.html`, `/robots.txt`, `/CNAME` | Housekeeping and custom domain |

The site is static: no trackers, no cookies, no third-party scripts. Fonts (Outfit, SIL Open Font License 1.1) and the official Google Play badges are self-hosted. The Wallmere feature image and icon on this site are composited from the official Wallmere app icon (the in-game castle art); they are not generative-AI assets.

> ⚠️ The privacy policy and terms of use are **templates, not legal advice**. Have them reviewed by a lawyer before relying on them. Each legal page shows a small “template notice” box (`<div class="template-note">`); delete it after review.

## Publish

Wallmere pages (`/wallmere/`, `/wallmere/privacy/`, `/wallmere/terms/`) were added to match the current Arena Aces chrome; legal body sources live in `/workspace/wallmere-legal-site/site_src/` (and a copy may be kept next to `site_src_arenaaces`). The older `/workspace/gumbloc-store/tools/build_site.py` still describes the pre-redesign site and must not be run over this repo until it is updated. Push to `main` only after review.

1. Repo → Settings → Pages → Source: *Deploy from a branch*, branch `main`, folder `/ (root)`. Enable *Enforce HTTPS*.
2. Check: `https://harrylabsgames.com/`, `/tubiluz/privacy/`, `/gumbloc/privacy/`, `/arenaaces/privacy/`, `/wallmere/privacy/` and `/app-ads.txt`.

## URLs for Play Console

| Field | URL |
|---|---|
| Privacy policy (Tubiluz) | https://harrylabsgames.com/tubiluz/privacy/ |
| Privacy policy (Gumbloc) | https://harrylabsgames.com/gumbloc/privacy/ |
| Privacy policy (Arena Aces) | https://harrylabsgames.com/arenaaces/privacy/ |
| Privacy policy (Wallmere) | https://harrylabsgames.com/wallmere/privacy/ |
| Website (Store listing contact details) | https://harrylabsgames.com |
| app-ads.txt (crawled by AdMob) | https://harrylabsgames.com/app-ads.txt |

`app-ads.txt` contains the AdMob line for publisher pub-4713647065181532 and **must stay at the domain root**, byte-identical unless the publisher line itself changes.
