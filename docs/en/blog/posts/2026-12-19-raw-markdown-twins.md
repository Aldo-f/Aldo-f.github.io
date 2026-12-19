---
title: "Every page now has a raw Markdown twin"
date: 2026-12-19
author: "Aldo"
tags: [mkdocs, documentation, ai-agents, site-infrastructure, hooks]
categories: [Meta]
---

# Every page now has a raw Markdown twin

Every page on this site is now also available as a raw `.md` file. Append `.md` to any URL and you get the full page source — front matter, body, and for blog index/archive/category pages, the list of posts the page shows with relative links and dates.

So `https://gh.usful.be/blog.md` gives you the blog index as Markdown, `https://gh.usful.be/index.md` gives the hub page, and `https://gh.usful.be/blog/2026-11-23/automating-gmail-attachment-cleanup-with-a-self-hosted-fastapi-webhook.md` gives you the post itself with its original front matter intact.

<!-- more -->

## Why

The older approach rendered virtual Markdown pages through the theme. That skipped anything without a local source file — multirepo-imported docs, generated pages, and blog posts that only exist through the Material blog plugin. A post-build hook avoids all of that: it captures the rendered Markdown after MkDocs has finished assembling the page, then writes it next to the HTML. One build pass, no virtual pages, no second render, no side effects outside the site directory.

## What it covers

- **All pages** — including pages without a local source file (multirepo-imported docs, generated pages)
- **Blog posts** — with their original front matter (title, date, categories, tags)
- **Blog views** — index, archive, category, and drafts pages each get a `## Posts (N)` block listing every post they show, with relative links and normalized dates
- **EN and NL builds** — the same hook runs for both `site/` and `site/nl/`

## How it works

A MkDocs post-build hook (`hooks/markdown_twins.py`, wired into `mkdocs.base.yml`) does three things:

1. `on_files` resets a per-build page registry.
2. `on_page_markdown` stores each `(page, markdown)` pair by URL. Blog `View` instances overwrite the plain `Page` entry for the same URL, so the twin carries the post list rather than an empty shell.
3. `on_post_build` writes each twin to `site_dir/<url>.md`, attaching front matter for source-backed posts and appending the post list for blog views.

Relative links between posts are computed with MkDocs' `get_relative_url`, and post dates are normalized to `YYYY-MM-DD` so the lists stay clean.

The `site/` directory is gitignored, so generated twins never get committed — they're a build artifact, published with the site but not part of the repo.

## Try it

Pick any page on the site and add `.md`. The twin is live on `gh.usful.be` alongside the HTML version.
