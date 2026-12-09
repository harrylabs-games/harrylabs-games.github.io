#!/usr/bin/env python3
"""Static-site generator for the HarryLabs Games public site (stdlib only).

Sources live in `_src/`:
  site.json                      studio-wide data: base URL, contact, language list, game order
  i18n/<lang>.json               UI strings per language
  games/<slug>/game.json         one game: name, package, status, Play URL, images, taglines
  games/<slug>/legal/<kind>.<lang>.frag   legal page bodies (kind = privacy | terms), verbatim
  templates/*.tpl               page layout and partials ({{name}} placeholders)

Usage:
  python3 tools/build_site.py            regenerate every page in place
  python3 tools/build_site.py --check    exit 1 if a committed page differs from what would be generated
  python3 tools/build_site.py --new-game SLUG "Display Name" [PACKAGE]   scaffold a new game

No secrets belong in `_src/`: it is published as plain static files (the site has no Jekyll).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_src"
LEGAL_KINDS = ("privacy", "terms")


# ---------------------------------------------------------------- loading
def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


_tpl_cache = {}


def template(name):
    if name not in _tpl_cache:
        text = (SRC / "templates" / f"{name}.tpl").read_text(encoding="utf-8")
        _tpl_cache[name] = text[:-1] if text.endswith("\n") else text  # drop one final newline
    return _tpl_cache[name]


def render(tpl, /, **ctx):
    def sub(m):
        key = m.group(1)
        if key not in ctx:
            raise KeyError(f"template {tpl}: missing value for {{{{{key}}}}}")
        return str(ctx[key])

    return re.sub(r"\{\{(\w+)\}\}", sub, template(tpl))


class Site:
    def __init__(self):
        self.cfg = load_json(SRC / "site.json")
        self.langs = self.cfg["langs"]
        self.lang_by_code = {l["code"]: l for l in self.langs}
        self.i18n = {l["code"]: load_json(SRC / "i18n" / f"{l['code']}.json") for l in self.langs}
        self.games = []
        for slug in self.cfg["games"]:
            g = load_json(SRC / "games" / slug / "game.json")
            assert g["slug"] == slug, f"{slug}: slug mismatch in game.json"
            assert g["status"] in ("available", "coming-soon"), f"{slug}: bad status {g['status']!r}"
            if g["status"] == "available":
                assert g.get("play_url"), f"{slug}: available games need play_url"
            for l in self.langs:
                tag = g["tagline"].get(l["code"])
                assert tag and tag != "TODO", f"{slug}: missing tagline for {l['code']}"
            self.games.append(g)

    # -------- helpers
    def games_list(self, lang):
        names = [g["name"] for g in self.games]
        return ", ".join(names[:-1]) + f" {self.i18n[lang]['and']} " + names[-1]

    def home_description(self, lang):
        return self.i18n[lang]["home_desc"].replace("{games}", self.games_list(lang))

    def lang_file(self, code):
        return self.lang_by_code[code]["file"]

    def url(self, path, lang):
        """Public URL of a page; path is a directory ('' or 'tubiluz/privacy/') or a file."""
        f = self.lang_file(lang)
        if lang == "en":
            return f"{self.cfg['base_url']}/{path}"
        return f"{self.cfg['base_url']}/{path}{f}"

    # -------- shared partials
    def nav_links(self, prefix, lang):
        f = self.lang_file(lang)
        return " ".join(f'<a href="{prefix}{g["slug"]}/{f}">{g["name"]}</a>' for g in self.games)

    def lang_switch(self, base, lang):
        out = []
        for l in self.langs:
            if l["code"] == lang:
                out.append(f'<span aria-current="true" title="{l["name"]}">{l["short"]}</span>')
            else:
                out.append(
                    f'<a href="{base}{l["file"]}" hreflang="{l["hreflang"]}" lang="{l["hreflang"]}" '
                    f'title="{l["name"]}">{l["short"]}</a>'
                )
        return "".join(out)

    def alternates(self, path, lang, x_default, canonical):
        out = []
        for l in self.langs:
            out.append(f'<link rel="alternate" hreflang="{l["hreflang"]}" href="{self.url(path, l["code"])}">\n')
        if x_default:
            out.append(f'<link rel="alternate" hreflang="x-default" href="{self.url(path, "en")}">\n')
        if canonical:
            out.append(f'<link rel="canonical" href="{self.url(path, lang)}">\n')
        return "".join(out)

    def badge(self, g, prefix, lang):
        if g["status"] != "available":
            return ""
        i = self.i18n[lang]
        return render("badge", play_url=g["play_url"], play_hl=i["play_hl"], prefix=prefix, lang=lang,
                      badge_alt=i["badge_alt"])

    def status(self, g, lang):
        i = self.i18n[lang]
        if g["status"] == "available":
            return "status", i["status_available"]
        return "status soon", i["status_soon"]

    def game_legal_line(self, g, prefix, lang):
        i = self.i18n[lang]
        f = self.lang_file(lang)
        return (f'<p><a href="{prefix}{g["slug"]}/privacy/{f}">{g["name"]}: {i["privacy"]}</a> · '
                f'<a href="{prefix}{g["slug"]}/terms/{f}">{i["terms"]}</a></p>\n')

    def page(self, lang, *, title, description, prefix, body_class, main, head_extra, footer_extra,
             home_prefix=None, switch_base):
        i = self.i18n[lang]
        l = self.lang_by_code[lang]
        cfg = self.cfg
        footer = render("footer", year=cfg["year"], site_name=cfg["name"], contact_label=i["contact"],
                        email=cfg["email"], footer_extra=footer_extra)
        header = render("header", prefix=prefix, home_file=l["file"], site_name=cfg["name"],
                        nav_links=self.nav_links(prefix, lang), lang_switch=self.lang_switch(switch_base, lang))
        return render("layout", html_lang=l["html_lang"], title=title, description=description,
                      theme_color=cfg["theme_color"], base_url=cfg["base_url"], og_image=cfg["og_image"],
                      site_name=cfg["name"], prefix=prefix, head_extra=head_extra, body_class=body_class,
                      skip=i["skip"], header=header, main=main, footer=footer) + "\n"

    def jsonld(self):
        return render("jsonld", site_name=self.cfg["name"], base_url=self.cfg["base_url"], email=self.cfg["email"])

    # -------- page builders: each returns {relative_output_path: html}
    def build_home(self, lang):
        i, cfg = self.i18n[lang], self.cfg
        f = self.lang_file(lang)
        cards = []
        for g in self.games:
            cls, status = self.status(g, lang)
            w, h = g["feature_size"]
            cards.append(render(
                "home_card", hub_href=f"{g['slug']}/{f}", prefix="", feature=g["feature"], feature_w=w,
                feature_h=h, icon=g["icon"], name=g["name"], status_class=cls, status=status,
                tagline=g["tagline"][lang], badge=self.badge(g, "", lang),
                privacy_href=f"{g['slug']}/privacy/{f}", privacy_label=i["privacy"],
                terms_href=f"{g['slug']}/terms/{f}", terms_label=i["terms"]))
        main = render("home", prefix="", site_name=cfg["name"], tagline=i["tagline"], about=i["about"],
                      games_title=i["games_title"], cards="\n\n".join(cards))
        desc = self.home_description(lang)
        head = self.alternates("", lang, True, True) + self.jsonld() + "\n"
        extra = f'<p class="play-attr">{i["play_attr"]}</p>'
        html = self.page(lang, title=cfg["name"], description=desc, prefix="", body_class="home", main=main,
                         head_extra=head, footer_extra=extra, switch_base="")
        return {f: html}

    def build_404(self):
        cfg = self.cfg
        main = render("404", prefix="/", site_name=cfg["name"])
        head = self.jsonld() + "\n"
        html = self.page("en", title=f"404 – {cfg['name']}", description="Page not found.", prefix="/",
                         body_class="home", main=main, head_extra=head, footer_extra="", switch_base="/")
        return {"404.html": html}

    def build_hub(self, g, lang):
        i, cfg = self.i18n[lang], self.cfg
        prefix = "../"
        cls, status = self.status(g, lang)
        w, h = g["feature_size"]
        links = []
        for l in self.langs:
            li = self.i18n[l["code"]]
            links.append(
                f'<li lang="{l["hreflang"]}"><span class="lname">{l["name"]}</span> '
                f'<a href="privacy/{l["file"]}">{li["privacy"]}</a> · <a href="terms/{l["file"]}">{li["terms"]}</a></li>')
        main = render("hub", prefix=prefix, icon=g["icon"], name=g["name"], status_class=cls, status=status,
                      tagline=g["tagline"][lang], badge=self.badge(g, prefix, lang), feature=g["feature"],
                      feature_w=w, feature_h=h, hub_title=i["hub_title"], legal_links="".join(links))
        title = f"{g['name']} – {cfg['name']}"
        desc = f"{g['name']}: {g['tagline'][lang]}"
        head = self.alternates(f"{g['slug']}/", lang, True, True)
        extra = self.game_legal_line(g, prefix, lang)
        if g["status"] == "available":  # Google Play badge shown -> Google trademark line
            extra += f'<p class="play-attr">{i["play_attr"]}</p>'
        html = self.page(lang, title=title, description=desc, prefix=prefix, body_class="game-hub", main=main,
                         head_extra=head, footer_extra=extra, switch_base=f"{prefix}{g['slug']}/")
        return {f"{g['slug']}/{self.lang_file(lang)}": html}

    def build_legal(self, g, kind, lang):
        i, cfg = self.i18n[lang], self.cfg
        prefix = "../../"
        f = self.lang_file(lang)
        frag_path = SRC / "games" / g["slug"] / "legal" / f"{kind}.{lang}.frag"
        if not frag_path.exists():
            sys.exit(f"missing legal fragment: {frag_path.relative_to(ROOT)}")
        body = frag_path.read_text(encoding="utf-8")
        other = "terms" if kind == "privacy" else "privacy"
        langs_line = " · ".join(
            f"<strong>{l['name']}</strong>" if l["code"] == lang
            else f'<a href="{l["file"]}" hreflang="{l["legal_hreflang"]}">{l["name"]}</a>' for l in self.langs)
        main = render("legal", langs_line=langs_line, template_note=i["template_note"], legal_body=body,
                      other_kind=other, file=f, other_label=i[other], name=g["name"])
        heading = f"{g['name']} – {i[kind]}"
        head = self.alternates(f"{g['slug']}/{kind}/", lang, False, False)
        extra = self.game_legal_line(g, prefix, lang)
        html = self.page(lang, title=f"{heading} – {cfg['name']}", description=heading, prefix=prefix,
                         body_class="legal", main=main, head_extra=head, footer_extra=extra, switch_base="")
        return {f"{g['slug']}/{kind}/{f}": html}

    def build_all(self):
        pages = {}
        for l in self.langs:
            pages.update(self.build_home(l["code"]))
        pages.update(self.build_404())
        for g in self.games:
            for l in self.langs:
                pages.update(self.build_hub(g, l["code"]))
                for kind in LEGAL_KINDS:
                    pages.update(self.build_legal(g, kind, l["code"]))
        return pages


# ---------------------------------------------------------------- commands
def stray_pages(pages):
    """Hand-made HTML files outside _src/ that the generator does not own."""
    skip = {"_src", ".git", "assets", "tools"}
    found = []
    for p in ROOT.rglob("*.html"):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in skip:
            continue
        if rel.as_posix() not in pages:
            found.append(rel.as_posix())
    return sorted(found)


def cmd_build(check):
    pages = Site().build_all()
    changed, missing = [], []
    for rel, html in sorted(pages.items()):
        path = ROOT / rel
        if path.exists() and path.read_bytes() == html.encode("utf-8"):
            continue
        (missing if not path.exists() else changed).append(rel)
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(html.encode("utf-8"))
    strays = stray_pages(pages)
    if check:
        for rel in changed:
            print(f"DIFFERS : {rel}")
        for rel in missing:
            print(f"MISSING : {rel}")
        for rel in strays:
            print(f"STRAY   : {rel} (not generated by tools/build_site.py)")
        if changed or missing or strays:
            print("\nCommitted HTML is out of sync with _src/. Edit _src/ and run: python3 tools/build_site.py")
            return 1
        print(f"OK: {len(pages)} pages match _src/")
        return 0
    print(f"{len(pages)} pages generated ({len(changed)} changed, {len(missing)} new).")
    for rel in strays:
        print(f"warning: {rel} is not generated by tools/build_site.py")
    return 0


def cmd_new_game(slug, name, package=None):
    if not re.fullmatch(r"[a-z0-9]+", slug):
        sys.exit("slug must be lowercase letters/digits (it becomes the URL directory)")
    package = package or f"com.harrylabsgames.{slug}"
    gdir = SRC / "games" / slug
    if gdir.exists():
        sys.exit(f"{gdir} already exists")
    (gdir / "legal").mkdir(parents=True)
    site = load_json(SRC / "site.json")
    game = {
        "slug": slug, "name": name, "package": package, "status": "coming-soon",
        "icon": f"assets/games/{slug}-icon.webp", "feature": f"assets/games/{slug}-feature.webp",
        "feature_size": [1024, 500], "tagline": {l["code"]: "TODO" for l in site["langs"]},
    }
    (gdir / "game.json").write_text(json.dumps(game, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    site["games"].append(slug)
    (SRC / "site.json").write_text(json.dumps(site, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"""Scaffolded {gdir.relative_to(ROOT)}/game.json and added '{slug}' to _src/site.json.
Next:
  1. Fill in the taglines in game.json (all languages).
  2. Add the images assets/games/{slug}-icon.webp and assets/games/{slug}-feature.webp.
  3. Add legal fragments (<h1> through the last paragraph, no header/footer) as
     _src/games/{slug}/legal/{{privacy,terms}}.{{en,es,pt-br,de}}.frag  (8 files).
  4. When it is live on Google Play: set "status": "available" and add "play_url".
  5. python3 tools/build_site.py && python3 tools/build_site.py --check""")


def main(argv):
    if argv[:1] == ["--new-game"]:
        if len(argv) not in (3, 4):
            sys.exit('usage: build_site.py --new-game SLUG "Display Name" [PACKAGE]')
        return cmd_new_game(*argv[1:])
    if argv in ([], ["--check"]):
        return cmd_build(check=bool(argv))
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
