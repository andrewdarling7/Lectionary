(function () {
  var form=document.getElementById('lectionarySearchForm'), input=document.getElementById('lectionarySearch');
  var results=document.getElementById('lectionarySearchResults'), status=document.getElementById('lectionarySearchStatus');
  if(!form||!input||!results||!status)return;
  function ordinal(n){var names=['','first','second','third','fourth','fifth','sixth','seventh','eighth','ninth','tenth','eleventh','twelfth','thirteenth','fourteenth','fifteenth','sixteenth','seventeenth','eighteenth','nineteenth','twentieth','twenty first','twenty second','twenty third','twenty fourth','twenty fifth','twenty sixth','twenty seventh','twenty eighth','twenty ninth','thirtieth','thirty first','thirty second','thirty third','thirty fourth'];return names[Number(n)]||n;}
  function expand(q){return q.toLowerCase().replace(/\bot\s*(\d{1,2})\b/g,function(_,n){return 'ordinary time '+ordinal(n);}).replace(/\bl\s*(\d{1,2})\b/g,function(_,n){return 'lent '+ordinal(n);}).replace(/\bad\s*(\d{1,2})\b/g,function(_,n){return 'advent '+ordinal(n);}).replace(/\bea\s*(\d{1,2})\b/g,function(_,n){return 'easter '+ordinal(n);}).replace(/\bpn\s*(\d{1,2})\b/g,function(_,n){return 'pentecost '+ordinal(n);});}
  function run(q){
    results.replaceChildren(); q=q.trim();
    if(!q){status.textContent='Search by Lectionary number or liturgical day.';return;}
    var entries=window.LECTIONARY_SEARCH_ENTRIES;
    if(!entries){status.textContent='Search index is missing. Run “Refresh Search Index.command” in the Lectionary folder.';return;}
    var m=q.match(/^(?:lectionary\s*)?#?\s*(\d+(?:/\d+|[a-z])?)$/i), n=m&&m[1].toLowerCase();
    var words=expand(q).replace(/[^a-z0-9]+/g,' ').trim().split(/\s+/).filter(function(w){return w&&!/^(the|of|in|and|year|cycle|lectionary)$/.test(w);});
    var found=entries.map(function(e){
      if(n)return {e:e,s:e.number.toLowerCase()===n?1000:-1};
      var t=e.search.toLowerCase(),s=0;
      words.forEach(function(w){if(t.indexOf(w)>=0){s+=10;if(e.title.toLowerCase().indexOf(w)>=0)s+=3;if(e.cycle.toLowerCase().indexOf(w)>=0)s+=5;}});
      return {e:e,s:words.length&&s>=words.length*10?-1:s};
    }).filter(function(x){return x.s>=0;}).sort(function(a,b){return b.s-a.s||a.e.title.localeCompare(b.e.title);});
    if(!found.length){status.textContent='No matching entries found.';return;}
    status.textContent=found.length+' matching entr'+(found.length===1?'y':'ies')+(found.length>50?' (showing first 50).':'.');
    found.slice(0,50).forEach(function(x){var li=document.createElement('li'),a=document.createElement('a');a.href=x.e.file+(x.e.anchor?'#'+encodeURIComponent(x.e.anchor):'');a.target='_blank';a.rel='noopener';a.textContent=(x.e.number?'Lectionary '+x.e.number+' — ':'')+x.e.title;li.appendChild(a);results.appendChild(li);});
  }
  form.addEventListener('submit',function(e){e.preventDefault();run(input.value);});
  input.addEventListener('input',function(){run(input.value);});run('');
})();
