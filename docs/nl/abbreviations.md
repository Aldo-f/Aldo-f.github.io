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
      <span class="search-icon" aria-hidden="true">🔍</span>
      <input
        type="search"
        id="search"
        class="search"
        placeholder="Zoek…  ( / om te focussen )"
        aria-label="Zoek afkortingen"
        autocomplete="off"
      >
    </div>
    <select id="filter" class="filter" aria-label="Filter op categorie">
      <option value="">Alle categorieën</option>
    </select>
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
    >+ Voeg Afkorting Toe</button>
  </div>

  <div id="category-chips" class="category-chips" role="group" aria-label="Filter op categorie"></div>


  <!-- Add Abbreviation Modal -->
  <div id="add-modal" class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title" hidden>
    <div class="modal-overlay"></div>
    <div class="modal-content">
      <h2 id="modal-title">Voeg Afkorting Toe</h2>
      <form id="abbr-form" novalidate>
        <div class="form-group">
          <label for="abbr-abbreviation">Afkorting</label>
          <input type="text" id="abbr-abbreviation" name="abbreviation" required
                 maxlength="15"
                 placeholder="bijv. OOM, TDD, CI/CD"
                 title="2-15 tekens: letters, cijfers en / + . _ -"
                 aria-describedby="abbr-hint">
          <span id="abbr-hint" class="hint">2-15 tekens, bijv. OOM, CI/CD, K3s, mTLS</span>
          <span id="abbr-duplicate-hint" class="hint" aria-live="polite"></span>
        </div>
        <div class="form-group">
          <label for="abbr-title">Titel</label>
          <input type="text" id="abbr-title" name="title" required
                 placeholder="bijv. Out of Memory">
        </div>
        <div class="form-group">
          <label for="abbr-categories">Categorieën</label>
          <input type="text" id="abbr-categories" name="categories" required
                 placeholder="bijv. kubernetes, infrastructure, reliability">
          <span class="hint">Komma-gescheiden tags — klik een suggestie om toe te voegen</span>
          <div id="cat-suggestions" class="cat-suggestions" role="group" aria-label="Voorgestelde categorieën"></div>
        </div>
        <div class="form-group">
          <label for="abbr-definition">Definitie</label>
          <textarea id="abbr-definition" name="definition" required rows="3"
                    placeholder="Een duidelijke, beknopte definitie..."></textarea>
        </div>
        <div class="form-group">
          <label>Voorbeeld</label>
          <div id="abbr-preview" aria-live="polite"></div>
          <details class="md-details">
            <summary>Gegenereerde markdown (abbreviations/&lt;ABBR&gt;.md)</summary>
            <pre id="abbr-markdown" class="md-preview"></pre>
            <button type="button" id="copy-md-btn" class="btn-cancel">Kopieer markdown</button>
          </details>
        </div>
        <div class="form-actions">
          <button type="button" id="cancel-btn" class="btn-cancel">Annuleer</button>
          <button type="submit" id="submit-btn" class="btn-submit">Open GitHub-issueformulier</button>
        </div>
        <div id="form-status" class="form-status" aria-live="polite"></div>
      </form>
    </div>
  </div>

  <div id="cards" role="list" aria-live="polite"></div>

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