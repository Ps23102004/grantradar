(function(){
  "use strict";
  var STORAGE_KEY = "grantradar_history_v1";

  function esc(s){
    var d = document.createElement('div');
    d.textContent = String(s);
    return d.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function loadHistory(){
    try{
      var raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return [];
      var parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch(e){ return []; }
  }

  function saveHistory(list){
    try{ localStorage.setItem(STORAGE_KEY, JSON.stringify(list)); } catch(e){}
  }

  function mount(container, appState){
    container.innerHTML =
      '<div style="display:flex; justify-content:flex-end; margin-bottom:12px;">' +
        '<button id="history-clear" type="button" style="font:inherit; font-size:13px; color:var(--ink-soft); background:transparent; border:1px solid rgba(0,0,0,0.12); border-radius:8px; padding:7px 10px; cursor:pointer;">Clear history</button>' +
      '</div>' +
      '<p style="font-size:13px; color:var(--ink-soft); padding:10px 14px; background:rgba(59,130,246,0.08); border-radius:10px; border:1px solid rgba(59,130,246,0.2); margin-bottom:20px;">' +
        'This page makes zero network calls. Past searches are saved only in this browser (localStorage).</p>' +
      '<ul id="history-list" class="glass stagger" style="list-style:none; margin:0; padding:6px; display:flex; flex-direction:column; gap:8px;"></ul>' +
      '<p id="history-empty" style="font-size:13px; color:var(--ink-soft); display:none;">No searches yet — run one from the Search tab.</p>';

    var listEl = container.querySelector('#history-list');
    var emptyEl = container.querySelector('#history-empty');
    var clearBtn = container.querySelector('#history-clear');

    function render(){
      var history = loadHistory();
      listEl.style.display = history.length ? 'flex' : 'none';
      emptyEl.style.display = history.length ? 'none' : 'block';

      listEl.innerHTML = history.map(function(researchArea){
        return '<li><button type="button" class="glass" data-research-area="' + esc(researchArea) + '" style="width:100%; padding:12px 16px; text-align:left; color:inherit; font:inherit; cursor:pointer;">' +
          esc(researchArea) +
        '</button></li>';
      }).join('');

      listEl.querySelectorAll('[data-research-area]').forEach(function(button){
        button.addEventListener('click', function(){
          appState.set({ researchArea: button.dataset.researchArea });
          location.hash = 'search';
          window.AppShell.showSection('search');
        });
      });
    }

    clearBtn.addEventListener('click', function(){
      saveHistory([]);
      render();
    });

    render();
  }

  window.AppShell.registerSection('history', { mount: mount });
})();
