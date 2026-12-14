---
title: Abbreviations Cheatsheet
description: Searchable cheatsheet of technical abbreviations (DRY, YAGNI, TDD, RAG, CI/CD, mTLS…) with definitions, categories and a dedicated page per abbreviation.
---

<div id="abbreviations-page" data-lang="en">
  <header class="page-header">
    <p class="subtitle">
      DRY, YAGNI, TDD, SDD — and more.
      <span id="count-badge" class="count-badge"></span>
    </p>
  </header>

  <div class="toolbar">
    <div class="search-container">
      <span class="search-icon" aria-hidden="true"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg></span>
      <input
        type="search"
        id="search"
        class="search"
        placeholder="Search…  ( / to focus )"
        aria-label="Search abbreviations"
        autocomplete="off"
      >
    </div>
    <button id="cat-toggle" class="tool-btn cat-toggle" type="button" aria-expanded="false" aria-controls="cat-sidebar">Categories</button>
    <button id="clear-btn" class="tool-btn" type="button" hidden>Clear</button>
    <button id="toggle-all-btn" class="tool-btn" type="button">Expand all</button>
    <select id="export-select" class="filter export-select" aria-label="Export filtered results">
      <option value="">Export…</option>
      <option value="json">JSON</option>
      <option value="csv">CSV</option>
      <option value="md">Markdown</option>
    </select>
    <button
      id="add-btn"
      class="add-btn"
      type="button"
      aria-label="Add abbreviation"
    ><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg> Add Abbreviation</button>
  </div>

  <div class="abbr-layout">
    <aside id="cat-sidebar" class="cat-sidebar" aria-label="Categories">
      <div class="cat-sidebar-head"><strong>Categories</strong><span id="cat-total" class="cat-total"></span></div>
      <input type="search" id="category-search" class="cat-search" placeholder="Search categories…" aria-label="Search categories" autocomplete="off">
      <nav id="category-list" class="category-list" aria-label="Filter by category"></nav>
    </aside>
    <div class="abbr-main">

  <!-- Add Abbreviation Modal -->
  <div id="add-modal" class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title" hidden>
    <div class="modal-overlay"></div>
    <div class="modal-content">
      <form id="abbr-form" novalidate>
      <div class="modal-header"><div><h2 id="modal-title">Add Abbreviation</h2><p class="modal-subtitle">Propose a term — opens a pre-filled GitHub issue for review.</p></div><button type="button" id="modal-close" class="modal-close" aria-label="Close">×</button></div>
      <div class="modal-body"><div class="form-grid">
        <div class="form-group">
          <div class="label-row"><label for="abbr-abbreviation">Abbreviation</label><span class="char-count" data-count-for="abbr-abbreviation"></span></div>
          <input type="text" id="abbr-abbreviation" name="abbreviation" required
                 maxlength="15"
                 placeholder="e.g. OOM, TDD, CI/CD"
                 title="2-15 characters: letters, digits and / + . _ -"
                 aria-describedby="abbr-hint">
          <span id="abbr-hint" class="hint">2-15 characters, e.g. OOM, CI/CD, K3s, mTLS</span>
          <span id="abbr-duplicate-hint" class="hint" aria-live="polite"></span>
        </div>
        <div class="form-group">
          <div class="label-row"><label for="abbr-title">Title</label><span class="char-count" data-count-for="abbr-title"></span></div>
          <input type="text" id="abbr-title" name="title" required
                 placeholder="e.g. Out of Memory"></div>
        <div class="form-group field-wide">
          <div class="label-row"><label for="abbr-categories">Categories</label><span class="char-count" data-count-for="abbr-categories"></span></div>
          <input type="text" id="abbr-categories" name="categories" required
                 placeholder="e.g. kubernetes, infrastructure, reliability">
          <span class="hint">Comma-separated tags — click a suggestion to add it</span>
          <div id="cat-suggestions" class="cat-suggestions" role="group" aria-label="Suggested categories"></div>
        </div>
        <div class="form-group field-wide">
          <div class="label-row"><label for="abbr-definition">Definition</label><span class="char-count" data-count-for="abbr-definition"></span></div>
          <textarea id="abbr-definition" name="definition" required rows="4"
                    placeholder="A clear, concise definition..."></textarea>
        </div>
        <div class="form-group field-wide">
          <div class="label-row"><label for="abbr-source">Source (optional)</label><span class="char-count" data-count-for="abbr-source"></span></div>
          <input type="url" id="abbr-source" name="source" placeholder="https://…">
        </div>
        <div class="form-group field-wide preview-section">
          <div class="label-row"><label>Preview</label></div>
          <div id="abbr-preview" aria-live="polite"></div>
          <details class="md-details">
            <summary>Generated markdown (abbreviations/&lt;ABBR&gt;.md)</summary>
            <pre id="abbr-markdown" class="md-preview"></pre>
            <button type="button" id="copy-md-btn" class="btn-cancel btn-ghost">Copy markdown</button>
          </details>
        </div>
      </div></div>
      <div class="modal-footer"><ul id="abbr-checklist" class="abbr-checklist" aria-live="polite"></ul><div class="form-actions">
          <button type="button" id="cancel-btn" class="btn-cancel">Cancel</button>
          <button type="submit" id="submit-btn" class="btn-submit" disabled>Open GitHub issue form</button>
        </div><div id="form-status" class="form-status" aria-live="polite"></div></div>
      </form>
    </div>
  </div>

  <div id="cards" role="list" aria-live="polite"></div>

    </div>
  </div>

  <div class="howto">
    <h2>How to add a new abbreviation</h2>
    <p>Click the <strong>+ Add Abbreviation</strong> button above and fill in the form. It opens the pre-filled <strong>Add abbreviation</strong> issue form on GitHub for review; once merged, the abbreviation gets its own page (e.g. <code>/abbreviations/rag/</code>) and appears on its category pages (e.g. <code>/abbreviations/category/ai/</code>). After your proposal is approved, it will be added to the site.</p>
    <p><strong>Requirements:</strong></p>
    <ul>
      <li>Abbreviation: 2-15 characters (letters, digits, / + . _ -), e.g. CI/CD, K3s, mTLS</li>
      <li>Tip: press <kbd>/</kbd> to search, click a category chip to filter, use Copy or Export on filtered results</li>
      <li>Categories: comma-separated tags for filtering</li>
      <li>Definition: one clear sentence or short paragraph</li>
    </ul>
    <p>After your PR is merged, the site updates automatically.</p>
  </div>
</div>
