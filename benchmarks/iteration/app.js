const $=id=>document.getElementById(id), items=data.items, three=data.three, marks=three?['A','B','C']:['A','B'], axes=three?['overall']:['direction','acting','overall']
const titles=three?['Which take would you keep?']:['Which take follows the direction better?','Which performance sounds more convincing?','Which take would you keep overall?']
const pad=n=>String(n).padStart(2,'0')
const empty=()=>three?{overall:null,note:''}:({direction:null,acting:null,overall:null,note:''})
let state,result,index=0,audio=[],timer,dirty=false,writing=null,failed=false
const row=()=>items[index], rating=()=>state.ratings[row().id]??=empty()
const done=r=>axes.every(k=>state.ratings[r.id]?.[k])
const finished=()=>items.every(done)
const labels={wins:'System pick',losses:'First take',ties:'Tie',neither:'Neither',unchanged:'Unchanged'}
const choiceText=t=>t==='none'?'Reject all three':'Take '+t
const revealText=p=>three?
  p.order.map((n,i)=>marks[i]+' = '+['first take','first revision','second revision'][n]).join(' · ')+' · System pick '+p.pick
  :p.selected===0?'The system kept the first take. A and B are identical.':
  'First take '+(p.pick==='A'?'B':'A')+' · System pick '+p.pick+' (take '+(p.selected+1)+')'
function error(message){
 failed=true
 $('status').textContent='Save failed'
 $('alert').textContent=message
}
function schedule(ms=0){
 dirty=true
 clearTimeout(timer)
 if(failed)return
 $('status').textContent='Saving…'
 timer=setTimeout(()=>flush(),ms)
}
async function send(reveal){
 try{
  const res=await fetch(reveal?'/reveal':'/ratings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(state),keepalive:true})
  if(!res.ok)throw Error()
  const saved=await res.json()
  state.revision=saved.session.revision
  state.revealed_at=saved.session.revealed_at
  result=saved.result
 }catch{
  error('Could not save. Export your ratings before reloading. Another tab may have made changes.')
 }
}
async function flush(reveal=false){
 clearTimeout(timer)
 while(writing)await writing
 if(failed||(!dirty&&!reveal))return
 dirty=false
 writing=send(reveal)
 await writing
 writing=null
 if(failed)return
 if(dirty)return flush()
 $('status').textContent='Saved locally'
}
window.addEventListener('beforeunload',event=>{
 if(dirty||writing||failed){event.preventDefault();event.returnValue=''}
})
function progress(){
 $('progress').textContent=items.filter(done).length+' of '+items.length+' rated'
 $('advance').disabled=!done(row())
 $('advance').textContent=index===items.length-1||finished()?'Save & summary →':'Save & next →'
 $('back').disabled=index===0
 $('next').disabled=index===items.length-1
 $('queue').value=index
 for(const [i,b] of Array.from($('rail').children).entries()){
  b.className=(done(items[i])?'rated ':'')+(i===index?'here':'')
 }
}
function toggle(i){
 const a=audio[i]
 if(a.paused){
  audio.forEach(other=>{if(a!==other)other.pause()})
  a.play().catch(e=>{if(e.name!=='AbortError')$('alert').textContent='Unable to play this recording.'})
 }else a.pause()
}
function players(){
 for(const a of audio)a.pause()
 $('players').replaceChildren()
 audio=marks.map((m,i)=>{
  const part=document.createElement('div')
  part.className='track'
  part.innerHTML='<button class="play" aria-label="Play take '+m+'">▶</button><div><div class="between"><strong>Take '+m+'</strong><span class="time">0.0 s</span></div><input type="range" aria-label="Seek take '+m+'" value="0" min="0" max="1000"></div>'
  $('players').append(part)
  const a=new Audio(row().clips[m]), button=part.querySelector('button'), range=part.querySelector('input')
  a.loop=$('loop').ariaPressed==='true'
  button.onclick=()=>toggle(i)
  a.onplay=()=>{button.textContent='Ⅱ';button.ariaLabel='Pause take '+m}
  a.onpause=()=>{button.textContent='▶';button.ariaLabel='Play take '+m}
  a.ontimeupdate=()=>{
   range.value=1000*a.currentTime/a.duration||0
   part.querySelector('.time').textContent=a.currentTime.toFixed(1)+' s'
  }
  range.oninput=()=>{if(a.duration)a.currentTime=a.duration*range.value/1000}
  return a
 })
}
function render(){
 const item=row(),t=rating()
 $('eyebrow').textContent=pad(index+1)+' / '+pad(items.length)+' · '+(result?'Review':'Blind comparison')
 $('line').textContent='“'+item.line+'”'
 $('brief').textContent=item.brief
 $('answer').textContent=result?revealText(result.latest.pairs[item.id]):''
 players()
 $('questions').replaceChildren()
 axes.forEach((axis,i)=>{
  const title=document.createElement('h3'),group=document.createElement('div')
  title.id=axis+'-title';title.textContent=titles[i]
  group.className='row';group.id=axis
  group.setAttribute('role','group');group.setAttribute('aria-labelledby',title.id)
  for(const opt of three?[...marks,'none']:['A','B','tie',...(axis==='overall'?['neither']:[])]){
   const b=document.createElement('button')
   b.textContent=three?choiceText(opt):opt[0].toUpperCase()+opt.slice(1)
   b.ariaPressed=String(t[axis]===opt)
   b.onclick=()=>{
    t[axis]=opt
    for(const other of group.children)other.ariaPressed=String(other===b)
    schedule();progress()
   }
   group.append(b)
  }
  $('questions').append(title,group)
 })
 $('note').value=t.note
 $('note').oninput=()=>{t.note=$('note').value;schedule(250)}
 progress()
}
function go(i){
 if(i<0||i>=items.length)return
 $('summary').close()
 index=i
 state.current=row().id
 render()
 schedule()
 window.scrollTo(0,0)
}
function results(scores,title){
 const counts=scores.counts
 const block=document.createElement('section')
 if(three){
  block.innerHTML='<h3>'+title+'</h3><p>'+counts.alternate+' chose another take · '+counts.matched+' kept the system pick · '+counts.rejected+' rejected all three</p>'
  $('stats').append(block)
  return
 }
 block.innerHTML='<h3>'+title+'</h3><table><thead><tr><th>Measure</th><th>Wins</th><th>Losses</th><th>Ties</th><th>Neither</th><th>Same pick</th></tr></thead><tbody>'+
 axes.map((k,i)=>'<tr><th>'+['Direction','Acting','Overall'][i]+'</th>'+Object.keys(labels).map(j=>'<td>'+counts[k][j]+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
 $('stats').append(block)
}
async function overview(){
 for(const a of audio)a.pause()
 await flush()
 const box=$('stats')
 box.innerHTML='<p>'+$('progress').textContent+'. Select a scene to revisit it.</p>'
 if(result){
  results(result.blind,three?'Your blind choices':'System pick vs. first take')
  if(JSON.stringify(result.latest.pairs)!==JSON.stringify(result.blind.pairs))results(result.latest,'After your edits')
  if(!three)box.insertAdjacentHTML('beforeend','<p class="hint">Wins favor the system pick. Losses favor the first take. Same pick means the system kept the first take, so both clips were identical.</p>')
 }
 const tools=document.createElement('div')
 tools.className='row actions'
 tools.innerHTML='<button id="summaryExport">Export ratings</button>'
 box.append(tools)
 $('summaryExport').onclick=()=>$('export').click()
 if(!result){
  const b=document.createElement('button')
  b.className='primary';b.id='reveal'
  b.disabled=!finished()||failed
  b.textContent='Reveal results'
  b.onclick=async()=>{
   b.disabled=true
   await flush(true)
   if(!failed){render();overview()}
  }
  tools.append(b)
  box.insertAdjacentHTML('beforeend','<p class="hint">Reveal after rating all pairs. This saves your blind answers separately from later edits.</p>')
 }
 items.forEach((r,i)=>{
  const b=document.createElement('button'),t=state.ratings[r.id]
  b.className='jump';b.onclick=()=>go(i)
  b.textContent=pad(i+1)+' · '+r.line
  const d=document.createElement('span')
  d.textContent=done(r)?three?choiceText(t.overall):'Direction '+t.direction+' · Acting '+t.acting+' · Overall '+t.overall:'Unrated'
  if(result)d.textContent+=' · '+revealText(result.latest.pairs[r.id])
  b.append(d);box.append(b)
 })
 if(!$('summary').open)$('summary').showModal()
 $('summary').scrollTop=0
}
$('close').onclick=()=>$('summary').close()
$('overview').onclick=overview
$('advance').onclick=()=>finished()||index===items.length-1?overview():go(index+1)
$('next').onclick=()=>go(index+1)
$('back').onclick=()=>go(index-1)
$('queue').onchange=e=>go(Number(e.target.value))
$('loop').onclick=()=>{
 $('loop').ariaPressed=String($('loop').ariaPressed!=='true')
 for(const a of audio)a.loop=$('loop').ariaPressed==='true'
}
$('export').onclick=async()=>{
 await flush()
 const blob=new Blob([JSON.stringify({session:state,result,lines:items.map(({id,line,brief})=>({id,line,brief}))},null,2)],{type:'application/json'})
 const a=document.createElement('a')
 a.href=URL.createObjectURL(blob);a.download='cineforge-comparison-'+state.revision+'.json'
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000)
}
document.addEventListener('keydown',e=>{
 if(!audio.length||e.repeat||$('summary').open||['TEXTAREA','SELECT'].includes(e.target.tagName))return
 if(e.key==='1'||e.key==='2'||(three&&e.key==='3'))toggle(Number(e.key)-1)
})
async function start(){
 if(three){
  document.title='CineForge · Three-take audition'
  document.body.classList.add('three')
  document.querySelector('.guide').textContent='Listen in any order. Choose the take you’d use for this direction, or reject all three.'
  document.querySelector('.listen .hint').textContent='Press 1, 2 or 3 to play or pause.'
  document.querySelector('footer span').textContent='Reveal after rating all four scenes'
 }
 const res=await fetch('/ratings')
 if(!res.ok)throw Error()
 const saved=await res.json()
 state=saved.session;result=saved.result
 if(state.panel!==data.panel)throw Error()
 index=items.findIndex(r=>r.id===state.current)
 items.forEach((r,i)=>{
  $('queue').add(new Option((three?'Scene ':'Pair ')+pad(i+1),i))
  const b=document.createElement('button')
  b.ariaLabel=(three?'Go to scene ':'Go to pair ')+(i+1);b.onclick=()=>go(i)
  $('rail').append(b)
 })
 render()
 $('room').hidden=false
 $('overview').disabled=false
 $('export').disabled=false
 $('status').textContent='Saved locally'
}
start().catch(()=>error('Unable to load the saved session. Reload this page.'))
