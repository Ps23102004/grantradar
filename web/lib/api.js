(function(root, factory){
  if (typeof module === 'object' && module.exports){
    module.exports = factory();
  } else {
    root.GrantRadarApi = factory();
  }
})(typeof self !== 'undefined' ? self : this, function(){

  function request(url, options){
    return fetch(url, options).then(function(r){
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  }

  function search(researchArea){
    return request('/api/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ research_area: researchArea })
    });
  }

  function funders(researchArea){
    return request('/api/funders?research_area=' + encodeURIComponent(researchArea));
  }

  return { search: search, funders: funders };
});
