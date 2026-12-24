/**
 * Abbreviations Cheatsheet - client-side interactivity.
 * Search (multi-token, accent-insensitive, highlighted), category sidebar + filter, links to per-abbreviation and per-category SEO pages, copy,
 * expand/collapse, deep links, export, keyboard shortcuts, and the
 * add-abbreviation proposal form (live preview, duplicate check, category
 * suggestions, generated markdown, pre-filled GitHub issue form).
 * Also wires copy buttons on the generated abbreviation pages.
 * No dependencies.
 */
(function () {
  'use strict';

  const GITHUB_REPO = 'Aldo-f/Aldo-f.github.io';
  // Allow real-world forms: CI/CD, K3s, mTLS, RTO/RPO, GitOps, vLLM.
  const ABBR_RE = /^[A-Za-z][A-Za-z0-9/+._-]{1,14}$/;

  const STRINGS = {
    en: {
      all: 'All categories', abbrs: 'abbreviations', defs: 'definitions',
      none: 'No abbreviations found', noneHint: 'Try a different search term or category.',
      clear: 'Clear search & filters', copy: 'Copy', copied: 'Copied!',
      copyTitle: 'Copy abbreviation and definition', expand: 'Expand all',
      collapse: 'Collapse all', exportLabel: 'Export filtered results',
      details: 'Details', detailsTitle: 'Open the page for this abbreviation',
      categoryPage: 'Open category page',
      duplicate: 'This abbreviation already exists — your proposal will be added as an extra definition.',
      duplicateTitle: 'That exact title already exists for this abbreviation.',
      available: 'New abbreviation — not in the cheatsheet yet.',
      invalidAbbr: 'Use 2-15 characters: letters, digits and / + . _ - (e.g. CI/CD, K3s, mTLS).',
      needTitle: 'Please enter a title (min. 3 characters).',
      needCats: 'Please enter at least one category.',
      needDef: 'Please enter a definition (min. 10 characters).',
      opened: 'GitHub issue form opened in a new tab. Review it and click Submit new issue.',
      copyMd: 'Copy markdown', copiedMd: 'Markdown copied!',
      previewEmpty: 'Start typing to preview your card…',
      results: (a, d) => `${a} abbreviations \u00b7 ${d} definitions`,
      checkAbbr: 'Abbreviation format', checkTitle: 'Title', checkCats: 'Category', checkDef: 'Definition (10+ chars)', catsLabel: n => `${n} categories`,
    },
    nl: {
      all: 'Alle categorieën', abbrs: 'afkortingen', defs: 'definities',
      none: 'Geen afkortingen gevonden', noneHint: 'Probeer een andere zoekterm of categorie.',
      clear: 'Wis zoekopdracht & filters', copy: 'Kopieer', copied: 'Gekopieerd!',
      copyTitle: 'Kopieer afkorting en definitie', expand: 'Alles uitklappen',
      collapse: 'Alles inklappen', exportLabel: 'Exporteer gefilterde resultaten',
      details: 'Details', detailsTitle: 'Open de pagina van deze afkorting',
      categoryPage: 'Open categoriepagina',
      duplicate: 'Deze afkorting bestaat al — je voorstel wordt een extra definitie.',
      duplicateTitle: 'Die exacte titel bestaat al voor deze afkorting.',
      available: 'Nieuwe afkorting — nog niet in het overzicht.',
      invalidAbbr: 'Gebruik 2-15 tekens: letters, cijfers en / + . _ - (bijv. CI/CD, K3s, mTLS).',
      needTitle: 'Vul een titel in (min. 3 tekens).',
      needCats: 'Vul minstens één categorie in.',
      needDef: 'Vul een definitie in (min. 10 tekens).',
      opened: 'GitHub-issueformulier geopend in een nieuw tabblad. Controleer en klik op Submit new issue.',
      copyMd: 'Kopieer markdown', copiedMd: 'Markdown gekopieerd!',
      previewEmpty: 'Begin te typen voor een voorbeeld van je kaart…',
      results: (a, d) => `${a} afkortingen \u00b7 ${d} definities`,
      checkAbbr: 'Formaat afkorting', checkTitle: 'Titel', checkCats: 'Categorie', checkDef: 'Definitie (10+ tekens)', catsLabel: n => `${n} categorieën`,
    },
  };

  function normalize(text) {
    return (text || '').toString().normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }
  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text || '';
    return div.innerHTML;
  }
  function pageSlug(text) {
    return normalize(text).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  }
  function slug(abbr) {
    return 'abbr-' + pageSlug(abbr);
  }
  function highlight(text, tokens) {
    let out = escapeHtml(text);
    tokens.filter(t => t.length >= 2).forEach(t => {
      const re = new RegExp('(' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi');
      out = out.replace(re, '<mark>$1</mark>');
    });
    return out;
  }
  function debounce(fn, delay) {
    let id;
    return (...args) => { clearTimeout(id); id = setTimeout(() => fn(...args), delay); };
  }
  async function copyText(text) {
    try { await navigator.clipboard.writeText(text); return true; }
    catch (e) {
      const ta = document.createElement('textarea');
      ta.value = text; document.body.appendChild(ta); ta.select();
      let ok = false;
      try { ok = document.execCommand('copy'); } catch (err) { ok = false; }
      ta.remove();
      return ok;
    }
  }

  // Copy buttons on generated per-abbreviation pages (no cheatsheet here).
  function initCopyButtons() {
    document.querySelectorAll('[data-copy-text]').forEach(btn => {
      btn.addEventListener('click', async () => {
        if (await copyText(btn.dataset.copyText)) {
          const original = btn.textContent;
          btn.textContent = btn.dataset.copiedLabel || 'Copied!';
          setTimeout(() => { btn.textContent = original; }, 1600);
        }
      });
    });
  }

  function init() {
    initCopyButtons();
    const page = document.getElementById('abbreviations-page');
    if (!page) return;
    const lang = (page.dataset.lang || document.documentElement.lang || 'en').startsWith('nl') ? 'nl' : 'en';
    const S = STRINGS[lang];
    const base = lang === 'nl' ? '/nl/abbreviations/' : '/abbreviations/';
    const DATA = (window.ABBREVIATIONS || []).slice()
      .sort((a, b) => a.abbreviation.localeCompare(b.abbreviation, undefined, { sensitivity: 'base' }));

    const searchInput = document.getElementById('search');
    const filterSelect = document.getElementById('filter');
    const cardsContainer = document.getElementById('cards');
    const countBadge = document.getElementById('count-badge');
    const categoryList = document.getElementById('category-list');
    const categorySearch = document.getElementById('category-search');
    const catToggle = document.getElementById('cat-toggle');
    const catSidebar = document.getElementById('cat-sidebar');
    let activeCategory = '';
    const clearBtn = document.getElementById('clear-btn');
    const toggleAllBtn = document.getElementById('toggle-all-btn');
    const exportSelect = document.getElementById('export-select');
    const addBtn = document.getElementById('add-btn');
    const modal = document.getElementById('add-modal');
    const abbrForm = document.getElementById('abbr-form');
    const formStatus = document.getElementById('form-status');
    let lastFocused = null;
    let visible = []; // filtered entries, for export
  let firstRender = true; // definitions visible by default

    // Category counts
    const catCounts = new Map();
    DATA.forEach(a => (a.answers || []).forEach(ans =>
      (ans.categories || []).forEach(c => catCounts.set(c, (catCounts.get(c) || 0) + 1))));
    const categories = [...catCounts.keys()].sort();

    function renderCategories() {
      if (!categoryList) return;
      const q = normalize(categorySearch ? categorySearch.value : '');
      const total = document.getElementById('cat-total');
      if (total) total.textContent = S.catsLabel(categories.length);
      categoryList.innerHTML = '';
      const mk = (value, label, count) => {
        const row = document.createElement('div');
        row.className = 'cat-row' + (activeCategory === value ? ' cat-active' : '');
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'cat-btn';
        b.setAttribute('aria-pressed', String(activeCategory === value));
        b.innerHTML = `<span class="cat-name">${escapeHtml(label)}</span><span class="cat-count">${count}</span>`;
        b.addEventListener('click', () => {
          activeCategory = activeCategory === value ? '' : value;
          if (window.innerWidth <= 900 && catSidebar) {
            catSidebar.classList.remove('open');
            if (catToggle) catToggle.setAttribute('aria-expanded', 'false');
          }
          render();
        });
        row.appendChild(b);
        if (value) {
          const a = document.createElement('a');
          a.className = 'chip-page-link'; a.href = `${base}category/${pageSlug(value)}/`;
          a.textContent = '↗'; a.title = `${S.categoryPage}: ${value}`;
          a.setAttribute('aria-label', `${S.categoryPage}: ${value}`);
          row.appendChild(a);
        }
        categoryList.appendChild(row);
      };
      if (!q) mk('', S.all, DATA.length);
      categories.filter(c => !q || normalize(c).includes(q))
        .forEach(c => mk(c, c, catCounts.get(c)));
    }

    function matches(abbr, ans, tokens, cat) {
      if (cat && !(ans.categories || []).includes(cat)) return false;
      if (!tokens.length) return true;
      const hay = normalize([abbr.abbreviation, ans.title, ans.definition,
        (ans.categories || []).join(' ')].join(' '));
      return tokens.every(t => hay.includes(t));
    }

    // Ranking: exact abbreviation > abbr prefix > title > category > definition.
    function score(abbr, answers, tokens) {
      if (!tokens.length) return 0;
      const q = tokens.join(' '), a = normalize(abbr.abbreviation);
      let sc = a === q ? 1000 : a.startsWith(q) ? 500 : a.includes(q) ? 300 : 0;
      answers.forEach(ans => {
        const t = normalize(ans.title || ''), d = normalize(ans.definition || '');
        if (t === q) sc = Math.max(sc, 400); else if (t.startsWith(q)) sc = Math.max(sc, 250);
        else if (t.includes(q)) sc = Math.max(sc, 150);
        if ((ans.categories || []).some(c => normalize(c).includes(q))) sc = Math.max(sc, 50);
        if (d.includes(q)) sc = Math.max(sc, 10);
      });
      return sc;
    }
    // All filters live in the URL so a copied link reopens the same view:
    // ?query=<search>&category=<active category>&category_query=<sidebar search>
    function syncUrl() {
      const url = new URL(location.href);
      const set = (name, value) => {
        if (value) url.searchParams.set(name, value); else url.searchParams.delete(name);
      };
      set('query', searchInput ? searchInput.value.trim() : '');
      set('category', activeCategory);
      set('category_query', categorySearch ? categorySearch.value.trim() : '');
      // Drop short aliases accepted on load; canonical names above win.
      url.searchParams.delete('q');
      url.searchParams.delete('cat');
      history.replaceState(null, '', url.pathname + url.search + url.hash);
    }
    // Read filters from the URL (initial load + back/forward navigation).
    // Unknown categories are ignored (and removed by syncUrl on render).
    function applyUrlFilters() {
      const params = new URLSearchParams(location.search);
      const q = params.get('query') ?? params.get('q') ?? '';
      if (searchInput) searchInput.value = q.trim();
      const wanted = normalize(params.get('category') ?? params.get('cat') ?? '');
      activeCategory = categories.find(c =>
        normalize(c) === wanted || pageSlug(c) === pageSlug(wanted)) || '';
      const cq = params.get('category_query') ?? '';
      if (categorySearch) categorySearch.value = cq.trim();
    }
    function render() {
      syncUrl();
      const tokens = normalize(searchInput ? searchInput.value : '').split(/\s+/).filter(Boolean);
      const cat = activeCategory;
      const openIds = new Set([...cardsContainer.querySelectorAll('.card.open')].map(c => c.id));
      cardsContainer.innerHTML = '';
      const frag = document.createDocumentFragment();
      visible = [];
      let totalAnswers = 0;

      const ranked = DATA.map(abbr => {
        const answers = (abbr.answers || []).filter(ans => matches(abbr, ans, tokens, cat))
          .sort((a, b) => (a.title || '').localeCompare(b.title || ''));
        return { abbr, answers, sc: score(abbr, answers, tokens) };
      }).filter(x => x.answers.length)
        .sort((x, y) => y.sc - x.sc || x.abbr.abbreviation.localeCompare(y.abbr.abbreviation));
      ranked.forEach(({ abbr, answers }) => {
        visible.push({ abbreviation: abbr.abbreviation, answers });
        totalAnswers += answers.length;

        const card = document.createElement('article');
        card.className = 'card';
        card.setAttribute('role', 'listitem');
        card.id = slug(abbr.abbreviation);
        // Auto-open when searching/filtering or deep-linked, keep manual state otherwise.
        if (firstRender || tokens.length || cat || openIds.has(card.id) ||
            location.hash === '#' + card.id) card.classList.add('open');

        const header = document.createElement('div');
        header.className = 'card-header';
        const toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.className = 'card-toggle';
        toggle.setAttribute('aria-expanded', String(card.classList.contains('open')));
        toggle.setAttribute('aria-controls', card.id + '-body');
        toggle.title = answers.map(a => a.title).join(' · ');
        toggle.innerHTML = `<span class="abbr">${highlight(abbr.abbreviation, tokens)}</span>` +
          `<span class="card-titles">${escapeHtml(answers.map(a => a.title).join(' · '))}</span>` +
          `<span class="arrow" aria-hidden="true">▼</span>`;
        toggle.addEventListener('click', () => {
          const open = card.classList.toggle('open');
          toggle.setAttribute('aria-expanded', String(open));
          history.replaceState(null, '', open ? '#' + card.id : location.pathname + location.search);
        });

        const details = document.createElement('a');
        details.className = 'details-link';
        details.href = `${base}${abbr.slug || pageSlug(abbr.abbreviation)}/`;
        details.textContent = `${S.details} →`;
        details.title = `${S.detailsTitle}: ${abbr.abbreviation}`;

        const copyBtn = document.createElement('button');
        copyBtn.type = 'button';
        copyBtn.className = 'copy-btn';
        copyBtn.textContent = S.copy;
        copyBtn.title = S.copyTitle;
        copyBtn.setAttribute('aria-label', `${S.copyTitle}: ${abbr.abbreviation}`);
        copyBtn.addEventListener('click', async () => {
          const text = answers.map(a =>
            `${abbr.abbreviation} — ${a.title}: ${a.definition}`).join('\n');
          if (await copyText(text)) {
            copyBtn.textContent = S.copied;
            setTimeout(() => { copyBtn.textContent = S.copy; }, 1600);
          }
        });
        header.append(toggle, details, copyBtn);

        const body = document.createElement('div');
        body.className = 'card-body';
        body.id = card.id + '-body';
        answers.forEach(a => {
          const el = document.createElement('div');
          el.className = 'answer';
          el.innerHTML = `<h2>${highlight(a.title || '', tokens)}</h2>` +
            `<div class="tags">${(a.categories || []).map(c =>
              `<a class="tag" href="${base}category/${pageSlug(c)}/" title="${escapeHtml(S.categoryPage)}: ${escapeHtml(c)}">${escapeHtml(c)}</a>`).join('')}</div>` +
            `<p class="definition">${highlight(a.definition || '', tokens)}</p>`;
          body.appendChild(el);
        });
        card.append(header, body);
        frag.appendChild(card);
      });

      cardsContainer.appendChild(frag);
      firstRender = false;
  if (toggleAllBtn) {
    const allOpen = visible.length > 0 &&
      cardsContainer.querySelectorAll('.card:not(.open)').length === 0;
    toggleAllBtn.textContent = allOpen ? S.collapse : S.expand;
  }
  if (countBadge) countBadge.textContent = S.results(visible.length, totalAnswers);
      if (clearBtn) clearBtn.hidden = !(tokens.length || cat || (categorySearch && categorySearch.value.trim()));
      renderCategories();

      if (!visible.length) {
        cardsContainer.innerHTML =
          `<div class="no-results"><div class="icon" aria-hidden="true">🔍</div>` +
          `<p><strong>${escapeHtml(S.none)}</strong></p><p>${escapeHtml(S.noneHint)}</p></div>`;
      }
      if (location.hash) {
        const target = document.getElementById(location.hash.slice(1));
        if (target) target.scrollIntoView({ block: 'start' });
      }
    }

    // Export filtered results as JSON / CSV / Markdown download.
    function doExport(format) {
      let content, type, ext;
      if (format === 'json') {
        content = JSON.stringify(visible, null, 2); type = 'application/json'; ext = 'json';
      } else if (format === 'csv') {
        const cell = v => '"' + String(v || '').replace(/"/g, '""') + '"';
        const rows = [['abbreviation', 'title', 'categories', 'definition']];
        visible.forEach(a => a.answers.forEach(ans => rows.push(
          [a.abbreviation, ans.title, (ans.categories || []).join('; '), ans.definition])));
        content = rows.map(r => r.map(cell).join(',')).join('\n'); type = 'text/csv'; ext = 'csv';
      } else {
        content = visible.map(a => `## ${a.abbreviation}\n` + a.answers.map(ans =>
          `### ${ans.title}\n**Category:** ${(ans.categories || []).join(', ')}\n**Definition:** ${ans.definition}`).join('\n\n')).join('\n\n');
        type = 'text/markdown'; ext = 'md';
      }
      const url = URL.createObjectURL(new Blob([content], { type }));
      const a = document.createElement('a');
      a.href = url; a.download = `abbreviations.${ext}`; a.click();
      URL.revokeObjectURL(url);
    }

    // ---- Add Abbreviation modal: preview, live validation, markdown ----
    const fields = {
      abbr: document.getElementById('abbr-abbreviation'),
      title: document.getElementById('abbr-title'),
      cats: document.getElementById('abbr-categories'),
      def: document.getElementById('abbr-definition'),
      source: document.getElementById('abbr-source'),
    };
    const preview = document.getElementById('abbr-preview');
    const mdPreview = document.getElementById('abbr-markdown');
    const dupHint = document.getElementById('abbr-duplicate-hint');
    const catSuggestions = document.getElementById('cat-suggestions');
    const copyMdBtn = document.getElementById('copy-md-btn');

    function formValues() {
      return {
        abbreviation: (fields.abbr ? fields.abbr.value : '').trim(),
        title: (fields.title ? fields.title.value : '').trim(),
        cats: (fields.cats ? fields.cats.value : '')
          .split(',').map(c => c.trim().toLowerCase()).filter(Boolean),
        definition: (fields.def ? fields.def.value : '').trim(),
        source: (fields.source ? fields.source.value : '').trim(),
      };
    }
    function entryMarkdown(v) {
      return `---\nabbreviation: ${v.abbreviation || 'NEW_ABBREVIATION'}\n---\n` +
        `## ${v.title || 'Full Name'}\n` +
        `**Category:** ${v.cats.join(', ') || 'software-engineering'}\n` +
        `**Definition:** ${v.definition || 'A short description…'}\n`;
    }
    function findExisting(abbreviation) {
      return DATA.find(a => normalize(a.abbreviation) === normalize(abbreviation));
    }
    function updatePreview() {
      if (!preview && !mdPreview && !dupHint) return;
      const v = formValues();
      const checklist = document.getElementById('abbr-checklist');
      if (checklist) {
        const items = [[ABBR_RE.test(v.abbreviation), S.checkAbbr],
          [v.title.length >= 3, S.checkTitle], [v.cats.length > 0, S.checkCats],
          [v.definition.length >= 10, S.checkDef]];
        const submitBtn = document.getElementById('submit-btn'); if (submitBtn) submitBtn.disabled = !items.every(([ok]) => ok);
        checklist.innerHTML = items.map(([ok, label]) =>
          `<li class="${ok ? 'ok' : ''}">${ok ? '✓' : '○'} ${escapeHtml(label)}</li>`).join('');
      }
      document.querySelectorAll('[data-count-for]').forEach(el => {
        const input = document.getElementById(el.dataset.countFor);
        el.textContent = input && input.value ? `${input.value.length}` : '';
      });
      try { localStorage.setItem('abbr-draft-' + lang, JSON.stringify(v)); } catch (e) {}
      if (dupHint) {
        const existing = v.abbreviation ? findExisting(v.abbreviation) : null;
        if (!v.abbreviation) { dupHint.textContent = ''; dupHint.className = 'hint'; }
        else if (!ABBR_RE.test(v.abbreviation)) {
          dupHint.textContent = S.invalidAbbr; dupHint.className = 'hint hint-error';
        } else if (existing) {
          const sameTitle = v.title && existing.answers.some(
            a => normalize(a.title) === normalize(v.title));
          dupHint.textContent = sameTitle ? S.duplicateTitle : S.duplicate;
          dupHint.className = 'hint hint-warn';
        } else {
          dupHint.textContent = S.available; dupHint.className = 'hint hint-ok';
        }
      }
      if (preview) {
        if (!v.abbreviation && !v.title && !v.definition) {
          preview.innerHTML = `<p class="preview-empty">${escapeHtml(S.previewEmpty)}</p>`;
        } else {
          preview.innerHTML =
            `<article class="card open preview-card"><div class="card-header">` +
            `<span class="abbr">${escapeHtml(v.abbreviation || '???')}</span>` +
            `<span class="card-titles">${escapeHtml(v.title)}</span></div>` +
            `<div class="card-body"><div class="answer">` +
            `<div class="tags">${v.cats.map(c =>
              `<span class="tag">${escapeHtml(c)}</span>`).join('')}</div>` +
            `<p class="definition">${escapeHtml(v.definition)}</p>` +
            `</div></div></article>`;
        }
      }
      if (mdPreview) mdPreview.textContent = entryMarkdown(v);
      if (catSuggestions) {
        const typed = fields.cats ? fields.cats.value.split(',').pop().trim().toLowerCase() : '';
        const chosen = new Set(v.cats);
        const pool = categories.filter(c => !chosen.has(c));
        const suggested = (typed
          ? pool.filter(c => c.includes(typed))
          : pool.slice().sort((a, b) => catCounts.get(b) - catCounts.get(a))
        ).slice(0, 8);
        catSuggestions.innerHTML = '';
        suggested.forEach(c => {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'chip chip-suggest';
          b.textContent = `+ ${c} (${catCounts.get(c)})`;
          b.addEventListener('click', () => {
            const current = formValues().cats;
            if (!current.includes(c)) current.push(c);
            fields.cats.value = current.join(', ') + ', ';
            fields.cats.focus();
            updatePreview();
          });
          catSuggestions.appendChild(b);
        });
      }
    }
    Object.values(fields).forEach(input => {
      if (input) input.addEventListener('input', () => {
        input.removeAttribute('aria-invalid');
        updatePreview();
      });
    });
    if (copyMdBtn) copyMdBtn.addEventListener('click', async () => {
      if (await copyText(entryMarkdown(formValues()))) {
        copyMdBtn.textContent = S.copiedMd;
        setTimeout(() => { copyMdBtn.textContent = S.copyMd; }, 1600);
      }
    });

    function openModal() {
      if (!modal) return;
      lastFocused = document.activeElement;
      document.dispatchEvent(new CustomEvent('site:modal-open'));
      modal.hidden = false;
      document.body.style.overflow = 'hidden';
      try {
        const draft = JSON.parse(localStorage.getItem('abbr-draft-' + lang) || 'null');
        if (draft && fields.abbr && !fields.abbr.value) {
          fields.abbr.value = draft.abbreviation || ''; fields.title.value = draft.title || '';
          fields.cats.value = (draft.cats || []).join(', ');
          fields.def.value = draft.definition || '';
          if (fields.source) fields.source.value = draft.source || '';
        }
      } catch (e) {}
      updatePreview();
      if (fields.abbr) fields.abbr.focus();
    }
    function closeModal() {
      if (!modal) return;
      modal.hidden = true;
      document.body.style.overflow = '';
      if (lastFocused) lastFocused.focus();
    }
    function showStatus(message, type) {
      if (!formStatus) return;
      formStatus.textContent = message;
      formStatus.className = 'form-status ' + type;
    }
    function handleSubmit(e) {
      e.preventDefault();
      const v = formValues();
      const fail = (msg, input) => {
        showStatus(msg, 'error'); input.focus();
        input.setAttribute('aria-invalid', 'true');
      };
      Object.values(fields).forEach(i => { if (i) i.removeAttribute('aria-invalid'); });
      if (!ABBR_RE.test(v.abbreviation)) return fail(S.invalidAbbr, fields.abbr);
      if (v.title.length < 3) return fail(S.needTitle, fields.title);
      if (!v.cats.length) return fail(S.needCats, fields.cats);
      if (v.definition.length < 10) return fail(S.needDef, fields.def);

      // Pre-fill the "Add abbreviation" issue form (.github/ISSUE_TEMPLATE/abbreviation.yml).
      const params = new URLSearchParams({
        template: 'abbreviation.yml',
        title: `[Abbreviation] ${v.abbreviation} — ${v.title}`,
        abbreviation: v.abbreviation,
        full_name: v.title,
        categories: v.cats.join(', '),
        definition: v.definition,
        source: v.source,
      });
      window.open(`https://github.com/${GITHUB_REPO}/issues/new?${params}`,
        '_blank', 'noopener');
      try { localStorage.removeItem('abbr-draft-' + lang); } catch (e) {}
      const duplicate = !!findExisting(v.abbreviation);
      showStatus((duplicate ? S.duplicate + ' ' : '') + S.opened, 'success');
    }

    const debounced = debounce(render, 120);
    if (searchInput) searchInput.addEventListener('input', debounced);
    if (categorySearch) categorySearch.addEventListener('input', () => { syncUrl(); renderCategories(); });
    if (catToggle && catSidebar) catToggle.addEventListener('click', () => {
      const open = catSidebar.classList.toggle('open');
      catToggle.setAttribute('aria-expanded', String(open));
      if (open && categorySearch) categorySearch.focus();
    });
    if (clearBtn) clearBtn.addEventListener('click', () => {
      if (searchInput) searchInput.value = '';
      if (categorySearch) categorySearch.value = '';
      activeCategory = '';
      render();
      if (searchInput) searchInput.focus();
    });
    if (toggleAllBtn) toggleAllBtn.addEventListener('click', () => {
      const cards = [...cardsContainer.querySelectorAll('.card')];
      const open = cards.some(c => !c.classList.contains('open'));
      cards.forEach(c => {
        c.classList.toggle('open', open);
        const t = c.querySelector('.card-toggle');
        if (t) t.setAttribute('aria-expanded', String(open));
      });
      toggleAllBtn.textContent = open ? S.collapse : S.expand;
    });
    if (exportSelect) exportSelect.addEventListener('change', () => {
      if (exportSelect.value) doExport(exportSelect.value);
      exportSelect.value = '';
    });
    if (addBtn) addBtn.addEventListener('click', openModal);
    if (modal) {
      const overlay = modal.querySelector('.modal-overlay');
      if (overlay) overlay.addEventListener('click', closeModal);
      const closeBtn = document.getElementById('modal-close');
      if (closeBtn) closeBtn.addEventListener('click', closeModal);
      const cancel = document.getElementById('cancel-btn');
      if (cancel) cancel.addEventListener('click', () => {
        closeModal();
        if (abbrForm) abbrForm.reset();
        showStatus('', '');
        updatePreview();
      });
      modal.addEventListener('keydown', e => {
        if (e.key === 'Escape') closeModal();
        if (e.key === 'Tab') { // focus trap
          const focusable = [...modal.querySelectorAll('button, input, textarea, select, a[href]')]
            .filter(el => !el.disabled && el.offsetParent !== null);
          if (!focusable.length) return;
          const first = focusable[0], last = focusable[focusable.length - 1];
          if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
          else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
        }
      });
    }
    if (abbrForm) abbrForm.addEventListener('submit', handleSubmit);

    // Keyboard: "/" focuses search, Escape clears it.
    document.addEventListener('keydown', e => {
      const tag = (document.activeElement || {}).tagName;
      if (e.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(tag || '') && searchInput) {
        e.preventDefault(); searchInput.focus(); searchInput.select();
      }
      if (e.key === 'Escape' && document.activeElement === searchInput && searchInput.value) {
        searchInput.value = ''; render();
      }
    });
    window.addEventListener('hashchange', render);
    window.addEventListener('popstate', () => { applyUrlFilters(); render(); });

    const searchDialog = document.querySelector('.md-search[role="dialog"]');
    if (searchDialog && !searchDialog.getAttribute('aria-label'))
      searchDialog.setAttribute('aria-label', lang === 'nl' ? 'Zoeken' : 'Search');
    document.querySelectorAll('.md-nav__button img, .md-header__button.md-logo img')
      .forEach(img => { img.width = 48; img.height = 48; });
    // Pre-fill every filter from the URL deep link so render() filters on load.
    applyUrlFilters();
    render();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
