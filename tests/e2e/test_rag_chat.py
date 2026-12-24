"""E2E testcases: RAG chat widget (AIdo, hooks/chat.py) on gh pages.

RAG endpoint ALWAYS mocked via route interception: no real request,
no API key used or asserted.
  1. Healthy RAG (/health ok) -> button appears, opens, input focused,
     intro + suggestion chips visible.
  2. Question -> user bubble, answer bubble + source chip + copy button,
     typing removed, request body {question, k: 3}.
  3. RAG failure -> error card with Retry; retry re-sends and succeeds.
  4. Empty input: send disabled, Enter sends nothing.
  5. Unhealthy RAG -> button/widget never created.
  6. Close button and Escape hide widget; suggestion chip sends question.

Run: mkdocs build -f mkdocs.en.yml -d site
     pytest tests/e2e/test_rag_chat.py -v
"""
import json
from playwright.sync_api import Page, Route, expect

BASE = "http://localhost:8000"

def _mock_rag(page, *, healthy=True, fail_first=False):
    bodies = []
    state = {"failed": False}
    def health(route: Route):
        if healthy:
            route.fulfill(json={"status": "ok"})
        else:
            route.fulfill(status=503, json={"status": "down"})
    def search(route: Route):
        body = json.loads(route.request.post_data or "{}")
        bodies.append(body)
        if fail_first and not state["failed"]:
            state["failed"] = True
            route.fulfill(status=502, json={"detail": "upstream unavailable"})
            return
        route.fulfill(json={
            "answer": "TDD means Test-Driven Development.",
            "sources": [{"title": "Abbreviations",
                         "url": "https://gh.usful.be/abbreviations/"}],
        })
    page.route("**://rag.aldof.duckdns.org/health", health)
    page.route("**://rag.aldof.duckdns.org/search", search)
    return bodies

def _open_chat(page):
    page.goto(f"{BASE}/abbreviations/")
    expect(page.locator("#chat-toggle-btn")).to_be_visible()
    page.locator("#chat-toggle-btn").click()
    expect(page.locator("#chat-widget")).to_be_visible()
    expect(page.locator("#chat-input")).to_be_focused()

def test_01_healthy_rag_shows_button_opens_with_intro(page: Page):
    _mock_rag(page)
    _open_chat(page)
    expect(page.locator("#chat-widget")).to_contain_text("AIdo")
    expect(page.locator(".chat-suggestion")).to_have_count(3)

def test_02_question_gets_answer_with_sources(page: Page):
    bodies = _mock_rag(page)
    _open_chat(page)
    page.locator("#chat-input").fill("What is TDD?")
    page.keyboard.press("Enter")
    expect(page.locator(".chat-row.is-user .chat-bubble")).to_contain_text("What is TDD?")
    expect(page.locator(".chat-row.is-ai .chat-bubble")).to_contain_text("Test-Driven Development")
    expect(page.locator(".chat-typing")).to_have_count(0)
    chip = page.locator(".chat-source-chip")
    expect(chip).to_have_text("Abbreviations")
    expect(chip).to_have_attribute("href", "https://gh.usful.be/abbreviations/")
    expect(page.locator(".chat-copy")).to_be_visible()
    expect(page.locator("#chat-input")).to_have_value("")
    assert bodies[-1] == {"question": "What is TDD?", "k": 3}

def test_03_rag_failure_error_card_and_retry(page: Page):
    _mock_rag(page, fail_first=True)
    _open_chat(page)
    page.locator("#chat-input").fill("Hello?")
    page.keyboard.press("Enter")
    expect(page.locator(".chat-error")).to_be_visible()
    page.locator(".chat-retry").click()
    expect(page.locator(".chat-row.is-ai .chat-bubble")).to_contain_text("Test-Driven Development")
    expect(page.locator(".chat-error")).to_have_count(0)

def test_04_empty_input_sends_nothing(page: Page):
    bodies = _mock_rag(page)
    _open_chat(page)
    page.locator("#chat-input").fill("   ")
    expect(page.locator(".chat-send")).to_be_disabled()
    page.keyboard.press("Enter")
    page.wait_for_timeout(300)
    assert bodies == []
    expect(page.locator(".chat-row")).to_have_count(0)

def test_05_unhealthy_rag_keeps_button_hidden(page: Page):
    _mock_rag(page, healthy=False)
    page.goto(f"{BASE}/abbreviations/")
    page.wait_for_timeout(800)
    expect(page.locator("#chat-toggle-btn")).to_have_count(0)
    expect(page.locator("#chat-widget")).to_have_count(0)

def test_06_close_escape_and_suggestion_chip(page: Page):
    bodies = _mock_rag(page)
    _open_chat(page)
    page.locator(".chat-suggestion").first.click()
    expect(page.locator(".chat-row.is-user .chat-bubble")).to_contain_text("a-toolbox")
    expect(page.locator(".chat-row.is-ai .chat-bubble")).to_be_visible()
    assert bodies and "a-toolbox" in bodies[-1]["question"]
    page.locator(".chat-close").click()
    expect(page.locator("#chat-widget")).to_be_hidden()
    page.locator("#chat-toggle-btn").click()
    expect(page.locator("#chat-widget")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#chat-widget")).to_be_hidden()
