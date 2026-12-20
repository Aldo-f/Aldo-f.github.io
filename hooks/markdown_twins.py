"""MkDocs hook: write a raw-markdown twin file for every built page.

For every page that gets built, a real `.md` file is written next to the
built HTML output:

    <site_dir>/<page-url>.md        e.g.  site/blog.md, site/about.md

so that `https://gh.usful.be/<url>.md` shows the full page as raw
markdown - a global, human-readable mirror of the whole site. This is a
postbuild hook (no virtual pages, no second rendering pass) and covers
*all* pages, including ones without a local source file:

  - Material blog posts: original front matter (title, date, categories)
    is re-attached above the body
  - blog views (index/archive/category/drafts): the list of posts shown
    on that page is appended, so the twin mirrors the rendered page
  - multirepo-imported docs (no local source file) and generated pages

Wired via `hooks:` in `mkdocs.base.yml`; runs for both the EN build
(`site/`) and the NL build (`site/nl/`). Writes only to the site
directory - no other side effects.

Note: this superseded the old `mkdocs-raw-markdown` plugin approach
(virtual `.md.md` pages rendered through the theme at `/<name>.md/`),
which skipped posts, multirepo docs and views, and is not enabled.
"""

from __future__ import annotations

import logging
from pathlib import Path

import yaml

try:  # optional - only needed for the blog view post lists
    from material.plugins.blog.structure import View
except ImportError:
    View = None

log = logging.getLogger("mkdocs")

# page url -> (page, markdown); first registration wins, so pagination
# copies of a blog view (same url) don't overwrite the original view
_PAGES: dict[str, tuple] = {}

# keys the blog plugin injects into post front matter at runtime
_INTERNAL_META_KEYS = {"template", "hide"}


def on_files(files, config=None, **kwargs):
    # reset per build so `mkdocs serve` dirty rebuilds don't accumulate
    _PAGES.clear()


def on_page_markdown(markdown, page, config, files=None, **kwargs):
    url = page.url or "index"
    if View is not None and isinstance(page, View):
        # blog view pages carry the post list; let them win over the
        # plain page registered earlier under the same url
        _PAGES[url] = (page, markdown)
    else:
        _PAGES.setdefault(url, (page, markdown))
    return markdown


def on_post_build(*, config, **kwargs):
    site_dir = Path(config.site_dir)

    try:
        from mkdocs.utils import get_relative_url
    except ImportError:

        def get_relative_url(from_url, to_url):
            return to_url

    written = 0
    for url, (page, md) in _PAGES.items():
        if url.startswith("404"):
            continue

        blocks: list[str] = []

        # re-attach original front matter (blog posts, regular pages
        # whose meta plugin kept the source front matter)
        meta = getattr(page, "meta", None)
        if isinstance(meta, dict) and meta:
            meta = {
                k: v
                for k, v in meta.items()
                if k not in _INTERNAL_META_KEYS and not k.startswith("_")
            }
            if meta:
                dumped = yaml.safe_dump(
                    meta,
                    sort_keys=False,
                    allow_unicode=True,
                    default_flow_style=False,
                ).rstrip()
                blocks.append(f"---\n{dumped}\n---")

        if md and md.strip():
            blocks.append(md.strip("\n"))

        # blog views: append the posts of this view so the twin mirrors
        # the rendered page. mkdocs doesn't persist the render context on
        # the page object, so use the View's own post list (for the index
        # view this is the full list the view paginates over).
        if View is not None and isinstance(page, View):
            posts = getattr(page, "posts", None) or []
            if posts:
                # links are relative to the twin file's directory, which
                # is one level above the view's own url directory
                twin_dir = "/".join(url.rstrip("/").split("/")[:-1])
                from_dir = f"{twin_dir}/" if twin_dir else ""
                lines = [
                    "",
                    "---",
                    "",
                    f"## Posts ({len(posts)})",
                    "",
                ]
                for post in posts:
                    link = get_relative_url(post.url, from_dir)
                    date = _format_date(post)
                    suffix = f" — {date}" if date else ""
                    lines.append(f"- [{post.title}]({link}){suffix}")
                blocks.append("\n".join(lines))

        stem = url.rstrip("/") or "index"
        out = site_dir / (stem + ".md")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n\n".join(blocks).rstrip() + "\n", encoding="utf-8")
        written += 1

    log.info(f"markdown-twins: wrote {written} raw .md twin files to {site_dir}")


def _format_date(post) -> str:
    """ISO date for a blog post, or '' when it cannot be determined."""
    meta = getattr(post, "meta", None)
    date = meta.get("date") if isinstance(meta, dict) else None
    if date is None:
        date = getattr(post, "date", None)
    if date is None:
        config = getattr(post, "config", None)
        date = getattr(config, "date", None) if config else None
    try:
        # date-objects (yaml) and datetimes both normalize to YYYY-MM-DD
        return date.date().isoformat() if hasattr(date, "date") else str(date)
    except (AttributeError, TypeError):
        return ""
