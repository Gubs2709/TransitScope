const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=(v,d=1)=>v==null||!Number.isFinite(Number(v))?'Unavailable':Number(v).toLocaleString(undefined,{maximumFractionDigits:d});
const unit=(v,suffix,d=1)=>v==null?'Unavailable':fmt(v,d)+suffix;
let latest=null;
let initialized=false;
let loading=false;
for(let h=0;h<24;h++)for(const id of ['hour_min','hour_max']) $(id).add(new Option(`${String(h).padStart(2,'0')}:00`,h));
$('hour_max').value='23';
function params(){const q=new URLSearchParams();for(const id of ['route','direction','start','end','hour_min','hour_max'])if($(id).value)q.set(id,$(id).value);return q;}
async function get(url){const r=await fetch(url);const data=await r.json();if(!r.ok)throw Error(data.error||'Request failed');return data;}
function chart(id,rows,key,label){const svg=$(id);const valid=rows.filter(r=>r[key]!=null);if(!valid.length){svg.innerHTML='<text x="20" y="80">No observations in this selection</text>';return;}
const low=Math.min(0,...valid.map(r=>r[key]));const high=Math.max(1,...valid.map(r=>r[key]));const span=high-low||1;
const y=v=>185-(v-low)/span*145;const zero=y(0);const step=480/valid.length;
svg.innerHTML=`<text x="8" y="18" font-size="11" fill="#61726e">${esc(label)}</text><line x1="45" x2="535" y1="${zero}" y2="${zero}" stroke="#ccd8d0"/>`+valid.map((r,i)=>{const valueY=y(r[key]);return `<rect x="${45+i*step}" y="${Math.min(valueY,zero)}" width="${Math.max(step-3,2)}" height="${Math.max(2,Math.abs(valueY-zero))}" rx="2" fill="${r[key]<0?'#547fa3':'#17836a'}"><title>${esc(r.service_date??r.hour)}: ${fmt(r[key])}</title></rect>${i%Math.ceil(valid.length/8)===0?`<text x="${45+i*step}" y="210" font-size="10">${esc(r.service_date?.slice(5)??r.hour)}</text>`:''}`;}).join('')+`<text x="3" y="40" font-size="10">${fmt(high)}</text><text x="3" y="185" font-size="10">${fmt(low)}</text>`;
}

function map(stops){if(!stops.length){$('map').innerHTML='<text x="20" y="80">No stops</text>';return;}
const lats=stops.map(s=>s.stop_lat),lons=stops.map(s=>s.stop_lon);let minx=Math.min(...lons),maxx=Math.max(...lons),miny=Math.min(...lats),maxy=Math.max(...lats);
const x=s=>40+(s.stop_lon-minx)/(maxx-minx||1)*470,y=s=>265-(s.stop_lat-miny)/(maxy-miny||1)*230;
$('map').innerHTML='<rect x="0" y="0" width="560" height="300" fill="#f3f7f4" rx="8"/>' +stops.map(s=>`<circle cx="${x(s)}" cy="${y(s)}" r="7" fill="${s.median_delay_seconds==null?'#aeb9b3':s.median_delay_seconds>300?'#ce7a2d':'#126b56'}" stroke="white" stroke-width="2"><title>${esc(s.stop_name)} | median: ${unit(s.median_delay_seconds,' s')} | observed calls: ${s.observed_calls}</title></circle>`).join('')+`<text x="15" y="20" font-size="11">N ↑</text><text x="15" y="290" font-size="10">${miny.toFixed(3)}–${maxy.toFixed(3)}° N / ${Math.abs(minx).toFixed(3)}–${Math.abs(maxx).toFixed(3)}° ${maxx<0?'W':'E'}</text>`;
}
function validateFilters(){
  if(!initialized)return;
  const dates=latest.available_dates;
  if(!dates.includes($('start').value)||!dates.includes($('end').value))throw Error('Choose a service date with available data.');
  if($('start').value>$('end').value)throw Error('From date must be on or before To date.');
  if(Number($('hour_min').value)>Number($('hour_max').value))throw Error('Hour from must be on or before Hour to.');
}
function disableExport(){ $('export').removeAttribute('href');$('export').setAttribute('aria-disabled','true'); }
function initialize(d){
  for(const id of ['start','end']){
    $(id).replaceChildren(...d.available_dates.map(day=>new Option(day,day)));
    $(id).disabled=false;
  }
  $('start').value=d.date_min;$('end').value=d.date_max;
  for(const r of d.routes)$('route').add(new Option(`${r.route_id} · ${r.route_long_name}`,r.route_id));
  for(const id of ['hour_min','hour_max']){
    $(id).replaceChildren();
    for(let h=0;h<=d.hour_max;h++)$(id).add(new Option(`${String(h).padStart(2,'0')}:00${h>=24?' (next day)':''}`,h));
  }
  $('hour_max').value=String(d.hour_max);
  initialized=true;
}
async function load(){
  if(loading)return;
  try{
    validateFilters();loading=true;$('apply').disabled=true;$('reset').disabled=true;disableExport();
    $('error').textContent='';$('status').textContent='Loading…';
    const applied=initialized?params():new URLSearchParams();const d=await get('/api/dashboard?'+applied);latest=d;
    if(!initialized)initialize(d);
    $('provenance').textContent=d.provenance+' · '+(d.metadata.attribution||'');
    $('status').textContent=`Snapshot ${new Date(d.generated_at).toLocaleString()} · Engine: ${d.engine} · ${fmt(d.summary.observed_calls,0)} observed calls in selection`;
    const k=d.summary;
    const cards=[['On-time performance',unit(k.on_time_pct,'%')],['Median delay',unit(k.median_delay_seconds,' s')],['P90 delay',unit(k.p90_delay_seconds,' s')],['Headway variation (CV)',fmt(k.headway_cv,3)],['Missed trips',unit(k.missed_trip_pct,'%')],['Full-trip telemetry',unit(k.completion_pct,'%')],['Observed stop coverage',unit(k.observed_stop_coverage_pct,'%')],['Unknown telemetry',unit(k.unknown_call_pct,'%')],['Sample scheduled trips',fmt(k.scheduled_trips,0)],['Mean delay',unit(k.mean_delay_seconds,' s')],['Late calls',unit(k.late_call_pct,'%')],['Early calls',unit(k.early_call_pct,'%')],['Sample planned headway',unit(k.median_scheduled_headway_seconds==null?null:k.median_scheduled_headway_seconds/60,' min')]];
    $('kpis').innerHTML=cards.map(([label,value])=>`<div class="kpi"><div class="label">${label}</div><div class="value">${value}</div></div>`).join('');
    $('rankings').innerHTML=d.rankings.length?'<table><thead><tr><th>Route</th><th>On time</th><th>P90 delay</th><th>Missed</th></tr></thead><tbody>'+d.rankings.sort((a,b)=>(a.on_time_pct??101)-(b.on_time_pct??101)).map(r=>`<tr><td><b>${esc(r.route_id)}</b></td><td>${unit(r.on_time_pct,'%')}<div class="bar"><div style="width:${r.on_time_pct??0}%"></div></div></td><td>${unit(r.p90_delay_seconds,' s')}</td><td>${unit(r.missed_trip_pct,'%')}</td></tr>`).join('')+'</tbody></table>':'No data in this selection. Reset filters to see the full week.';
    map(d.hotspots);chart('timeline',d.timeline,'on_time_pct','On-time %');chart('hourly',d.hourly,'p90_delay_seconds','P90 delay (seconds)');
    $('quality').textContent=`Full-dataset quality (not filtered):\n${JSON.stringify(d.quality,null,2)}\nData source: ${d.metadata.source||'Documented synthetic test fixture'}. ${d.metadata.source_limitation||''} Timezone: ${d.metadata.timezone||'Asia/Kolkata'}. No passenger records. Available dates: ${d.available_dates.join(', ')}.`;
    $('export').href='/api/export?'+(applied.toString()||params());$('export').setAttribute('aria-disabled','false');
    await simulate();
  }catch(e){$('error').textContent=e.message;$('status').textContent='Unable to load selection';disableExport();}
  finally{loading=false;$('apply').disabled=false;$('reset').disabled=!initialized;}
}
async function simulate(){
  $('simulate').disabled=true;
  try{
    for(const id of ['baseline','headway','cycle','fleet']){
      const el=$(id);
      if(!el.value.trim()||!el.checkValidity()||!Number.isFinite(Number(el.value)))throw Error('Enter valid values for every scenario input. Vehicles must be a whole number.');
    }
    const q=new URLSearchParams();for(const id of ['baseline','headway','cycle','fleet'])q.set(id,$(id).value);
    const cv=latest?.summary.headway_cv??.2;
    if(cv>3)throw Error('Observed headway CV exceeds the scenario model range (0–3). Choose another selection.');
    q.set('cv',cv);const d=await get('/api/scenario?'+q);
    $('scenario').innerHTML=`<div class="scenarioresult"><div>Baseline expected wait<strong>${fmt(d.baseline.expected_wait_minutes)} min</strong></div><div>Proposed expected wait<strong>${fmt(d.proposed.expected_wait_minutes)} min</strong></div><div>Required fleet<strong>${d.proposed.required_fleet} vehicles</strong></div></div><p class="${d.proposed.feasible?'':'bad'}">${esc(d.recommendation)}</p><p class="muted">${esc(d.proposed.assumptions)} CV: ${fmt(cv,3)}${latest?.summary.headway_cv==null?' (assumed; no observed gaps)':''}.</p>`;
  }catch(e){$('scenario').textContent=e.message;}
  finally{$('simulate').disabled=false;}
}
function reset(){
  if(!latest)return;
  $('route').value='';$('direction').value='';$('start').value=latest.date_min;$('end').value=latest.date_max;
  $('hour_min').value='0';$('hour_max').value=String(latest.hour_max);load();
}
for(const id of ['route','direction','start','end','hour_min','hour_max'])$(id).addEventListener('change',disableExport);
$('export').addEventListener('click',e=>{if($('export').getAttribute('aria-disabled')==='true')e.preventDefault();});
$('apply').onclick=load;$('reset').onclick=reset;$('simulate').onclick=simulate;load();
