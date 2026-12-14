"""Site-wide makeover hook.

- Renders homepage project cards / All Projects list / llms.txt from the
  single registry in data/projects.yml (placeholders in the markdown).
- Adds OG/Twitter tags, hreflang EN<->NL and JSON-LD (WebSite/Person on
  the homepage, WebPage + BreadcrumbList elsewhere) to every page that
  does not already carry them (abbreviations SEO pages keep their own).
- Loads mermaid JS only on pages that actually contain a mermaid fence.
- Generates a 1200x630 social (OG/Twitter) PNG per site section and
  language at build time (assets/images/social/<section>-<lang>.png)
  and points og:image / twitter:image at the page's section card.
- Emits the Google Search Console verification meta tag when the
  GOOGLE_SITE_VERIFICATION environment variable is set (no token is
  committed to the repo; see SEARCH_CONSOLE.md).
"""

from __future__ import annotations

import html
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

ORIGIN = "https://gh.usful.be"
REGISTRY = Path("data/projects.yml")
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@10.4.0/dist/mermaid.min.js"
STATUS = {
    "en": {"live": "Live", "wip": "In progress", "archived": "Archived"},
    "nl": {"live": "Live", "wip": "Bezig", "archived": "Gearchiveerd"},
}
GROUPS = {
    "en": {"apps": "Apps", "home-lab": "Home lab", "docs": "Docs tools"},
    "nl": {"apps": "Apps", "home-lab": "Home lab", "docs": "Docs-tools"},
}
_projects: list[dict[str, Any]] = []


def _load() -> list[dict[str, Any]]:
    global _projects
    if not _projects and REGISTRY.exists():
        _projects = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))["projects"]
    return _projects


def _lang(config: Any) -> str:
    return "nl" if Path(config.docs_dir).name == "nl" else "en"


def _link(project: dict[str, Any], lang: str) -> str:
    return (
        project.get(f"docs_{lang}")
        or project.get("docs_en")
        or project.get("url")
        or project.get("repo")
        or "#"
    )


def _cards(lang: str) -> str:
    cards = []
    for p in _load():
        status = STATUS[lang].get(p.get("status", "live"), "")
        group = GROUPS[lang].get(p.get("group", "apps"), "")
        label = "Documentatie" if lang == "nl" else "Docs"
        links = [f'<a href="{html.escape(_link(p, lang), quote=True)}">{label}</a>']
        if p.get("url") and p["url"] != _link(p, lang):
            links.append(f'<a href="{p["url"]}">Live</a>')
        if p.get("repo"):
            links.append(f'<a href="{p["repo"]}">GitHub</a>')
        cards.append(
            '<article class="project-card">'
            f'<div class="project-card-head"><h3>{html.escape(p["name"])}</h3>'
            f'<span class="project-status">{status}</span></div>'
            f'<p>{html.escape(p.get(lang) or p.get("en", ""))}</p>'
            f'<p class="project-group">{group}</p>'
            f'<p class="project-links">{" · ".join(links)}</p></article>'
        )
    return '<div class="project-grid">\n' + "\n".join(cards) + "\n</div>"


def _list(lang: str) -> str:
    lines = []
    for group in ("apps", "home-lab", "docs"):
        members = [p for p in _load() if p.get("group") == group]
        if not members:
            continue
        lines.append(f"## {GROUPS[lang][group]}\n")
        for p in members:
            extra = f' · [GitHub]({p["repo"]})' if p.get("repo") else ""
            lines.append(
                f'- [{p["name"]}]({_link(p, lang)}) — '
                f'{p.get(lang) or p.get("en", "")}{extra}'
            )
        lines.append("")
    return "\n".join(lines)


# --- Social (OG/Twitter) cards, one per section and language ---------------
# key -> (accent RGB, {lang: (title, subtitle)})
SOCIAL_SECTIONS: dict[str, tuple[tuple[int, int, int], dict[str, tuple[str, str]]]] = {
    "home": (
        (63, 81, 181),
        {
            "en": ("Aldo Fieuw", "Projects and home-lab documentation"),
            "nl": ("Aldo Fieuw", "Projecten en home-lab documentatie"),
        },
    ),
    "about": (
        (92, 107, 192),
        {
            "en": ("About", "Who Aldo is and what he builds"),
            "nl": ("Over Aldo", "Wie Aldo is en wat hij bouwt"),
        },
    ),
    "blog": (
        (121, 134, 203),
        {
            "en": ("Blog", "Notes on code, docs and the home lab"),
            "nl": ("Blog", "Notities over code, docs en het home lab"),
        },
    ),
    "projects": (
        (57, 73, 171),
        {
            "en": ("Projects", "Apps, docs tools and home-lab services"),
            "nl": ("Projecten", "Apps, docs-tools en home-lab services"),
        },
    ),
    "abbreviations": (
        (48, 63, 159),
        {
            "en": ("Abbreviations", "Terms and definitions, searchable"),
            "nl": ("Afkortingen", "Termen en definities, doorzoekbaar"),
        },
    ),
    "contact": (
        (92, 107, 192),
        {
            "en": ("Contact", "Get in touch with Aldo Fieuw"),
            "nl": ("Contact", "Neem contact op met Aldo Fieuw"),
        },
    ),
    "thuis": (
        (26, 35, 126),
        {
            "en": ("Thuis", "Download and organise your media library"),
            "nl": ("Thuis", "Download en organiseer je mediabibliotheek"),
        },
    ),
    "home-lab": (
        (40, 53, 147),
        {
            "en": ("Home lab", "k3s on a Raspberry Pi 5, self-hosted"),
            "nl": ("Home lab", "k3s op een Raspberry Pi 5, self-hosted"),
        },
    ),
    "radio": (
        (69, 90, 180),
        {
            "en": ("Radio Community", "Community radio documentation"),
            "nl": ("Radio Community", "Documentatie voor community radio"),
        },
    ),
    "default": (
        (63, 81, 181),
        {
            "en": ("Aldo-f docs", "Documentation hub for Aldo's projects"),
            "nl": ("Aldo-f docs", "Documentatiehub voor Aldo's projecten"),
        },
    ),
}
_SECTION_PREFIXES = (
    ("abbreviation", "abbreviations"),
    ("spec-driven-abbreviations", "abbreviations"),
    ("thuis", "thuis"),
    ("home-lab", "home-lab"),
    ("radio", "radio"),
    ("blog", "blog"),
    ("about", "about"),
    ("contact", "contact"),
    ("projects", "projects"),
    ("clock", "projects"),
    ("nocturna", "projects"),
    ("opencode", "projects"),
    ("vaultwarden", "projects"),
)


def _section(canonical: str) -> str:
    """Map a canonical URL to its social-card section key."""
    path = urlparse(canonical).path.strip("/")
    parts = [part for part in path.split("/") if part]
    if parts and parts[0] == "nl":
        parts = parts[1:]
    if not parts:
        return "home"
    first = parts[0].lower()
    for prefix, section in _SECTION_PREFIXES:
        if first.startswith(prefix):
            return section
    return "default"


def _social_image_url(section: str, lang: str) -> str:
    prefix = "/nl" if lang == "nl" else ""
    return f"{ORIGIN}{prefix}/assets/images/social/{section}-{lang}.png"


def _font(size: int, bold: bool = False) -> Any:
    from PIL import ImageFont

    names = (
        ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "FreeSansBold.ttf"]
        if bold
        else ["DejaVuSans.ttf", "LiberationSans-Regular.ttf", "FreeSans.ttf"]
    )
    roots = [
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/liberation",
        "/usr/share/fonts/truetype/freefont",
        "/usr/share/fonts",
    ]
    for root in roots:
        for name in names:
            candidate = Path(root) / name
            if candidate.exists():
                return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default(size=size)


def _wrap(draw: Any, text: str, font: Any, max_width: int) -> list[str]:
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _draw_social_card(section: str, lang: str, out: Path) -> None:
    from PIL import Image, ImageDraw

    accent, texts = SOCIAL_SECTIONS[section]
    title, subtitle = texts[lang]
    img = Image.new("RGB", (1200, 630), accent)
    draw = ImageDraw.Draw(img, "RGBA")
    # Darker base band + lighter diagonal accent shapes (flat Material feel).
    draw.rectangle([0, 470, 1200, 630], fill=(0, 0, 0, 46))
    draw.polygon(
        [(820, 0), (1200, 0), (1200, 300), (1010, 300)], fill=(255, 255, 255, 26)
    )
    draw.polygon([(950, 630), (1200, 380), (1200, 630)], fill=(255, 255, 255, 18))
    # Logo mark: white rounded square with indigo "A" (matches logo.svg).
    draw.rounded_rectangle([72, 64, 168, 160], radius=22, fill=(255, 255, 255))
    a_font = _font(72, bold=True)
    a_w = draw.textlength("A", font=a_font)
    draw.text((120 - a_w / 2, 72), "A", font=a_font, fill=accent)
    draw.text((196, 88), "gh.usful.be", font=_font(40, bold=True), fill=(255, 255, 255))
    draw.text(
        (198, 140),
        "Aldo-f docs" if lang == "en" else "Aldo-f documentatie",
        font=_font(30),
        fill=(255, 255, 255, 205),
    )
    y = 248
    title_font = _font(88, bold=True)
    for line in _wrap(draw, title, title_font, 1040)[:2]:
        draw.text((72, y), line, font=title_font, fill=(255, 255, 255))
        y += 104
    for line in _wrap(draw, subtitle, _font(40), 1000)[:2]:
        draw.text((74, y + 6), line, font=_font(40), fill=(255, 255, 255, 220))
        y += 52
    draw.rectangle([72, 556, 200, 566], fill=(255, 255, 255))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)


def _generate_social_images(site_dir: Path, lang: str) -> int:
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("site_makeover: Pillow missing, skipping social images")
        return 0
    count = 0
    for section in SOCIAL_SECTIONS:
        _draw_social_card(
            section, lang, site_dir / "assets/images/social" / f"{section}-{lang}.png"
        )
        count += 1
    print(f"site_makeover: wrote {count} social images ({lang})")
    return count


def on_page_markdown(markdown: str, page: Any, config: Any, files: Any) -> str:
    lang = _lang(config)
    if "{{PROJECT_CARDS}}" in markdown:
        markdown = markdown.replace("{{PROJECT_CARDS}}", _cards(lang))
    if "{{PROJECT_LIST}}" in markdown:
        markdown = markdown.replace("{{PROJECT_LIST}}", _list(lang))
    if "```mermaid" in markdown or 'class="mermaid"' in markdown:
        markdown += f'\n<script src="{MERMAID}" defer></script>\n'
    return markdown


def _head(page: Any, config: Any) -> str:
    canonical = getattr(page, "canonical_url", "") or ""
    path = urlparse(canonical).path
    if not canonical or (
        "/abbreviations/" in path and not path.endswith("/abbreviations/")
    ):
        return ""  # generated abbreviation pages emit their own richer SEO head
    lang = _lang(config)
    title = page.meta.get("title") or page.title or config.site_name
    description = page.meta.get("description") or config.site_description or ""
    title = " ".join(str(title).split())
    description = " ".join(str(description).split())[:200]
    if lang == "nl":
        en_url, nl_url = canonical.replace("/nl/", "/", 1), canonical
    else:
        en_url = canonical
        nl_url = canonical.replace(ORIGIN + "/", ORIGIN + "/nl/", 1)
    verification = os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip()
    parts = []
    if verification:
        parts.append(
            '<meta name="google-site-verification" '
            f'content="{html.escape(verification, quote=True)}">'
        )
    parts += [
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{html.escape(config.site_name, quote=True)}">',
        f'<meta property="og:title" content="{html.escape(title, quote=True)}">',
        f'<meta property="og:description" content="{html.escape(description, quote=True)}">',
        f'<meta property="og:url" content="{html.escape(canonical, quote=True)}">',
        f'<meta property="og:image" content="{_social_image_url(_section(canonical), lang)}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{html.escape(title, quote=True)}">',
        f'<meta property="og:locale" content="{"nl_BE" if lang == "nl" else "en_US"}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{html.escape(title, quote=True)}">',
        f'<meta name="twitter:description" content="{html.escape(description, quote=True)}">',
        f'<meta name="twitter:image" content="{_social_image_url(_section(canonical), lang)}">',
        f'<link rel="alternate" hreflang="en" href="{en_url}">',
        f'<link rel="alternate" hreflang="nl" href="{nl_url}">',
        f'<link rel="alternate" hreflang="x-default" href="{en_url}">',
    ]
    is_home = canonical.rstrip("/") in (ORIGIN, ORIGIN + "/nl")
    if is_home:
        graph: dict[str, Any] = {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "WebSite",
                    "name": config.site_name,
                    "url": ORIGIN + "/",
                    "inLanguage": ["en", "nl"],
                },
                {
                    "@type": "Person",
                    "name": "Aldo Fieuw",
                    "url": ORIGIN + "/",
                    "sameAs": ["https://github.com/Aldo-f"],
                },
            ],
        }
    else:
        crumbs = [
            {
                "@type": "ListItem",
                "position": 1,
                "name": "Home",
                "item": ORIGIN + ("/nl/" if lang == "nl" else "/"),
            },
            {"@type": "ListItem", "position": 2, "name": title, "item": canonical},
        ]
        graph = {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "WebPage",
                    "name": title,
                    "description": description,
                    "url": canonical,
                    "inLanguage": lang,
                },
                {"@type": "BreadcrumbList", "itemListElement": crumbs},
            ],
        }
    payload = json.dumps(graph, ensure_ascii=False).replace("</", "<\\/")
    parts.append(f'<script type="application/ld+json">{payload}</script>')
    return "\n".join(parts) + "\n"


def on_post_page(output: str, page: Any, config: Any) -> str:
    if 'property="og:title"' in output:
        return output
    head = _head(page, config)
    if head and "</head>" in output:
        return output.replace("</head>", head + "</head>", 1)
    return output


def on_post_build(*, config: Any, **kwargs: Any) -> None:
    _generate_social_images(Path(config.site_dir), _lang(config))
    if _lang(config) != "en":
        return
    lines = [
        "# Aldo Fieuw — documentation hub",
        "",
        "Projects (single registry: data/projects.yml):",
        "",
    ]
    for p in _load():
        link = p.get("url") or p.get("repo") or ORIGIN + "/"
        lines.append(
            f"- {p['name']} ({p.get('status', 'live')}): {p.get('en', '')} {link}"
        )
    out = Path(config.site_dir) / "llms.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("site_makeover: wrote llms.txt")
