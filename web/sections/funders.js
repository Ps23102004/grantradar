(function(){
  "use strict";

  function esc(s){
    var d = document.createElement('div');
    d.textContent = String(s);
    return d.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  var onFilterChange = function(){};

  function mount(container, appState){
    container.innerHTML =
      '<div class="glass" style="padding:22px; display:flex; flex-direction:column; gap:14px;">' +
        '<label style="font-size:13px; font-weight:600;">Research area</label>' +
        '<div class="search-wrap glass" aria-label="Search research area">' +
          '<span class="search-ico" aria-hidden="true">' +
            '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.2-3.2"/></svg>' +
          '</span>' +
          '<input id="funders-input" class="search-input" type="search" autocomplete="off" spellcheck="false" placeholder="e.g. single-cell RNA sequencing" aria-label="Research area">' +
        '</div>' +
        '<div class="actions" style="display:flex; justify-content:flex-end;"><button id="funders-go" class="go press" type="button">Look up →</button></div>' +
      '</div>' +
      '<div class="error" id="funders-error" style="display:none; font-size:13px;"></div>' +
      '<p id="funders-loading" style="display:none; font-size:13px; color:var(--ink-soft); margin:0;">Pulling NIH/NSF award history and synthesizing with local models — this runs on your machine and can take a couple minutes…</p>' +
      '<div id="funders-result" class="glass fade-in" style="display:none; padding:22px; flex-direction:column; gap:14px;">' +
        '<p id="funders-verdict" style="font-size:15px; font-weight:600; margin:0;"></p>' +
        '<ul id="funders-breakdown" class="stagger" style="list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:8px;"></ul>' +
        '<div id="funders-disagreements" style="display:none;">' +
          '<p style="font-size:12px; font-weight:600; color:var(--ink-soft); margin:0 0 6px;">Uncertainties</p>' +
          '<ul id="funders-disagreements-list" style="list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:6px;"></ul>' +
        '</div>' +
      '</div>';

    var inputEl = container.querySelector('#funders-input');
    var goEl = container.querySelector('#funders-go');
    var errEl = container.querySelector('#funders-error');
    var resultEl = container.querySelector('#funders-result');
    var verdictEl = container.querySelector('#funders-verdict');
    var breakdownEl = container.querySelector('#funders-breakdown');
    var disagreementsWrapEl = container.querySelector('#funders-disagreements');
    var disagreementsListEl = container.querySelector('#funders-disagreements-list');
    var loadingEl = container.querySelector('#funders-loading');

    function render(funderHistory){
      var consensus = (funderHistory && funderHistory.consensus) || [];
      var disagreements = (funderHistory && funderHistory.disagreements) || [];

      verdictEl.textContent = (funderHistory && (funderHistory.lens_verdict || funderHistory.note)) ||
        'No historical funding pattern found for this research area.';

      breakdownEl.innerHTML = consensus.map(function(item){
        return '<li class="glass" style="padding:10px 14px; font-size:13px;">' + esc(String(item).replace(/^-\s*/, '')) + '</li>';
      }).join('');

      var realDisagreements = disagreements.filter(function(d){ return d && String(d).trim().toLowerCase() !== 'none'; });
      if (realDisagreements.length){
        disagreementsListEl.innerHTML = realDisagreements.map(function(item){
          return '<li style="font-size:12px; color:var(--ink-soft);">' + esc(String(item).replace(/^-\s*/, '')) + '</li>';
        }).join('');
        disagreementsWrapEl.style.display = 'block';
      } else {
        disagreementsWrapEl.style.display = 'none';
      }

      resultEl.style.display = 'flex';
    }

    function runLookup(){
      var researchArea = inputEl.value.trim();
      if (!researchArea){
        errEl.textContent = 'Enter a research area first.';
        errEl.style.display = 'block';
        return;
      }
      errEl.style.display = 'none';
      goEl.disabled = true;
      goEl.textContent = 'Looking up…';
      loadingEl.style.display = 'block';
      resultEl.style.display = 'none';
      appState.set({ researchArea: researchArea });

      GrantRadarApi.funders(researchArea).then(function(data){
        goEl.disabled = false;
        goEl.textContent = 'Look up →';
        loadingEl.style.display = 'none';
        render(data && data.funder_history);
      }).catch(function(err){
        goEl.disabled = false;
        goEl.textContent = 'Look up →';
        loadingEl.style.display = 'none';
        errEl.textContent = 'Lookup failed: ' + err.message;
        errEl.style.display = 'block';
      });
    }

    goEl.addEventListener('click', runLookup);
    inputEl.addEventListener('keydown', function(e){
      if (e.key === 'Enter') runLookup();
    });

    inputEl.value = appState.get().researchArea || '';

    onFilterChange = function(newState){
      var researchArea = newState.researchArea || '';
      if (researchArea && researchArea !== inputEl.value) inputEl.value = researchArea;
    };
  }

  window.AppShell.registerSection('funders', { mount: mount, onFilterChange: function(newState){ onFilterChange(newState); } });
})();
