---
title: Afkortingen Overzicht
description: Doorzoekbaar overzicht van technische afkortingen (DRY, YAGNI, TDD, RAG, CI/CD, mTLS…) met definities, categorieën en een eigen pagina per afkorting.
---
<div id="abbreviations-page" data-lang="nl">
  <header class="page-header">
    <p class="subtitle">
      DRY, YAGNI, TDD, SDD — en meer.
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
        placeholder="Zoek…  ( / om te focussen )"
        aria-label="Zoek afkortingen"
        autocomplete="off"
      >
    </div>
    <button id="cat-toggle" class="tool-btn cat-toggle" type="button" aria-expanded="false" aria-controls="cat-sidebar">Categorieën</button>
    <button id="clear-btn" class="tool-btn" type="button" hidden>Wis</button>
    <button id="toggle-all-btn" class="tool-btn" type="button">Alles uitklappen</button>
    <select id="export-select" class="filter export-select" aria-label="Exporteer gefilterde resultaten">
      <option value="">Exporteer…</option>
      <option value="json">JSON</option>
      <option value="csv">CSV</option>
      <option value="md">Markdown</option>
    </select>
    <button
      id="add-btn"
      class="add-btn"
      type="button"
      aria-label="Voeg afkorting toe"
    ><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg> Voeg Afkorting Toe</button>
  </div>

  <div class="abbr-layout">
    <aside id="cat-sidebar" class="cat-sidebar" aria-label="Categorieën">
      <div class="cat-sidebar-head"><strong>Categorieën</strong><span id="cat-total" class="cat-total"></span></div>
      <input type="search" id="category-search" class="cat-search" placeholder="Zoek categorie…" aria-label="Zoek categorieën" autocomplete="off">
      <nav id="category-list" class="category-list" aria-label="Filter op categorie"></nav>
    </aside>
    <div class="abbr-main">


  <!-- Add Abbreviation Modal -->
  <div id="add-modal" class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title" hidden>
    <div class="modal-overlay"></div>
    <div class="modal-content">
      <form id="abbr-form" novalidate>
      <div class="modal-header"><div><h2 id="modal-title">Voeg Afkorting Toe</h2><p class="modal-subtitle">Stel een term voor — opent een vooraf ingevuld GitHub-issue ter beoordeling.</p></div><button type="button" id="modal-close" class="modal-close" aria-label="Sluiten">×</button></div>
      <div class="modal-body"><div class="form-grid">
        <div class="form-group">
          <div class="label-row"><label for="abbr-abbreviation">Afkorting</label><span class="char-count" data-count-for="abbr-abbreviation"></span></div>
          <input type="text" id="abbr-abbreviation" name="abbreviation" required
                 maxlength="15"
                 placeholder="bijv. OOM, TDD, CI/CD"
                 title="2-15 tekens: letters, cijfers en / + . _ -"
                 aria-describedby="abbr-hint">
          <span id="abbr-hint" class="hint">2-15 tekens, bijv. OOM, CI/CD, K3s, mTLS</span>
          <span id="abbr-duplicate-hint" class="hint" aria-live="polite"></span>
        </div>
        <div class="form-group">
          <div class="label-row"><label for="abbr-title">Titel</label><span class="char-count" data-count-for="abbr-title"></span></div>
          <input type="text" id="abbr-title" name="title" required
                 placeholder="bijv. Out of Memory"></div>
        <div class="form-group field-wide">
          <div class="label-row"><label for="abbr-categories">Categorieën</label><span class="char-count" data-count-for="abbr-categories"></span></div>
          <input type="text" id="abbr-categories" name="categories" required
                 placeholder="bijv. kubernetes, infrastructure, reliability">
          <span class="hint">Komma-gescheiden tags — klik een suggestie om toe te voegen</span>
          <div id="cat-suggestions" class="cat-suggestions" role="group" aria-label="Voorgestelde categorieën"></div>
        </div>
        <div class="form-group field-wide">
          <div class="label-row"><label for="abbr-definition">Definitie</label><span class="char-count" data-count-for="abbr-definition"></span></div>
          <textarea id="abbr-definition" name="definition" required rows="4"
                    placeholder="Een duidelijke, beknopte definitie..."></textarea>
        </div>
        <div class="form-group field-wide">
          <div class="label-row"><label for="abbr-source">Bron (optioneel)</label><span class="char-count" data-count-for="abbr-source"></span></div>
          <input type="url" id="abbr-source" name="source" placeholder="https://…">
        </div>
        <div class="form-group field-wide preview-section">
          <div class="label-row"><label>Voorbeeld</label></div>
          <div id="abbr-preview" aria-live="polite"></div>
          <details class="md-details">
            <summary>Gegenereerde markdown (abbreviations/&lt;ABBR&gt;.md)</summary>
            <pre id="abbr-markdown" class="md-preview"></pre>
            <button type="button" id="copy-md-btn" class="btn-cancel btn-ghost">Kopieer markdown</button>
          </details>
        </div>
      </div></div>
      <div class="modal-footer"><ul id="abbr-checklist" class="abbr-checklist" aria-live="polite"></ul><div class="form-actions">
          <button type="button" id="cancel-btn" class="btn-cancel">Annuleer</button>
          <button type="submit" id="submit-btn" class="btn-submit" disabled>Open GitHub-issueformulier</button>
        </div><div id="form-status" class="form-status" aria-live="polite"></div></div>
      </form>
    </div>
  </div>

  <div id="cards" role="list" aria-live="polite"></div>

    </div>
  </div>

  <div class="howto">
    <h2>Hoe een nieuwe afkorting toevoegen</h2>
    <ol>
      <li>
        <strong>Maak een nieuw <code>.md</code> bestand</strong> genaamd naar de afkorting:
        <code>MYABBR.md</code> (bijv. <code>FOMO.md</code>).
      </li>
      <li>
        <strong>Front-matter</strong> — één verplichte sleutel:
        <pre><code>---
abbreviation: FOMO
---</code></pre>
      </li>
      <li>
        <strong>Voeg je antwoord(en) toe</strong>, elk als een <code>##</code> kop met verplichte metadata:
        <pre><code>## Fear of Missing Out
**Category:** psychology, marketing
**Definition:** A feeling that others are experiencing something better than you.</code></pre>
      </li>
      <li>
        <strong>Categorieën</strong> zijn komma-gescheiden tags; dezelfde namen in verschillende bestanden produceren filter-opties.
      </li>
      <li>
        <strong>Opslaan</strong> en rebuild; de entry verschijnt alfabetisch.
      </li>
    </ol>
    <p>
      <a href="https://github.com/Aldo-f/Aldo-f.github.io/issues/new?template=abbreviation.yml" target="_blank" rel="noopener">
        GitHub shortcut: open het Add abbreviation-issueformulier
      </a>
    </p>
  </div>
</div>