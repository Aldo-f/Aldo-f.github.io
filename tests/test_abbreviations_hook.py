import json
import types
import sys
import os
from pathlib import Path

import pytest

# Ensure the project root is on sys.path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Import the hook module
from hooks import abbreviations as abbrev


# Helper to create a simple abbreviation markdown file
def _create_abbreviation_file(
    path: Path, abbreviation: str, title: str, category: str, definition: str
) -> None:
    content = f"""---
abbreviation: {abbreviation}
---
## {title}
**Category:** {category}

**Definition:** {definition}
"""
    path.write_text(content, encoding="utf-8")


@pytest.fixture(autouse=True)
def setup_abbrev_dir(tmp_path, monkeypatch):
    # Create a temporary abbreviation directory
    abbrev_dir = tmp_path / "abbreviations"
    abbrev_dir.mkdir()
    # Point the module's ABBREVIATIONS_DIR to this temporary directory
    monkeypatch.setattr(abbrev, "ABBREVIATIONS_DIR", abbrev_dir)
    return abbrev_dir


def test_parse_abbreviation_valid(setup_abbrev_dir):
    # Create a valid abbreviation file (DRY.md)
    file_path = setup_abbrev_dir / "DRY.md"
    _create_abbreviation_file(
        file_path,
        abbreviation="DRY",
        title="Don't Repeat Yourself",
        category="principle",
        definition="Avoid duplication in code.",
    )
    result = abbrev._parse_abbreviation(file_path)
    assert result is not None
    assert result["abbreviation"] == "DRY"
    answers = result["answers"]
    assert isinstance(answers, list) and len(answers) == 1
    ans = answers[0]
    assert ans["title"] == "Don't Repeat Yourself"
    assert ans["categories"] == ["principle"]
    assert ans["definition"] == "Avoid duplication in code."


def test_parse_abbreviation_template(setup_abbrev_dir):
    # Create a template file that should be ignored (NEW_ABBREVIATION)
    tmpl_path = setup_abbrev_dir / "TEMPLATE.md"
    _create_abbreviation_file(
        tmpl_path,
        abbreviation="NEW_ABBREVIATION",
        title="Template",
        category="template",
        definition="Placeholder",
    )
    result = abbrev._parse_abbreviation(tmpl_path)
    assert result is None


def test_load_abbreviations(setup_abbrev_dir):
    # Create two files: one valid, one template
    valid_path = setup_abbrev_dir / "YAGNI.md"
    _create_abbreviation_file(
        valid_path,
        abbreviation="YAGNI",
        title="You Aren't Gonna Need It",
        category="principle",
        definition="Do not implement features until they are needed.",
    )
    tmpl_path = setup_abbrev_dir / "TEMPLATE.md"
    _create_abbreviation_file(
        tmpl_path,
        abbreviation="NEW_ABBREVIATION",
        title="Template",
        category="template",
        definition="Placeholder",
    )
    entries = abbrev._load_abbreviations()
    # Should contain only the valid entry
    assert len(entries) == 1
    assert entries[0]["abbreviation"] == "YAGNI"


class DummyPage:
    def __init__(self, title):
        self.meta = {"title": title}


def test_on_page_markdown_injects_script(monkeypatch):
    # Prepare a dummy abbreviation list
    dummy_data = [{"abbreviation": "DRY", "answers": []}]
    monkeypatch.setattr(abbrev, "_abbreviations", dummy_data, raising=False)
    page = DummyPage(abbrev.PAGE_TITLE)
    markdown = "# Content"
    out = abbrev.on_page_markdown(markdown, page, None, None)
    # The output should start with the script tag and contain the JSON data
    assert out.startswith("<script>window.ABBREVIATIONS = ")
    # The original markdown should be present after the injected assets
    assert markdown in out
    # Verify JSON content matches dummy_data
    json_part = out.split("<script>window.ABBREVIATIONS = ", 1)[1].split(
        ";</script>", 1
    )[0]
    parsed = json.loads(json_part)
    assert parsed == dummy_data


def test_on_page_markdown_injects_material_design_assets(monkeypatch):
    """TDD: Material Design assets must be injected for proper rendering."""
    dummy_data = [{"abbreviation": "DRY", "answers": []}]
    monkeypatch.setattr(abbrev, "_abbreviations", dummy_data, raising=False)
    page = DummyPage(abbrev.PAGE_TITLE)
    markdown = "# Content"
    out = abbrev.on_page_markdown(markdown, page, None, None)
    # Must inject the CSS and JS assets as absolute paths
    assert "/assets/css/abbreviations.css" in out
    assert "/assets/javascripts/abbreviations.js" in out
    # Must inject the data for the client-side UI
    assert "window.ABBREVIATIONS" in out


def test_on_post_build_writes_json(tmp_path, monkeypatch):
    # Set up a temporary site directory
    site_dir = tmp_path / "site"
    site_dir.mkdir()
    # Dummy config object with site_dir attribute
    config = types.SimpleNamespace(site_dir=str(site_dir))
    # Prepare abbreviations data
    dummy_data = [{"abbreviation": "DRY", "answers": []}]
    monkeypatch.setattr(abbrev, "_abbreviations", dummy_data, raising=False)
    # Run the post-build hook
    abbrev.on_post_build(config=config)
    # Verify that the JSON file was written
    output_path = site_dir / abbrev.OUTPUT_FILE
    assert output_path.is_file()
    content = json.loads(output_path.read_text(encoding="utf-8"))
    assert content == dummy_data


def test_parse_preserves_case_and_slashes(setup_abbrev_dir):
    for name, abbr in [("mTLS.md", "mTLS"), ("CI_CD.md", "CI/CD"), ("K3s.md", "K3s")]:
        path = setup_abbrev_dir / name
        _create_abbreviation_file(
            path, abbr, "Title", "Security, security, Auth", "Def."
        )
        result = abbrev._parse_abbreviation(path)
        assert result["abbreviation"] == abbr
        assert result["answers"][0]["categories"] == ["security", "auth"]


def test_load_merges_duplicates(setup_abbrev_dir):
    _create_abbreviation_file(setup_abbrev_dir / "A.md", "RAG", "One", "ai", "First.")
    _create_abbreviation_file(setup_abbrev_dir / "B.md", "rag", "Two", "ai", "Second.")
    entries = abbrev._load_abbreviations()
    assert len(entries) == 1
    assert len(entries[0]["answers"]) == 2


def test_on_page_markdown_injects_for_dutch_title(monkeypatch):
    monkeypatch.setattr(abbrev, "_abbreviations", [], raising=False)
    out = abbrev.on_page_markdown("# X", DummyPage("Afkortingen Overzicht"), None, None)
    assert "window.ABBREVIATIONS" in out
    assert "fonts.googleapis.com" not in out


# ---- SEO pages, category pages, issue template ----


def _sample_entries():
    return [
        {
            "abbreviation": "CI/CD",
            "slug": "ci-cd",
            "source": "CI_CD.md",
            "answers": [
                {
                    "title": "Continuous Integration / Continuous Deployment",
                    "categories": ["devops", "automation"],
                    "definition": "Automated pipeline practices.",
                }
            ],
        },
        {
            "abbreviation": "RAG",
            "slug": "rag",
            "source": "RAG.md",
            "answers": [
                {
                    "title": "Retrieval-Augmented Generation",
                    "categories": ["ai", "llm"],
                    "definition": "Retrieval grounded generation.",
                }
            ],
        },
        {
            "abbreviation": "mTLS",
            "slug": "mtls",
            "source": "mTLS.md",
            "answers": [
                {
                    "title": "Mutual TLS",
                    "categories": ["security", "devops"],
                    "definition": "Both sides authenticate.",
                }
            ],
        },
    ]


def test_slugify():
    assert abbrev.slugify("CI/CD") == "ci-cd"
    assert abbrev.slugify("mTLS") == "mtls"
    assert abbrev.slugify("RTO/RPO") == "rto-rpo"
    assert abbrev.slugify("software-engineering") == "software-engineering"


def test_entry_page_markdown_en_nl():
    entries = _sample_entries()
    en = abbrev._entry_page_markdown(entries[1], entries, "en")
    assert 'title: "RAG — Retrieval-Augmented Generation"' in en
    assert "description:" in en and "What does RAG mean?" in en
    assert "[ai](category/ai.md)" in en
    assert "data-copy-text=" in en
    assert "abbreviations/RAG.md" in en  # source link
    assert "template=abbreviation.yml" in en
    assert "/nl/abbreviations/rag/" in en  # other-language link
    nl = abbrev._entry_page_markdown(entries[1], entries, "nl")
    assert "Wat betekent RAG?" in nl
    assert "Gerelateerde" in nl or "Categorieën" in nl


def test_entry_page_related_and_prev_next():
    entries = _sample_entries()
    page = abbrev._entry_page_markdown(entries[0], entries, "en")
    assert "Related abbreviations" in page
    assert "[mTLS" in page  # shares devops
    assert "Next: RAG" in page


def test_category_page_and_generation(tmp_path):
    entries = _sample_entries()
    docs = tmp_path / "en"
    docs.mkdir()
    written = abbrev._generate_pages(docs, "en", entries)
    names = {p.name for p in written}
    assert {"ci-cd.md", "rag.md", "mtls.md", "ai.md", "devops.md"} <= names
    devops = (docs / "abbreviations/category/devops.md").read_text(encoding="utf-8")
    assert "CI/CD" in devops and "mTLS" in devops
    assert "../ci-cd.md" in devops
    # stale generated page is removed on regeneration
    stale = docs / "abbreviations/gone.md"
    stale.write_text(abbrev.GENERATED_MARKER + "\nold", encoding="utf-8")
    abbrev._generate_pages(docs, "en", entries)
    assert not stale.exists()


def test_seo_head_json_ld(monkeypatch):
    monkeypatch.setattr(abbrev, "_abbreviations", _sample_entries())
    page = types.SimpleNamespace(
        file=types.SimpleNamespace(src_path="abbreviations/rag.md"),
        canonical_url="https://gh.usful.be/abbreviations/rag/",
        meta={"title": "RAG — Retrieval-Augmented Generation", "description": "d"},
        title="RAG",
    )
    head = abbrev._seo_head(page)
    assert 'property="og:title"' in head
    assert 'hreflang="nl" href="https://gh.usful.be/nl/abbreviations/rag/"' in head
    assert '"@type": "DefinedTerm"' in head
    assert '"name": "RAG"' in head


def test_issue_template_yaml():
    yaml = pytest.importorskip("yaml")
    root = Path(__file__).resolve().parent.parent
    form = yaml.safe_load(
        (root / ".github/ISSUE_TEMPLATE/abbreviation.yml").read_text(encoding="utf-8")
    )
    assert "abbreviation" in form["labels"]
    ids = {item.get("id") for item in form["body"]}
    assert {"abbreviation", "full_name", "categories", "definition"} <= ids
    config = yaml.safe_load(
        (root / ".github/ISSUE_TEMPLATE/config.yml").read_text(encoding="utf-8")
    )
    assert config["contact_links"]


def test_all_filters_sync_to_url_params():
    """Search, active category and category-search all round-trip via URL."""
    root = Path(__file__).resolve().parent.parent
    js = (root / "assets/js/abbreviations.js").read_text(encoding="utf-8")
    for param in ("'query'", "'category'", "'category_query'"):
        assert f"set({param}" in js  # written on every filter change
    assert "applyUrlFilters()" in js  # read back on load / popstate
    assert "params.get('category')" in js
    assert "params.get('category_query')" in js
