// Shared helpers for the Insights library, the deck viewer and the homepage.
(function () {
  var COLORS = {
    governance: '#8b5cf6', security: '#ef4444', mlops: '#f59e0b', rag: '#14b8a6',
    agents: '#6366f1', architecture: '#3b82f6', cost: '#22c55e', internals: '#ec4899', industry: '#f97316'
  };
  var base = document.currentScript.src.replace(/lib\.js(\?.*)?$/, '');

  function esc(s) { var d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; }
  function fmtDate(d) {
    try { return new Date(d + 'T00:00:00').toLocaleDateString('en-GB', { month: 'short', year: 'numeric' }); } catch (e) { return d; }
  }
  function seriesLabel(d) { return (d.series === 'Production AI' ? 'Day ' : 'Tech #') + d.num; }
  function catName(c) { return (window.CATEGORIES || {})[c] || c; }

  function card(d, opts) {
    opts = opts || {};
    var a = document.createElement('a');
    a.className = 'deck-card' + (opts.reveal ? ' reveal' : '');
    a.href = base.replace(/insights\/$/, '') + 'read.html?d=' + encodeURIComponent(d.slug);
    a.style.setProperty('--cat', COLORS[d.category] || '#6366f1');
    a.innerHTML =
      '<div class="deck-thumb">' +
        '<img loading="lazy" decoding="async" src="' + base + 'thumbs/' + d.slug + '.jpg" alt="" onerror="this.parentNode.classList.add(\'nothumb\');this.remove()">' +
        '<div class="thumb-fallback"><span>' + esc(d.title) + '</span></div>' +
        '<span class="deck-series">' + esc(seriesLabel(d)) + '</span>' +
        '<span class="deck-slides"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9h10M7 13h6"/></svg>' + d.slides + '</span>' +
      '</div>' +
      '<div class="deck-body">' +
        '<span class="deck-cat"><i></i>' + esc(catName(d.category)) + '</span>' +
        '<h3>' + esc(d.title) + '</h3>' +
        (opts.compact ? '' : '<p>' + esc(d.summary) + '</p>') +
        '<div class="deck-meta"><span>' + esc(fmtDate(d.date)) + '</span><span class="deck-go">View deck <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M5 12h14M13 6l6 6-6 6"/></svg></span></div>' +
      '</div>';
    return a;
  }

  window.Insights = { COLORS: COLORS, base: base, esc: esc, fmtDate: fmtDate, seriesLabel: seriesLabel, catName: catName, card: card };
})();
