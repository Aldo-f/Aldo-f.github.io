"""Site-wide makeover hook.

- Renders homepage project cards / All Projects list / llms.txt from the
  single registry in data/projects.yml (placeholders in the markdown).
- Adds OG/Twitter tags, hreflang EN<->NL and JSON-LD (WebSite/Person on
  the homepage, WebPage + BreadcrumbList elsewhere) to every page that
  does not already carry them (abbreviations SEO pages keep their own).
- Loads mermaid JS only on pages that actually contain a mermaid fence.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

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
    if not canonical or "abbreviations/" in canonical:
        return ""  # abbreviations hook emits its own richer SEO head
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
    parts = [
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{html.escape(config.site_name, quote=True)}">',
        f'<meta property="og:title" content="{html.escape(title, quote=True)}">',
        f'<meta property="og:description" content="{html.escape(description, quote=True)}">',
        f'<meta property="og:url" content="{html.escape(canonical, quote=True)}">',
        f'<meta property="og:image" content="{ORIGIN}/assets/images/logo.svg">',
        '<meta name="twitter:card" content="summary">',
        f'<link rel="alternate" hreflang="en" href="{en_url}">',
        f'<link rel="alternate" hreflang="nl" href="{nl_url}">',
        f'<link rel="alternate" hreflang="x-default" href="{en_url}">',
    ]
    is_home = canonical.rstrip("/") in (ORIGIN, ORIGIN + "/nl")
    if is_home:
        graph: dict[str, Any] = {
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "WebSite", "name": config.site_name, "url": ORIGIN + "/",
                 "inLanguage": ["en", "nl"]},
                {"@type": "Person", "name": "Aldo Fieuw", "url": ORIGIN + "/",
                 "sameAs": ["https://github.com/Aldo-f"]},
            ],
        }
    else:
        crumbs = [{"@type": "ListItem", "position": 1, "name": "Home",
                   "item": ORIGIN + ("/nl/" if lang == "nl" else "/")},
                  {"@type": "ListItem", "position": 2, "name": title,
                   "item": canonical}]
        graph = {
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "WebPage", "name": title, "description": description,
                 "url": canonical, "inLanguage": lang},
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
    if _lang(config) != "en":
        return
    lines = ["# Aldo Fieuw — documentation hub", "",
             "Projects (single registry: data/projects.yml):", ""]
    for p in _load():
        link = p.get("url") or p.get("repo") or ORIGIN + "/"
        lines.append(f"- {p['name']} ({p.get('status', 'live')}): {p.get('en', '')} {link}")
    out = Path(config.site_dir) / "llms.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("site_makeover: wrote llms.txt")
