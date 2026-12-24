"""E2E testcases: /abbreviations/ search, filters and 'Add abbreviation'.

Clear, numbered cases (each test = one user-visible behaviour):
  Search & ranking
    1. Typing "tdd" puts Test-Driven Development first and syncs ?query=tdd.
    2. No-match search shows empty state; clearing restores all cards.
  Filters in the URL
    3. Opening ?query=&category=&category_query= pre-fills + filters at once.
    4. Category click syncs ?category=, second click removes it.
    5. Unknown category ignored/removed; ?q=/?cat= aliases normalised.
    6. Clear removes every filter param.
  Add-abbreviation modal (no external submission; window.open stubbed)
    7. Happy flow -> pre-filled GitHub issue URL asserted, no issue created.
    8. Duplicate warns, invalid format errors, submit disabled, Cancel closes.
    9. Escape and x button close modal without submitting.

Run: mkdocs build -f mkdocs.en.yml -d site
     pytest tests/e2e/test_abbreviations_add_modal.py -v
"""
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import Page, expect

BASE = "http://localhost:8000"

def _goto(page, path="/abbreviations/"):
    page.goto(f"{BASE}{path}")
    page.evaluate("localStorage.clear()")
    if "?" not in path:
        page.reload()
    expect(page.locator("#cards .card").first).to_be_visible()

def _open_modal(page):
    page.add_init_script(
        "window.__openedUrls=[];"
        "window.open=(url)=>{window.__openedUrls.push(String(url));return null;};"
    )
    _goto(page)
    expect(page.locator("#add-modal")).to_be_hidden()
    page.locator("#add-btn").click()
    expect(page.locator("#add-modal")).to_be_visible()
    expect(page.locator("#abbr-abbreviation")).to_be_focused()

def _params(page):
    return {k: v[0] for k, v in parse_qs(urlparse(page.url).query).items()}

def test_01_search_tdd_ranks_exact_first_and_syncs_url(page: Page):
    _goto(page)
    page.locator("#search").fill("tdd")
    first = page.locator("#cards .card").first
    expect(first).to_contain_text("TDD")
    expect(first).to_contain_text("Test-Driven Development")
    expect(page).to_have_url(f"{BASE}/abbreviations/?query=tdd")

def test_02_search_no_match_empty_state_then_clear(page: Page):
    _goto(page)
    total = page.locator("#cards .card").count()
    assert total > 10
    page.locator("#search").fill("zzz-no-such-abbreviation")
    expect(page.locator("#cards .no-results")).to_be_visible()
    page.locator("#clear-btn").click()
    expect(page.locator("#cards .card")).to_have_count(total)
    assert _params(page) == {}

def test_03_url_params_prefill_and_filter_on_load(page: Page):
    _goto(page, "/abbreviations/?query=tdd&category=agile&category_query=agil")
    expect(page.locator("#search")).to_have_value("tdd")
    expect(page.locator("#category-search")).to_have_value("agil")
    expect(page.locator("#category-list .cat-row.cat-active .cat-name")).to_have_text("agile")
    expect(page.locator("#cards .card").first).to_contain_text("Test-Driven Development")

def test_04_category_click_syncs_url_toggle_off(page: Page):
    _goto(page)
    page.locator("#category-list .cat-btn", has_text="testing").first.click()
    assert _params(page).get("category") == "testing"
    page.locator("#category-list .cat-row.cat-active .cat-btn").click()
    assert "category" not in _params(page)

def test_05_unknown_category_ignored_aliases_normalised(page: Page):
    _goto(page, "/abbreviations/?category=bestaat-niet")
    expect(page.locator("#cards .card").first).to_be_visible()
    assert "category" not in _params(page)
    _goto(page, "/abbreviations/?q=tdd&cat=agile")
    expect(page.locator("#search")).to_have_value("tdd")
    p = _params(page)
    assert p.get("query") == "tdd" and p.get("category") == "agile"
    assert "q" not in p and "cat" not in p

def test_06_clear_removes_every_filter_param(page: Page):
    _goto(page, "/abbreviations/?query=tdd&category=agile&category_query=agil")
    page.locator("#clear-btn").click()
    assert _params(page) == {}
    expect(page.locator("#search")).to_have_value("")
    expect(page.locator("#category-search")).to_have_value("")

def test_07_add_flow_opens_prefilled_github_issue(page: Page):
    _open_modal(page)
    submit = page.locator("#submit-btn")
    expect(submit).to_be_disabled()
    page.locator("#abbr-abbreviation").fill("E2EX")
    expect(page.locator("#abbr-duplicate-hint")).to_contain_text("New abbreviation")
    page.locator("#abbr-title").fill("End To End Example")
    page.locator("#abbr-categories").fill("process, software-engineering")
    page.locator("#abbr-definition").fill("Example entry created by the frontend E2E test.")
    expect(page.locator("#abbr-preview")).to_contain_text("E2EX")
    expect(page.locator("#abbr-preview")).to_contain_text("End To End Example")
    expect(page.locator("#abbr-markdown")).to_contain_text("abbreviation: E2EX")
    expect(page.locator("#abbr-checklist li.ok")).to_have_count(4)
    expect(submit).to_be_enabled()
    submit.click()
    opened = page.evaluate("window.__openedUrls")
    assert len(opened) == 1, f"expected one window.open, got {opened!r}"
    url = urlparse(opened[0])
    assert url.netloc == "github.com"
    assert url.path == "/Aldo-f/Aldo-f.github.io/issues/new"
    p = {k: v[0] for k, v in parse_qs(url.query).items()}
    assert p["template"] == "abbreviation.yml"
    assert p["abbreviation"] == "E2EX"
    assert p["full_name"] == "End To End Example"
    assert p["categories"] == "process, software-engineering"
    assert "E2E test" in p["definition"]
    expect(page.locator("#form-status")).to_contain_text("GitHub issue form opened")

def test_08_duplicate_and_invalid_block_submit(page: Page):
    _open_modal(page)
    page.locator("#abbr-abbreviation").fill("TDD")
    expect(page.locator("#abbr-duplicate-hint")).to_contain_text("already exists")
    page.locator("#abbr-abbreviation").fill("x")
    expect(page.locator("#abbr-duplicate-hint")).to_contain_text("Use 2-15 characters")
    expect(page.locator("#submit-btn")).to_be_disabled()
    page.locator("#cancel-btn").click()
    expect(page.locator("#add-modal")).to_be_hidden()

def test_09_escape_and_close_button_close_modal(page: Page):
    _open_modal(page)
    page.keyboard.press("Escape")
    expect(page.locator("#add-modal")).to_be_hidden()
    page.locator("#add-btn").click()
    expect(page.locator("#add-modal")).to_be_visible()
    page.locator("#modal-close").click()
    expect(page.locator("#add-modal")).to_be_hidden()
    assert page.evaluate("window.__openedUrls") == []
