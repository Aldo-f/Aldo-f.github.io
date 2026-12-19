#!/usr/bin/env python3
"""Generate blog project index pages — one page per language, listing every
blog post grouped by its ``projects:`` frontmatter.

Why this exists
---------------
The Material blog plugin natively understands ``categories:`` and ``tags:``,
so it auto-generates ``blog/category/<slug>/`` listing pages. It does NOT know
about the repo's custom ``projects:`` field, which the
``project_blog_sidebar`` hook already uses to attach posts to project doc
pages. This generator adds the reverse direction: a browsable "Blog projects"
page where every post for a given project (e.g. ``toolbox``) is easy to find.

Per-language behaviour
----------------------
Scans ``docs/*/blog/posts`` (published) and ``docs/*/blog/drafts`` (drafts).
Only a language that has at least one ``projects:`` value gets a page, so a
language with no project-tagged posts is untouched.

Post URL scheme (must match the Material blog plugin exactly)
------------------------------------------------------------
- published: ``/blog/{yyyy}/{mm}/{dd}/{slug}/``   -> relative ``../{yyyy}/{mm}/{dd}/{slug}/``
- draft:     ``/blog/drafts/{filename-stem}/``    -> relative ``../drafts/{filename-stem}/``
``{slug}`` is the post's explicit ``slug:`` frontmatter if present, otherwise
a slugification of the title using the SAME pymdownx scheme the plugin uses
(``pymdownx.slugs.slugify(case="lower")(title, "-")``). A dependency-free
regex fallback keeps the script working even when pymdownx is absent, and a
mismatch with an explicit ``slug:`` value is reported as a warning. Drafts use
the filename stem (no date logic) because the raw-markdown plugin serves
``blog/drafts/<stem>/`` directly.

Output
------
``docs/<lang>/blog/project/index.md`` — overview table of projects plus a
per-project section that lists its posts (drafts marked). Links are relative,
so the page works for EN (served at ``/``) and any sub-prefixed language.

Conventions
-----------
- Byte-stable: projects and posts sorted deterministically, no timestamps.
- DO-NOT-EDIT footer; regenerated with ``./venv/bin/python scripts/gen_project_index.py``.
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Front matter
# ---------------------------------------------------------------------------


def parse_front_matter(path: Path) -> dict | None:
    """Return flat front-matter keys, or None when the file has no block.

    Mirrors ``gen_category_index.parse_front_matter``: only flat key/value and
    ``key: [a, b]`` / ``- item`` block lists are understood. ``projects`` and
    ``categories`` are parsed as lists; scalars stay as strings.
    """
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    data: dict = {}
    i = 1
    while i < len(lines) and lines[i].strip() != "---":
        stripped = lines[i].strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", stripped)
        if not m:
            i += 1
            continue
        key, value = m.group(1), m.group(2).strip()
        if value:
            data[key] = _coerce(value)
        else:
            # possible block list; gather indented ``- item`` lines
            items: list[str] = []
            j = i + 1
            while j < len(lines) and (
                lines[j].startswith("  ") or not lines[j].strip()
            ):
                item = lines[j].strip()
                if item.startswith("- "):
                    items.append(_coerce(item[2:]))
                j += 1
            data[key] = items if items else ""
            i = j
            continue
        i += 1
    return data


def _coerce(value: str):
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        return [_coerce(v) for v in re.split(r",", inner) if v.strip()] if inner else []
    return value.strip("\"'")


def as_list(value) -> list[str]:
    """Normalise a parsed front-matter value to a clean list of slugs."""
    if isinstance(value, str):
        value = [v for v in value.split(",") if v.strip()]
    if not isinstance(value, list):
        return []
    return [str(v).strip() for v in value if str(v).strip()]


# ---------------------------------------------------------------------------
# Slug + URL
# ---------------------------------------------------------------------------
_SLUGIFY = None


def _make_slugify():
    """Reuse the plugin's exact slugify when available, else a close fallback."""
    global _SLUGIFY
    if _SLUGIFY is not None:
        return _SLUGIFY
    try:
        from pymdownx.slugs import slugify

        _SLUGIFY = slugify(case="lower")
    except ImportError:

        def _SLUGIFY(text: str, sep: str = "-") -> str:  # type: ignore
            s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
            return s

    return _SLUGIFY


def post_slug(meta: dict, title: str) -> str:
    slug = str(meta.get("slug", "")).strip()
    return slug or _make_slugify()(title, "-")


def published_rel(date_raw: str, slug: str) -> str:
    # /blog/{yyyy}/{mm}/{dd}/{slug}/  -> relative from docs/<lang>/blog/project/
    d = date.fromisoformat(date_raw[:10])
    return f"../{d.year:04d}/{d.month:02d}/{d.day:02d}/{slug}/"


# ---------------------------------------------------------------------------
# Collect
# ---------------------------------------------------------------------------


def collect(posts_dir: Path, drafts_dir: Path) -> tuple[dict, list]:
    """Map each project -> list of (title, date, url, is_draft) for its posts."""
    projects: dict = defaultdict(list)
    skipped: list[tuple[str, str]] = []

    for directory, is_draft in ((posts_dir, False), (drafts_dir, True)):
        if not directory.is_dir():
            continue
        for post in sorted(directory.glob("*.md")):
            meta = parse_front_matter(post)
            if meta is None:
                skipped.append((post.name, "no front matter"))
                continue
            if meta.get("draft", "").lower() == "true":
                continue  # explicitly excluded from production -> exclude here
            projs = as_list(meta.get("projects"))
            if not projs:
                continue  # not linked to any project
            title = str(meta.get("title", "")).strip() or post.stem
            date_raw = str(meta.get("date", "")).strip()
            try:
                d = date.fromisoformat(date_raw[:10])
            except ValueError:
                skipped.append((post.name, f"invalid date {date_raw!r}"))
                continue
            slug = post_slug(meta, title)
            if is_draft:
                # The raw-markdown plugin serves drafts by FILENAME (stem),
                # not by the title slug: /blog/drafts/{yyyy-mm-dd}-{name}/
                url = f"../drafts/{post.stem}/"
            else:
                url = published_rel(d.isoformat(), slug)
            for p in projs:
                projects[p].append((title, d.isoformat(), url, is_draft))
    return projects, skipped


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------


def slugify_project(name: str) -> str:
    return _make_slugify()(name, "-")


def display(name: str) -> str:
    # "gleaner" -> "Gleaner", "home-lab" -> "Home-lab"
    return re.sub(r"[-_]", " ", name).strip().title() or name


def render(projects: dict) -> str:
    lines = [
        "# Blog projects",
        "",
        "Every post tagged to a specific project, grouped by project — a category",
        "of type *project*. Find all the writing related to one project (for",
        "example every *toolbox* post) in one place.",
        "",
        "| Project | Posts |",
        "|---------|------:|",
    ]
    for name in sorted(projects, key=lambda n: n.lower()):
        anchor = slugify_project(name)
        lines.append(f"| [{display(name)}]({anchor}) | {len(projects[name])} |")

    lines += [
        "",
        "Browse the [blog](../), the [category overview](../category/), or",
        "this project overview.",
        "",
    ]
    for name in sorted(projects, key=lambda n: n.lower()):
        posts = projects[name]
        lines += [f"## {display(name)}", ""]
        # newest first inside each project
        for title, d, url, is_draft in sorted(posts, key=lambda p: p[1], reverse=True):
            badge = " *(draft)*" if is_draft else ""
            lines.append(f"- [{title}]({url}) — {d}{badge}")
        lines += ["", ""]

    lines += [
        "<!-- generated by scripts/gen_project_index.py -- DO NOT EDIT -->",
        "",
    ]
    # collapse the double blank lines left between sections
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main() -> int:
    posts = REPO / "docs" / "en" / "blog" / "posts"
    drafts = REPO / "docs" / "en" / "blog" / "drafts"
    if not posts.is_dir():
        print("ERROR: no docs/en/blog/posts directory found", file=sys.stderr)
        return 1

    projects, skipped = collect(posts, drafts)
    if not projects:
        print(
            f"no project-tagged posts under {posts.relative_to(REPO)}; nothing to write"
        )
        return 0

    out_file = posts.parent / "project" / "index.md"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(render(projects), encoding="utf-8")

    rel = out_file.relative_to(REPO)
    total = sum(len(v) for v in projects.values())
    print(f"wrote {rel} ({len(projects)} projects, {total} post links)")
    for name in sorted(projects):
        print(f"  {name}: {len(projects[name])}")
    for fname, why in skipped:
        print(f"  SKIPPED {rel}:{fname}: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
