window.addEventListener('pageshow',event=>{if(event.persisted)location.reload()})
async function boot(){

const $ = id => document.getElementById(id)
const jobs = [
 ['AC blowing warm air','East Austin',2,'Repair','250–650','Single-family home. The outdoor unit runs but the vents blow warm air.','Include a diagnostic visit and specify which parts cost extra.'],
 ['Heat pump replacement','Hyde Park',4,'Installation','7,500–11,000','Replace a 3-ton split system in a 1,900 sq ft home. Existing ductwork stays.','Quote equipment, permits, removal and warranty coverage.'],
 ['Rooftop unit service','Mueller',5,'Maintenance','800–1,400','Service four rooftop units at a retail center before opening hours.','Include filter changes, coil inspection and a service report. Roof access is via stairs.'],
 ['Mini-split for garage','Westlake',7,'Installation','3,000–5,000','Install a single-zone ductless system in a 450 sq ft garage studio.','Allow for a 20 ft line set. A dedicated circuit is available.'],
 ['Uneven upstairs cooling','Cedar Park',21,'Repair','300–950','Two bedrooms receive little airflow. Inspect attic ducts and dampers.','Quote inspection and minor sealing separately in your notes.'],
 ['Seasonal AC tune-up','Round Rock',23,'Maintenance','150–300','Spring checkup for two residential systems. Weekday mornings preferred.','Include drain cleaning and thermostat checks. Owner supplies filters.']
]
let personal=false, selected
const modal=document.querySelector('dialog')
const endpoint='/api/v1/workspace'
const csrf=document.querySelector('[name=csrf]').value
const response=await fetch(endpoint)
if(!response.ok)throw Error()
const initial=await response.json()
const bids=initial.bids
const saved=new Set(initial.saved)
let pending=Promise.resolve()
function persist(){
 const body=JSON.stringify({bids,saved:[...saved]})
 pending=pending.then(async()=>{
  const result=await fetch(endpoint,{method:'POST',body,
   headers:{'Content-Type':'application/json','X-CSRF-Token':csrf}})
  if(result.status===401||result.status===403)location.replace('/login')
  if(!result.ok)throw Error()
  $('syncError').textContent=''
 }).catch(()=>{
  $('syncError').textContent='Changes could not be saved. Check your connection and try again.'
 })
 return pending
}
const money=n=>Number(n).toLocaleString('en-US',{style:'currency',currency:'USD'})
function onlySaved(){return $('savedOnly').getAttribute('aria-pressed')==='true'}
$('savedOnly').onclick=()=>{
 $('savedOnly').setAttribute('aria-pressed',!onlySaved())
 render()
}
function render(){
 $('available').textContent=jobs.length
 $('savedCount').textContent=saved.size
 $('bidCount').textContent=Object.keys(bids).length
 $('quoted').textContent=money(Object.values(bids).reduce((total,b)=>total+Number(b.amount),0))

 $('find').setAttribute('aria-pressed',!personal)
 $('mine').setAttribute('aria-pressed',personal)
 $('mine').textContent='My bids ('+Object.keys(bids).length+')'
 $('heading').textContent=personal?'My bids':'Local HVAC jobs'
 $('grid').replaceChildren()
 jobs.forEach(([title,area,miles,type,budget,summary,detail],i)=>{
  const bid=bids[i]
  if(onlySaved()&&!saved.has(i))return
  if(personal&&!bid)return
  if(miles>+$('radius').value || ($('type').value && type!==$('type').value))return
  if(!jobs[i].join(' ').toLowerCase().includes($('query').value.trim().toLowerCase()))return
  const card=document.createElement('article')
  card.className='panel'
  card.innerHTML=`<div class="line"><span class="tag">${type}</span><small>${area} · ${miles} mi</small></div>
  <h2>${title}</h2><p>${summary}</p>
  <footer class="line"><div><small>${bid?'Submitted · Demo':'Customer budget'}</small><strong>${bid?money(bid.amount):'$'+budget}</strong></div>
  <button class="primary">${bid?'Edit bid':'View job →'}</button></footer>`
  card.querySelector('button').onclick=()=>openJob(i)
  const star=document.createElement('button')
  star.className='star'
  star.textContent=saved.has(i)?'★':'☆'
  star.setAttribute('aria-label','Save '+title)
  star.setAttribute('aria-pressed',saved.has(i))
  star.onclick=()=>{
   if(saved.has(i))saved.delete(i)
   else saved.add(i)
   persist()
   render()
  }
  card.firstElementChild.append(star)
  $('grid').append(card)
 })
 const n=$('grid').childElementCount
 $('count').textContent=n+' '+(personal?'bid':'job')+(n===1?'':'s')
 if(!n){
  const action=document.createElement('button')
  action.textContent=personal?'Browse all jobs':'Clear filters'
  action.onclick=()=>switchView(false)
  $('grid').append(action)
 }
}
function switchView(view){
 $('board').hidden=false
 $('publicBoard').hidden=true
 $('publicBtn').setAttribute('aria-pressed',false)
 personal=view
 $('savedOnly').setAttribute('aria-pressed',false)
 $('filters').reset()
 $('notice').textContent=''
 render()
}
function openJob(i){
 selected=i
 const [title,area,miles,type,budget,summary,detail]=jobs[i]
 const bid=bids[i]
 $('title').textContent=title
 $('where').textContent=area+' · '+miles+' mi'
 $('service').textContent=type
 $('scope').textContent=summary+' '+detail
 $('budget').textContent='Customer budget $'+budget
 const today=new Date()
 today.setMinutes(today.getMinutes()-today.getTimezoneOffset())
 $('start').min=today.toISOString().slice(0,10)
 for(const field of ['amount','start','notes']) $(field).value=bid?.[field]??''
 $('submitBid').textContent=bid?'Save changes':'Submit demo bid'
 $('withdraw').hidden=!bid
 modal.showModal()
}
function save(message){
 modal.close()
 switchView(true)
 persist()
 $('notice').textContent=message
}
$('proposal').onsubmit=e=>{
 e.preventDefault()
 const updated=!!bids[selected]
 bids[selected]={amount:$('amount').value,start:$('start').value,notes:$('notes').value}
 save((updated?'Updated':'Submitted')+' demo bid for '+jobs[selected][0]+'.')
}
$('withdraw').onclick=()=>{
 if(confirm('Withdraw this demo bid?')){
  delete bids[selected]
  save('Demo bid withdrawn.')
 }
}
$('closeBtn').onclick=()=>modal.close()
$('mine').onclick=()=>switchView(true)
$('find').onclick=()=>switchView(false)
$('filters').oninput=render
$('filters').onsubmit=e=>e.preventDefault()
render()
let snapshot
async function loadFeed(){
 if($('reload').disabled)return
 $('reload').disabled=true
 $('checked').textContent='Checking the latest collection…'
 try{
  const response=await fetch('/api/v1/opportunities')
  if(!response.ok)throw Error()
  const next=await response.json()
  if(next.version!==1||!Array.isArray(next.rows)||!Array.isArray(next.sources)||
     !next.rows.every(r=>Array.isArray(r.zips)&&new URL(r.url).protocol==='https:'))throw Error()
  snapshot=next
  publicResults()
 }catch{
  $('checked').textContent=snapshot?'Refresh failed. Showing the previous feed.':'Feed unavailable. Run the collector and try again.'
 }finally{
  $('reload').disabled=false
 }
}
$('reload').onclick=loadFeed
function publicResults(){
 if(!snapshot)return
 const today=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Chicago'}).format(new Date())
 const stale=Date.now()-Date.parse(snapshot.checked)>86400000
 $('checked').textContent='Sources (TPWD · '+snapshot.sources.join(', ').replaceAll('_',' ')+') · Collected '+new Date(snapshot.checked).toLocaleString()+(stale?' · Snapshot over 24 hours old. Refresh before relying on it.':' · Keyword matches, subject to verification.')
 const results=$('results')
 results.replaceChildren()
 let past=0
 for(const row of snapshot.rows){
  if($('zip').value&&!row.zips.includes($('zip').value))continue
  if(![row.excerpt,row.id,row.trade].join(' ').toLowerCase().includes($('place').value.trim().toLowerCase()))continue
  const expired=row.due && row.due<today
  if(expired)past++
  if($('status').value==='past'&&!expired || $('status').value==='current'&&expired)continue
  const card=document.createElement('article')
  card.className='panel'
  card.innerHTML='<div class="line"><span class="tag"></span><small></small></div><h2></h2><p></p><a target="_blank" rel="noopener">Open official bid board ↗</a>'
  card.querySelector('span').textContent=expired?'Past deadline':!row.due?'Verify deadline':row.due===today?'Check closing time':'Upcoming deadline'
  card.querySelector('small').textContent=row.due?'Due '+row.due+' · Texas time':'Date unconfirmed'
  card.querySelector('h2').textContent=row.trade+' · '+row.id+' · '+(row.zips.join(', ')||'ZIP unknown')
  card.querySelector('p').textContent=row.excerpt
  card.querySelector('a').href=row.url
  results.append(card)
 }
 $('totals').textContent=results.childElementCount+' matching notices'
 if(!results.childElementCount)results.textContent='No matches in this snapshot. Try another search or check the official boards.'
 if(past && $('status').value==='current'){
  const btn=document.createElement('button')
  btn.textContent='Show past deadlines ('+past+')'
  btn.style.display='block'
  btn.style.marginTop='16px'
  btn.onclick=()=>{$('status').value='past';publicResults()}
  results.append(btn)
 }
}
$('publicBtn').onclick=()=>{
 $('board').hidden=true
 $('publicBoard').hidden=false
 for(const id of ['find','mine','publicBtn'])$(id).setAttribute('aria-pressed',id==='publicBtn')
 loadFeed()
}
$('zip').oninput=publicResults
$('place').oninput=publicResults
$('status').onchange=publicResults

}
boot().catch(()=>{document.getElementById('syncError').textContent='Workspace unavailable. Reload to sign in again.'})
