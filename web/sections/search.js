(function(){
  "use strict";

  function esc(s){
    var d = document.createElement('div');
    d.textContent = String(s);
    return d.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function relevanceNote(index, matchResult){
    if (!matchResult) return '';
    if (matchResult.lens_verdict === null && matchResult.note) return matchResult.note;
    var bullets = matchResult.consensus || [];
    var bullet = bullets[index];
    if (!bullet) return '';
    return String(bullet).replace(/^-\s*/, '');
  }

  function mount(container, appState){
    container.innerHTML =
      '<div class="glass" style="padding:22px; display:flex; flex-direction:column; gap:14px;">' +
        '<label style="font-size:13px; font-weight:600;">Research area</label>' +
        '<div class="search-wrap glass" aria-label="Search research area">' +
          '<span class="search-ico" aria-hidden="true">' +
            '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.2-3.2"/></svg>' +
          '</span>' +
          '<input id="search-input" class="search-input" type="search" autocomplete="off" spellcheck="false" placeholder="e.g. single-cell RNA sequencing" aria-label="Research area">' +
        '</div>' +
        '<div class="actions" style="display:flex; justify-content:flex-end;"><button id="search-go" class="go press" type="button">Search →</button></div>' +
      '</div>' +
      '<div class="error" id="search-error" style="display:none; font-size:13px;"></div>' +
      '<p id="search-loading" style="display:none; font-size:13px; color:var(--ink-soft); margin:0;">Searching real grants.gov/NIH/NSF data and ranking with local models — this runs on your machine and can take a couple minutes…</p>' +
      '<p id="search-verdict" class="fade-in" style="display:none; font-size:14px; color:var(--ink-soft); margin:0;"></p>' +
      '<ul id="search-results" class="stagger" style="list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:10px;"></ul>';

    var inputEl = container.querySelector('#search-input');
    var goEl = container.querySelector('#search-go');
    var errEl = container.querySelector('#search-error');
    var verdictEl = container.querySelector('#search-verdict');
    var resultsEl = container.querySelector('#search-results');
    var loadingEl = container.querySelector('#search-loading');

    function render(data){
      var opportunities = (data && data.opportunities) || [];
      var matchResult = data && data.match_result;

      if (matchResult && matchResult.lens_verdict){
        verdictEl.textContent = matchResult.lens_verdict;
        verdictEl.style.display = 'block';
      } else {
        verdictEl.style.display = 'none';
      }

      resultsEl.innerHTML = opportunities.map(function(opp, i){
        var note = relevanceNote(i, matchResult);
        return '<li class="glass" style="padding:16px 18px; display:flex; flex-direction:column; gap:6px;">' +
          '<div style="display:flex; justify-content:space-between; align-items:baseline; gap:12px;">' +
            '<strong style="font-size:15px;">' + esc(opp.title || 'Untitled opportunity') + '</strong>' +
            '<span style="font-size:12px; color:var(--ink-soft); white-space:nowrap;">' + esc(opp.status || '') + '</span>' +
          '</div>' +
          '<div style="font-size:13px; color:var(--ink-soft);">' + esc(opp.agency || '') +
            (opp.close_date ? ' · closes ' + esc(opp.close_date) : '') +
          '</div>' +
          (note ? '<p style="font-size:13px; margin:4px 0 0;">' + esc(note) + '</p>' : '') +
        '</li>';
      }).join('');

      if (!opportunities.length){
        resultsEl.innerHTML = '<li style="font-size:13px; color:var(--ink-soft); padding:8px 0;">No opportunities found for this research area.</li>';
      }
    }

    function runSearch(){
      var researchArea = inputEl.value.trim();
      if (!researchArea){
        errEl.textContent = 'Enter a research area first.';
        errEl.style.display = 'block';
        return;
      }
      errEl.style.display = 'none';
      goEl.disabled = true;
      goEl.textContent = 'Searching…';
      loadingEl.style.display = 'block';
      verdictEl.style.display = 'none';
      resultsEl.innerHTML = '';
      appState.set({ researchArea: researchArea });

      var record = {};
      try{ record = JSON.parse(localStorage.getItem('grantradar_history_v1') || '[]'); } catch(e){ record = []; }
      if (!Array.isArray(record)) record = [];
      record = [researchArea].concat(record.filter(function(r){ return r !== researchArea; })).slice(0, 20);
      try{ localStorage.setItem('grantradar_history_v1', JSON.stringify(record)); } catch(e){}

      GrantRadarApi.search(researchArea).then(function(data){
        goEl.disabled = false;
        goEl.textContent = 'Search →';
        loadingEl.style.display = 'none';
        render(data);
      }).catch(function(err){
        goEl.disabled = false;
        goEl.textContent = 'Search →';
        loadingEl.style.display = 'none';
        errEl.textContent = 'Search failed: ' + err.message;
        errEl.style.display = 'block';
      });
    }

    goEl.addEventListener('click', runSearch);
    inputEl.addEventListener('keydown', function(e){
      if (e.key === 'Enter') runSearch();
    });

    inputEl.value = appState.get().researchArea || '';
  }

  window.AppShell.registerSection('search', { mount: mount });
})();
