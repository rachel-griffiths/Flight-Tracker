(()=>{
 const $=id=>document.getElementById(id), rows=[];let busy=false;
 const mib=n=>n==null?'—':`${Number(n).toFixed(1)} MiB`;
 function heap(){const m=performance.memory;return m?m.usedJSHeapSize/1048576:null;}
 function sample(){rows.push([new Date().toISOString(),heap()]);if(rows.length>8640)rows.shift();}
 sample();setInterval(sample,30000);
 $('perfBrowserDownload').onclick=()=>{const url=URL.createObjectURL(new Blob(['utc,browser_js_heap_mib\n'+rows.map(r=>r.join(',')).join('\n')],{type:'text/csv'}));const a=document.createElement('a');a.href=url;a.download='browser-performance.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
 async function refresh(){if($('diagnostics').hidden||busy)return;busy=true;try{const r=await fetch('/api/performance');if(!r.ok)throw Error(r.status);const d=await r.json(),v=d.latest;
 $('perfMessage').textContent=!d.enabled?'Install psutil and restart Flask to enable backend monitoring.':d.error||'Backend sampling active · current session averages';
 const items=[['Python RAM',mib(v.python_rss_mib)],['Peak sampled RAM',mib(d.peak_mib)],['Average Python RAM',mib(d.average_mib)],['Python CPU',v.python_cpu_pct==null?'—':v.python_cpu_pct+'%'],['System available RAM',mib(v.system_available_mib)],['Browser JS heap',mib(heap())],['Database storage',mib(d.database_mib)],['Observation logs',mib(d.observation_mib)],['Last statistics request',d.statistics_ms==null?'—':d.statistics_ms+' ms'],['Uptime',v.uptime_s==null?'—':Math.floor(v.uptime_s/60)+' min']];
 $('perfMetrics').replaceChildren(...items.map(([k,v])=>{const n=document.createElement('div'),s=document.createElement('small'),b=document.createElement('b');s.textContent=k;b.textContent=v;n.append(s,b);return n;}));
 const svg=$('perfChart');svg.replaceChildren();const a=d.history.map(x=>x.python_rss_mib);if(a.length){const max=Math.max(1,...a)*1.1;const ns='http://www.w3.org/2000/svg';const line=document.createElementNS(ns,'polyline');line.setAttribute('points',a.map((v,i)=>`${40+i*550/Math.max(1,a.length-1)},${120-v/max*100}`).join(' '));line.setAttribute('fill','none');line.setAttribute('stroke','currentColor');line.setAttribute('stroke-width','2');svg.append(line);for(const [y,t] of [[20,max.toFixed(0)+' MiB'],[120,'0'],[137,'Last hour (up to 120 samples)']]){const e=document.createElementNS(ns,'text');e.setAttribute('x',2);e.setAttribute('y',y);e.setAttribute('fill','currentColor');e.setAttribute('font-size','10');e.textContent=t;svg.append(e);}} 
 }catch(e){$('perfMessage').textContent='Performance data unavailable: '+e.message;}finally{busy=false;}}
 document.querySelector('[data-mode="diagnostics"]').addEventListener('click',refresh);setInterval(refresh,5000);
})();
