const $=id=>document.getElementById(id), esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const {items,clips,panel,blindFirst}=data, local=location.protocol==='file:', count=items.length
let state={panel,revision:0,current:items[0].id,ratings:{}}, index=0,j=0,details=false,players=[],timer,dirty=false,saving=false,conflict=false
const row=()=>items[index], current=()=>state.ratings[row().id]??={reviews:{}}
const review=()=>current().reviews[row().reviews[j].id]??={}
const finalCalls={keep:'Keep',reject:'Reject'}
const outcome=t=>blindFirst?rating(t).blind_call:t.outcome==='retake'?'reject':t.outcome
const rating=t=>t.correction||t
const rated=r=>{
 const t=state.ratings[r.id]
 return blindFirst?!!(t?.decision&&t?.blind_call):!!t?.revealed
}
const done=r=>{let t=state.ratings[r.id];return t?.revealed&&Object.hasOwn(finalCalls,outcome(t))&&r.reviews.every(v=>t.reviews[v.id]?.verdict&&t.reviews[v.id]?.evidence)}
const fmt=n=>String(n).padStart(2,'0')
function store(delay=0){
 dirty=true
 $('status').textContent=local?'Export to save':conflict?'Save conflict':'Saving…'
 clearTimeout(timer)
 if(!local&&!conflict)timer=setTimeout(flush,delay)
}
async function flush(){
 if(!dirty||saving||conflict)return
 saving=true;dirty=false
 try{
  const res=await fetch('/ratings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(state),keepalive:true})
  if(!res.ok){conflict=res.status===409;throw Error()}
  state.revision=(await res.json()).revision
  $('status').textContent='Saved locally';$('alert').textContent=''
 }catch{
  dirty=true;$('status').textContent='Unsaved'
  $('alert').textContent=conflict?'Another tab saved changes. Export these answers before reloading.':'Save failed. Export a copy before leaving.'
 }finally{saving=false;if(dirty&&!conflict&&!$('alert').textContent)flush()}
}
window.addEventListener('beforeunload',e=>{if(dirty||saving){e.preventDefault();e.returnValue=''}})
function progress(){
 $('progress').textContent=items.filter(rated).length+' of '+count+' rated · '+items.filter(done).length+' reviewed'
 $('queue').innerHTML=items.map((r,i)=>'<option value="'+i+'">'+fmt(i+1)+' · '+r.group+(done(r)?' ✓':rated(r)?' •':'')+'</option>').join('')
 $('queue').value=index
 $('rail').innerHTML=items.map((r,i)=>'<button title="Case '+(i+1)+'" aria-label="Go to case '+(i+1)+'" class="'+(done(r)?'rated ':rated(r)?'blindRated ':'')+(i===index?'here':'')+'" onclick="go('+i+')"></button>').join('')
 $('back').disabled=index===0;$('next').disabled=index===count-1
}
function go(i){
 if(i>=count){overview();return}
 index=i;state.current=row().id;j=0;details=!!current().outcome;render();store();window.scrollTo(0,0)
}
function choices(field,values,object=current(),wrap=false){
 return '<div class="row '+(wrap?'wrap':'')+'">'+Object.entries(values).map(([k,v])=>'<button data-field="'+field+'" data-val="'+k+'" aria-pressed="'+(String(object[field])===k)+'">'+v+'</button>').join('')+'</div>'
}
function note(id,label,val){
 return '<label for="'+id+'">'+label+'</label><textarea maxlength="3000" id="'+id+'" rows="2" placeholder="What did you hear?">'+esc(val)+'</textarea>'
}
function clipTerms(text){
 if(row().audio.length===1)return esc(text)
 const plain=text
  .replace(/\bthe candidate (voice|speaker)\b/gi,(_,noun)=>'the '+noun+' in the retake')
  .replace(/\bcandidate pitch\b/gi,'pitch of the retake')
  .replace(/\b(candidate|second) recording\b/gi,'retake')
  .replace(/\b(reference|first) recording\b/gi,'original')
  .replace(/\bcandidate\b/gi,'retake')
  .replace(/\breference\b/gi,'original')
 return esc(plain.charAt(0).toUpperCase()+plain.slice(1))
}
function decisionText(v){
 if(row().audio.length===1)return esc(v.decision)
 return {accept:'Accept retake',reject:'Reject retake',unsure:'Unsure about retake'}[v.decision]
}
const usability={usable:'Usable',unsure:'Unsure',fault:'Unusable'}
function blindActions(){
 if(blindFirst)return '<div class="between actions"><button id="reveal" onclick="reveal()">Reveal this pair</button><button id="blindNext" class="primary" onclick="go(index+1)">'+(index===count-1?'Save & summary':'Save & next')+' →</button></div><p class="hint">Save & next keeps the listeners hidden. Use Summary to reveal rated pairs when ready. You can edit your answers anytime.</p>'
 return '<div class="between actions"><button onclick="go(index+1)">Skip</button><button class="primary" id="reveal" onclick="reveal()">Save rating & reveal →</button></div><p class="hint">You can edit your rating after revealing.</p>'
}
function blind(t=current(),editing=false){
 const r=row()
 return '<h2>'+(r.audio.length===2?'Is the retake usable?':'Is this performance usable?')+'</h2><p class="hint">Choose Unusable if a problem rules out the take. Rate personal preference separately.</p><h3>Quality check</h3>'+
 choices('decision',usability,t)+
 (r.axis==='emotion'?'<h3>Which emotion do you hear?</h3>'+choices('emotion',{anger:'Anger',disgust:'Disgust',fear:'Fear',happy:'Happy',neutral:'Neutral',sad:'Sad',unsure:'Unsure'},t,true):'')+
 (blindFirst?'<h3>Would you keep this retake for the direction above?</h3>'+choices('blind_call',finalCalls,t):'')+
 '<h3>Personal preference · optional</h3>'+choices('preference',{1:1,2:2,3:3,4:4,5:5},t)+
 '<div class="between hint"><span>Would change</span><span>Love it</span></div>'+
 note('note','Listening notes · optional',t.note)+
 (editing?'<div class="between actions"><button id="cancelEdit">Cancel</button><button class="primary" id="saveEdit">Save changes</button></div>':blindActions())
}
function ratingText(t){
 return '<h3>'+esc([usability[t.decision],finalCalls[t.blind_call],t.emotion,t.preference?t.preference+'/5':null].filter(Boolean).join(' · '))+'</h3><p>'+esc(t.note)+'</p>'
}
function ratingBox(t){
 return '<aside><div class="between"><div class="eyebrow">Your rating</div><button onclick="editRating()">Edit my rating</button></div>'+
 ratingText(rating(t))+(t.correction?'<details><summary>Original blind rating</summary>'+ratingText(t)+'</details>':'')+'</aside>'
}
function editRating(){
 const t=current(),{decision,emotion,preference,note,blind_call}=rating(t)
 const draft={decision,emotion,preference,note,blind_call}
 const dialog=document.createElement('dialog')
 dialog.setAttribute('aria-label','Edit my rating')
 dialog.innerHTML='<div class="eyebrow">Original direction</div><p>'+esc(row().brief)+'</p>'+blind(draft,true)
 document.body.append(dialog)
 dialog.onclose=()=>dialog.remove()
 dialog.querySelector('#cancelEdit').onclick=()=>dialog.close()
 const save=dialog.querySelector('#saveEdit')
 dialog.querySelectorAll('[data-field]').forEach(b=>b.onclick=()=>{
  chooseValue(b,draft)
  save.disabled=!draft.decision||(blindFirst&&!draft.blind_call)||(row().axis==='emotion'&&!draft.emotion)
 })
 save.onclick=()=>{
  draft.note=dialog.querySelector('#note').value
  t.correction=draft
  dialog.close()
  $('screen').querySelector('aside').outerHTML=ratingBox(t)
  store()
 }
 dialog.showModal()
}
function chooseValue(b,ob){
 const {field,val}=b.dataset
 const previous=field==='outcome'?outcome(ob):ob[field]
 ob[field]=String(previous)===val?null:field==='preference'?Number(val):val
 b.parentNode.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(ob[field])===x.dataset.val))
}
function reveal(){
 if(!current().decision||(blindFirst&&!current().blind_call))return
 current().revealed=true;store();render()
}
function critique(){
 const r=row(),v=r.reviews[j],a=review()
 return '<div class="between"><h2>Listener '+(j+1)+' of '+r.reviews.length+'</h2><span class="badge">'+decisionText(v)+'</span></div>'+
 '<blockquote>'+clipTerms(v.evidence)+'</blockquote><h3>Do you agree with the verdict?</h3>'+
 choices('verdict',{agree:'Agree',partly:'Partly',disagree:'Disagree',unsure:'Unsure'},a)+
 '<h3>Is the explanation supported by the audio?</h3>'+
 choices('evidence',{grounded:'Yes',mixed:'Partly',invented:'No',unsure:'Unsure'},a)+
 note('judgeNote','Feedback for this listener',a.note)+
 '<div class="between actions"><button '+(j?'':'disabled')+' onclick="step(-1)">← Back</button><button class="primary" onclick="step(1)">'+(j+1===r.reviews.length?'Show findings':'Next listener')+' →</button></div><p class="hint">Use the arrows to skip a rating or revisit a listener.</p>'
}
function step(n){
 j+=n
 if(j>=row().reviews.length){details=true;j--}
 renderPanel()
}
function findings(){
 const r=row(),t=current(),q=r.qc,m=q?.metrics
 const units=(n,d)=>n==null?'—':(n>0?'+':'')+n.toFixed(2)+d
 return '<div class="between"><h2>Findings</h2><button onclick="details=false;j=0;renderPanel()">Edit critiques</button></div>'+
 (q?'<h3>Quality check · '+({pass:'No flags',review:'Check flagged details',retry:'Retry suggested'})[q.action]+'</h3><p>'+clipTerms(q.reasons.join(' '))+'</p><p class="hint">Median pitch '+units(m.pitch_delta_semitones,' st')+' · RMS '+units(m.level_delta_db,' dB')+' · '+m.duration_seconds.toFixed(2)+' s</p>':'')+
 '<h3>'+esc(r.source)+'</h3><p>'+esc(r.truth)+(r.expected?' Expected '+esc(r.expected)+'.':'')+'</p>'+
 r.reviews.map((v,n)=>'<details><summary>'+(n+1)+' · '+esc(v.model)+' · '+esc(v.arm)+' · '+decisionText(v)+'</summary><p>'+clipTerms(v.evidence)+'</p><details><summary>Unedited response and prompt</summary><p class="hint">In the raw text, “candidate” means the retake and “reference” means the original.</p><p>'+esc(v.evidence)+'</p><p class="hint">'+esc(data.prompts[v.arm]+r.judgeBrief)+'</p></details></details>').join('')+
 (blindFirst?'':'<h3>Your final call</h3>'+choices('outcome',finalCalls,{outcome:outcome(t)}))+
 note('followup','Follow-up notes',t.followup)+
 '<div class="between actions"><small>Records your choice only. No audio is generated.</small><button class="primary" onclick="go(index+1)">'+(index===count-1?'Summary':'Next case')+' →</button></div>'
}
function renderPanel(){
 const t=current()
 $('panel').innerHTML=!t.revealed?blind():details?findings():critique()
 for(const id of ['judgeNote','note','followup'])if($(id))$(id).oninput=e=>{
  if(id==='judgeNote')review().note=e.target.value
  else t[id]=e.target.value
  store(350)
 }
 $('panel').querySelectorAll('[data-field]').forEach(b=>b.onclick=()=>{
  chooseValue(b,['verdict','evidence'].includes(b.dataset.field)?review():t)
  refresh();store()
 })
 refresh()
}
function refresh(){
 if($('reveal'))$('reveal').disabled=!current().decision||(blindFirst&&!current().blind_call)||(row().axis==='emotion'&&!current().emotion)
 if($('blindNext'))$('blindNext').disabled=!rated(row())
 progress()
}
function stop(){players.forEach(p=>p.pause())}
function play(i){
 const p=players[i]
 if(!p)return
 if(!p.paused){p.pause();return}
 stop();p.play().catch(()=>{$('alert').textContent='Playback failed. Try the play button again.'})
}
function track(sha,i){
 const label=row().audio.length===1?'Performance':i===0?'1 · Original':'2 · Retake'
 return '<div class="track"><button class="play" id="play'+i+'" aria-label="Play '+label+'" onclick="play('+i+')">▶</button><div><div class="between"><strong>'+label+'</strong><span class="time" id="time'+i+'"></span></div><canvas aria-label="Seek '+label+'" tabindex="0" id="wave'+i+'" width="900" height="104"></canvas></div></div>'
}
function wire(sha,i){
 const clip=clips[sha],p=players[i]=new Audio(clip.src),c=$('wave'+i),ctx=c.getContext('2d')
 function draw(){
  const style=getComputedStyle(document.body),w=c.width/clip.peaks.length
  ctx.clearRect(0,0,c.width,c.height)
  if(blindFirst&&!current().revealed){
   const frac=p.currentTime/clip.duration
   ctx.fillStyle=style.getPropertyValue('--line')
   ctx.fillRect(0,44,c.width,16)
   ctx.fillStyle=style.getPropertyValue('--accent')
   ctx.fillRect(0,44,c.width*frac,16)
   ctx.beginPath();ctx.arc(12+(c.width-24)*frac,52,12,0,Math.PI*2);ctx.fill()
   $('time'+i).textContent=p.currentTime.toFixed(1)+' s'
   return
  }
  clip.peaks.forEach((v,k)=>{
   const h=3+95*Math.sqrt(v/32768)
   ctx.fillStyle=style.getPropertyValue(k*w<c.width*p.currentTime/clip.duration?'--accent':'--muted')
   ctx.fillRect(k*w,(104-h)/2,w*.68,h)
  })
  $('time'+i).textContent=p.currentTime.toFixed(1)+' / '+clip.duration.toFixed(1)+' s'
 }
 c.onclick=e=>{p.currentTime=clip.duration*e.offsetX/c.clientWidth;draw()}
 c.onkeydown=e=>{if(['ArrowRight','ArrowLeft'].includes(e.key))p.currentTime=Math.max(0,p.currentTime+(e.key==='ArrowRight'?.2:-.2))}
 p.onplay=()=>{$('play'+i).textContent='Ⅱ'}
 p.onpause=()=>{$('play'+i).textContent='▶'}
 p.ontimeupdate=draw;draw()
}
function render(){
 stop();players.forEach(p=>{p.onplay=p.onpause=p.ontimeupdate=null});players=[]
 const r=row(),t=current()
 document.body.classList.toggle('dark',t.revealed===true)
 document.body.classList.toggle('blindTracks',!!blindFirst&&!t.revealed)
 $('screen').innerHTML='<div class="eyebrow">'+fmt(index+1)+' / '+count+' &nbsp; · &nbsp; '+(t.revealed?'Review desk':'Blind audition')+'</div>'+
 '<h1>“'+esc(r.line)+'”</h1><p class="brief">'+(r.audio.length===2?'<strong>Direction for the retake</strong> · ':'')+esc(r.brief)+'</p><div class="grid"><div>'+(r.audio.length===2?'<p class="guide">Compare both clips. Rate only <strong>2 · Retake</strong>.</p>':'')+r.audio.map(track).join('')+
 '<div class="lineup"><button id="loop" aria-pressed="false" onclick="toggleLoop()">↻ Loop</button><small>Press 1'+(r.audio.length===2?' or 2':'')+' to play or pause</small></div>'+
 (t.revealed?ratingBox(t):'')+
 '</div><div id="panel" class="panel"></div></div>'
 r.audio.forEach(wire);renderPanel()
}
function toggleLoop(){
 const loop=!players[0].loop;players.forEach(p=>p.loop=loop);$('loop').setAttribute('aria-pressed',loop)
}
function overview(){
 stop()
 let usable=0,fault=0,unsure=0,scored=0,agree=0,grounded=0,notes=0
 const list=items.map((r,i)=>{
  const saved=state.ratings[r.id]||{},t={...saved,...saved.correction}
  if(rated(r)){usable+=+(t.decision==='usable');fault+=+(t.decision==='fault');unsure+=+(t.decision==='unsure')}
  for(const a of Object.values(t.reviews||{})){
   if(a.verdict){scored++;agree+=+(a.verdict==='agree')}
   if(a.evidence){notes++;grounded+=+(a.evidence==='grounded')}
  }
  return '<button class="jump" onclick="$(\'summary\').close();go('+i+')">'+fmt(i+1)+' · '+r.group+' · '+(rated(r)?esc(usability[t.decision])+' / '+esc(finalCalls[outcome(t)]||'pending'):'unrated')+(done(r)?' ✓':'')+'</button>'
 }).join('')
 $('stats').innerHTML='<h2>Session summary</h2><p><button class="primary" id="summaryExport">Export ratings and notes</button></p><p>'+usable+' usable · '+fault+' unusable · '+unsure+' unsure</p><p>'+agree+' of '+scored+' rated verdicts agreed with · '+grounded+' of '+notes+' explanations grounded</p><p class="hint">Skipped ratings are excluded. Select any case to continue.</p>'+list
 const pending=items.filter(r=>rated(r)&&!state.ratings[r.id].revealed)
 if(blindFirst&&pending.length){
  const reveal=document.createElement('button')
  reveal.textContent='Reveal listeners for rated pairs ('+pending.length+')'
  reveal.id='revealRated'
  reveal.onclick=()=>{
   for(const r of pending)state.ratings[r.id].revealed=true
   $('summary').close();go(items.indexOf(pending[0]))
  }
  $('summaryExport').parentNode.after(reveal)
 }
 $('summaryExport').onclick=()=>$('export').click()
 $('summary').showModal()
}
$('overview').onclick=overview
$('back').onclick=()=>go(index-1)
$('next').onclick=()=>go(index+1)
$('queue').onchange=e=>go(Number(e.target.value))
$('export').onclick=()=>{
 const a=document.createElement('a')
 const rows=items.map(({id,axis,group,reviews,audio})=>({id,axis,group,audio,judges:reviews.map(v=>v.id)}))
 a.href=URL.createObjectURL(new Blob([JSON.stringify({...state,cases:rows},null,2)],{type:'application/json'}))
 a.download='cineforge-ratings-'+new Date().toISOString().replace(/[:.]/g,'-')+'.json';a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),3000)
 if(local){dirty=false;$('status').textContent='Export requested'}
}
$('restore').onclick=()=>$('file').click()
$('file').onchange=async e=>{
 try{
  const file=e.target.files[0]
  if(!file)return
  const saved=JSON.parse(await file.text())
  if(saved.panel!==panel||!saved.ratings||!items.some(r=>r.id===saved.current))throw Error()
  if(dirty&&!confirm('Replace this unsaved session with the imported copy?'))return
  state=saved;dirty=false;go(items.findIndex(r=>r.id===state.current));dirty=false
  $('status').textContent='Imported · export to save'
 }catch{$('alert').textContent='Could not restore this file. Choose a ratings export from this panel.'}
}
document.addEventListener('keydown',e=>{
 if(e.repeat||e.metaKey||e.ctrlKey||e.altKey||document.querySelector('dialog[open]')||['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName))return
 if(e.key==='1'||e.key==='2')play(Number(e.key)-1)
})
async function start(){
 if(local){$('status').textContent='Offline · export to save';$('restore').hidden=false}
 else{
  const res=await fetch('/ratings')
  if(!res.ok)throw Error()
  state=await res.json()
  if(state.panel!==panel)throw Error()
  $('status').textContent='Local autosave'
 }
 index=items.findIndex(r=>r.id===state.current)
 details=!!current().outcome;render()
}
start().catch(()=>{$('alert').textContent='Could not load local ratings. Check the local server and refresh.'})
