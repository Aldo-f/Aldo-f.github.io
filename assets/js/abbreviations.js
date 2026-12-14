/**
 * Abbreviations Cheatsheet - client-side interactivity.
 * Search (multi-token, accent-insensitive, highlighted), category chips +
 * filter, copy, expand/collapse, deep links, export, keyboard shortcuts,
 * add-abbreviation proposal form. No dependencies.
 */
(function () {
  'use strict';

  const GITHUB_REPO = 'Aldo-f/Aldo-f.github.io';
  const ISSUE_LABEL = 'abbreviation-proposal';
  // Allow real-world forms: CI/CD, K3s, mTLS, RTO/RPO, GitOps, vLLM.
  const ABBR_RE = /^[A-Za-z][A-Za-z0-9/+._-]{1,14}$/;

  const STRINGS = {
    en: {
      all: 'All categories', abbrs: 'abbreviations', defs: 'definitions',
      none: 'No abbreviations found', noneHint: 'Try a different search term or category.',
      clear: 'Clear search & filters', copy: 'Copy', copied: 'Copied!',
      copyTitle: 'Copy abbreviation and definition', expand: 'Expand all',
      collapse: 'Collapse all', exportLabel: 'Export filtered results',
      duplicate: 'This abbreviation already exists — your proposal will be added as an extra definition.',
      invalidAbbr: 'Use 2-15 characters: letters, digits and / + . _ - (e.g. CI/CD, K3s, mTLS).',
      needTitle: 'Please enter a title.', needCats: 'Please enter at least one category.',
      needDef: 'Please enter a definition.',
      opened: 'Issue opened in a new tab. Review it and click Submit new issue on GitHub.',
      results: (a, d) => `${a} abbreviations, ${d} definitions shown`,
    },
    nl: {
      all: 'Alle categorieën', abbrs: 'afkortingen', defs: 'definities',
      none: 'Geen afkortingen gevonden', noneHint: 'Probeer een andere zoekterm of categorie.',
      clear: 'Wis zoekopdracht & filters', copy: 'Kopieer', copied: 'Gekopieerd!',
      copyTitle: 'Kopieer afkorting en definitie', expand: 'Alles uitklappen',
      collapse: 'Alles inklappen', exportLabel: 'Exporteer gefilterde resultaten',
      duplicate: 'Deze afkorting bestaat al — je voorstel wordt een extra definitie.',
      invalidAbbr: 'Gebruik 2-15 tekens: letters, cijfers en / + . _ - (bijv. CI/CD, K3s, mTLS).',
      needTitle: 'Vul een titel in.', needCats: 'Vul minstens één categorie in.',
      needDef: 'Vul een definitie in.',
      opened: 'Issue geopend in een nieuw tabblad. Controleer en klik op Submit new issue op GitHub.',
      results: (a, d) => `${a} afkortingen, ${d} definities getoond`,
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
  function slug(abbr) {
    return 'abbr-' + normalize(abbr).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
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

  function init() {
    const page = document.getElementById('abbreviations-page');
    if (!page) return;
    const lang = (page.dataset.lang || document.documentElement.lang || 'en').startsWith('nl') ? 'nl' : 'en';
    const S = STRINGS[lang];
    const DATA = (window.ABBREVIATIONS || []).slice()
      .sort((a, b) => a.abbreviation.localeCompare(b.abbreviation, undefined, { sensitivity: 'base' }));

    const searchInput = document.getElementById('search');
    const filterSelect = document.getElementById('filter');
    const cardsContainer = document.getElementById('cards');
    const countBadge = document.getElementById('count-badge');
    const chipsContainer = document.getElementById('category-chips');
    const clearBtn = document.getElementById('clear-btn');
    const toggleAllBtn = document.getElementById('toggle-all-btn');
    const exportSelect = document.getElementById('export-select');
    const addBtn = document.getElementById('add-btn');
    const modal = document.getElementById('add-modal');
    const abbrForm = document.getElementById('abbr-form');
    const formStatus = document.getElementById('form-status');
    let lastFocused = null;
    let visible = []; // filtered entries, for export

    // Category counts
    const catCounts = new Map();
    DATA.forEach(a => (a.answers || []).forEach(ans =>
      (ans.categories || []).forEach(c => catCounts.set(c, (catCounts.get(c) || 0) + 1))));
    const categories = [...catCounts.keys()].sort();

    if (filterSelect) {
      filterSelect.innerHTML = `<option value="">${escapeHtml(S.all)}</option>` +
        categories.map(c => `<option value="${escapeHtml(c)}">${escapeHtml(c)} (${catCounts.get(c)})</option>`).join('');
    }
    function renderChips() {
      if (!chipsContainer) return;
      const active = filterSelect ? filterSelect.value : '';
      chipsContainer.innerHTML = '';
      const mk = (value, label) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'chip' + (active === value ? ' chip-active' : '');
        b.textContent = label;
        b.setAttribute('aria-pressed', String(active === value));
        b.addEventListener('click', () => {
          if (filterSelect) filterSelect.value = active === value ? '' : value;
          render();
        });
        chipsContainer.appendChild(b);
      };
      mk('', S.all);
      categories.forEach(c => mk(c, `${c} (${catCounts.get(c)})`));
    }

    function matches(abbr, ans, tokens, cat) {
      if (cat && !(ans.categories || []).includes(cat)) return false;
      if (!tokens.length) return true;
      const hay = normalize([abbr.abbreviation, ans.title, ans.definition,
        (ans.categories || []).join(' ')].join(' '));
      return tokens.every(t => hay.includes(t));
    }

    function render() {
      const tokens = normalize(searchInput ? searchInput.value : '').split(/\s+/).filter(Boolean);
      const cat = filterSelect ? filterSelect.value : '';
      const openIds = new Set([...cardsContainer.querySelectorAll('.card.open')].map(c => c.id));
      cardsContainer.innerHTML = '';
      visible = [];
      let totalAnswers = 0;

      DATA.forEach(abbr => {
        const answers = (abbr.answers || []).filter(ans => matches(abbr, ans, tokens, cat))
          .sort((a, b) => (a.title || '').localeCompare(b.title || ''));
        if (!answers.length) return;
        visible.push({ abbreviation: abbr.abbreviation, answers });
        totalAnswers += answers.length;

        const card = document.createElement('article');
        card.className = 'card';
        card.id = slug(abbr.abbreviation);
        // Auto-open when searching/filtering or deep-linked, keep manual state otherwise.
        if (tokens.length || cat || openIds.has(card.id) ||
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

        const copyBtn = document.createElement('button');
        copyBtn.type = 'button';
        copyBtn.className = 'copy-btn';
        copyBtn.textContent = S.copy;
        copyBtn.title = S.copyTitle;
        copyBtn.setAttribute('aria-label', `${S.copyTitle}: ${abbr.abbreviation}`);
        copyBtn.addEventListener('click', async () => {
          const text = answers.map(a =>
            `${abbr.abbreviation} — ${a.title}: ${a.definition}`).join('\n');
          try { await navigator.clipboard.writeText(text); }
          catch (e) {
            const ta = document.createElement('textarea');
            ta.value = text; document.body.appendChild(ta); ta.select();
            document.execCommand('copy'); ta.remove();
          }
          copyBtn.textContent = S.copied;
          setTimeout(() => { copyBtn.textContent = S.copy; }, 1600);
        });
        header.append(toggle, copyBtn);

        const body = document.createElement('div');
        body.className = 'card-body';
        body.id = card.id + '-body';
        answers.forEach(a => {
          const el = document.createElement('div');
          el.className = 'answer';
          el.innerHTML = `<h3>${highlight(a.title || '', tokens)}</h3>` +
            `<div class="tags">${(a.categories || []).map(c =>
              `<button type="button" class="tag" data-cat="${escapeHtml(c)}">${escapeHtml(c)}</button>`).join('')}</div>` +
            `<p class="definition">${highlight(a.definition || '', tokens)}</p>`;
          el.querySelectorAll('.tag').forEach(tag => tag.addEventListener('click', () => {
            if (filterSelect) filterSelect.value = tag.dataset.cat;
            render();
          }));
          body.appendChild(el);
        });
        card.append(header, body);
        cardsContainer.appendChild(card);
      });

      if (countBadge) countBadge.textContent = S.results(visible.length, totalAnswers);
      if (clearBtn) clearBtn.hidden = !(tokens.length || cat);
      renderChips();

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

    // Modal with focus trap
    function openModal() {
      if (!modal) return;
      lastFocused = document.activeElement;
      modal.hidden = false;
      document.body.style.overflow = 'hidden';
      const input = document.getElementById('abbr-abbreviation');
      if (input) input.focus();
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
      const abbrInput = document.getElementById('abbr-abbreviation');
      const titleInput = document.getElementById('abbr-title');
      const catsInput = document.getElementById('abbr-categories');
      const defInput = document.getElementById('abbr-definition');
      const abbreviation = (abbrInput.value || '').trim();
      const title = (titleInput.value || '').trim();
      const cats = (catsInput.value || '').split(',').map(c => c.trim().toLowerCase()).filter(Boolean);
      const definition = (defInput.value || '').trim();
      const fail = (msg, input) => { showStatus(msg, 'error'); input.focus(); input.setAttribute('aria-invalid', 'true'); };
      [abbrInput, titleInput, catsInput, defInput].forEach(i => i.removeAttribute('aria-invalid'));
      if (!ABBR_RE.test(abbreviation)) return fail(S.invalidAbbr, abbrInput);
      if (title.length < 3) return fail(S.needTitle, titleInput);
      if (!cats.length) return fail(S.needCats, catsInput);
      if (definition.length < 10) return fail(S.needDef, defInput);

      const duplicate = DATA.some(a => normalize(a.abbreviation) === normalize(abbreviation));
      const body = `## ${title}\n\n**Abbreviation:** ${abbreviation}\n**Category:** ${cats.join(', ')}\n**Definition:** ${definition}\n\n---\n*Submitted via the abbreviations form on aldo-f.github.io*`;
      const url = `https://github.com/${GITHUB_REPO}/issues/new?title=` +
        encodeURIComponent(`[Proposal] Add ${abbreviation}`) +
        `&body=${encodeURIComponent(body)}&labels=${encodeURIComponent(ISSUE_LABEL)}`;
      window.open(url, '_blank', 'noopener');
      showStatus((duplicate ? S.duplicate + ' ' : '') + S.opened, 'success');
    }

    const debounced = debounce(render, 120);
    if (searchInput) searchInput.addEventListener('input', debounced);
    if (filterSelect) filterSelect.addEventListener('change', render);
    if (clearBtn) clearBtn.addEventListener('click', () => {
      if (searchInput) searchInput.value = '';
      if (filterSelect) filterSelect.value = '';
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
      const cancel = document.getElementById('cancel-btn');
      if (cancel) cancel.addEventListener('click', () => { closeModal(); if (abbrForm) abbrForm.reset(); showStatus('', ''); });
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

    render();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
