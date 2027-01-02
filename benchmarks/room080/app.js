'use strict'
const $ = id => document.getElementById(id)
const pad = n => String(n).padStart(2,'0')
const verdict = {accept:'Yes', unsure:'Unsure', reject:'No'}
const profiles = {reserved:'Dry and reserved', unclear:'Unclear', open:'Warm and open'}
const actions = {keep:'Keep', try:'Good enough, try for better', reject:'Reject'}
const axes = {voice:'Voice', personality:'Personality', profile:'Character type', acting:'Acting', integrity:'Words and audio'}
const questions = [
  ['voice','Does the voice sound like the same speaker throughout?',verdict],
  ['personality','Does a distinct personality come through even as the mood changes?',verdict],
  ['profile','How would you describe the character?',profiles],
  ['acting','Does the acting feel convincing in each moment?',verdict],
  ['integrity','Are all the words correct and the audio clean?',verdict],
  ['action','Would you keep this performance?',actions]
]
let session, results, items, index, players = []
let pending, dirty = false, failed = false, timer, moving = false
const item = () => items[index]
const done = r => questions.every(([key]) => session.ratings[r.id]?.[key])
const finished = () => items.every(done)
function append(parent, tag, text, cls) {
  const el = document.createElement(tag)
  if (cls) el.className = cls
  el.textContent = text
  parent.append(el)
  return el
}
function error(message) {
  $('alert').textContent = message
  $('summary').close()
}
async function request(path, post = false) {
  const options = post ? {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(session)
  } : {}
  const res = await fetch(path, options)
  if (!res.ok) throw Error('Request failed')
  return res.json()
}
function schedule(delay = 0) {
  dirty = true
  if (failed) return
  $('status').textContent = 'Saving…'
  clearTimeout(timer)
  timer = setTimeout(flush, delay)
}
async function write() {
  try {
    const response = await request('/ratings', true)
    session.revision = response.session.revision
    results = response.results
    if (!dirty) $('status').textContent = 'Saved locally'
  } catch {
    failed = true
    $('status').textContent = 'Save failed'
    error('Could not save your changes. Export your ratings here before reloading.')
  }
}
async function flush() {
  clearTimeout(timer)
  while (pending) await pending
  while (!failed && dirty) {
    dirty = false
    pending = write()
    await pending
    pending = null
  }
}
window.addEventListener('beforeunload', event => {
  if (dirty || pending || failed || moving) {
    event.preventDefault()
    event.returnValue = ''
  }
})
async function exportRatings() {
  await flush()
  const a = document.createElement('a')
  if (failed) {
    a.href = URL.createObjectURL(new Blob([JSON.stringify({session,results},null,2)],{type:'application/json'}))
    a.download = 'cineforge-unsaved-ratings.json'
    setTimeout(() => URL.revokeObjectURL(a.href), 10000)
  } else {
    a.href = '/export'
    a.download = ''
  }
  a.click()
}

// A single set of playback controls works for the reel and for individual lines.
let active = -1, sequence = false, boundary
function playbackState() {
  $('playAll').textContent = sequence ? '■ Stop reel' : '▶ Play all'
  Array.from($('players').children).forEach((track,i) => {
    const playing = i === active
    track.classList.toggle('active',playing)
    const b = track.querySelector('button')
    b.textContent = playing ? 'Ⅱ' : '▶'
    b.setAttribute('aria-label',(playing?'Pause':'Play')+' line '+(i+1))
  })
}
function stop() {
  clearTimeout(boundary)
  active = -1
  sequence = false
  for (const player of players) player.pause()
  playbackState()
}
function play(i, all = false, restart = false) {
  stop()
  const player = players[i]
  $('playError').textContent = ''
  if (restart || player.ended) player.currentTime = 0
  active = i
  sequence = all
  playbackState()
  player.play().catch(e => {
    if (e.name !== 'AbortError' && player === players[active]) {
      stop()
      $('playError').textContent = 'Playback paused. Press Play beside line '+(i+1)+' to continue.'
    }
  })
}
function toggle(i) {
  if (active === i) stop()
  else play(i)
}
function renderAudio() {
  stop()
  $('playError').textContent = ''
  $('players').replaceChildren()
  const repeat = item().lines[0] === item().lines[3]
  const scenes = repeat
    ? ['Everyday remark','Quiet warning','Relief at reunion','Everyday remark again']
    : ['Start of shift','Fear · quiet warning','Shock turns to relief','A week later · back to work']
  players = item().clips.map((clip, i) => {
    const track = append($('players'), 'div', '', 'track')
    const b = append(track,'button','▶','play')
    b.setAttribute('aria-label','Play line '+(i+1))
    b.onclick = () => toggle(i)
    const info = append(track,'div','')
    const row = append(info,'div','','between')
    append(row,'strong',pad(i+1)+' · '+scenes[i])
    const time = append(row,'span','—','time')
    append(info,'p','“'+item().lines[i]+'”')
    append(info,'div',item().beats[i],'direction')
    const range = append(info,'input','')
    range.type = 'range'
    range.min = 0
    range.max = 1000
    range.value = 0
    range.setAttribute('aria-label','Seek line '+(i+1))
    const a = new Audio(clip)
    a.onloadedmetadata = a.ontimeupdate = () => {
      range.value = 1000*a.currentTime/a.duration || 0
      time.textContent = a.currentTime.toFixed(1)+' / '+a.duration.toFixed(1)+' s'
    }
    range.oninput = () => {if (a.duration) a.currentTime = a.duration*range.value/1000}
    a.onended = () => {
      if (a !== players[active]) return
      const loop = $('loop').ariaPressed === 'true'
      if (sequence && (i+1 < players.length || loop)) {
        boundary = setTimeout(() => play((i+1)%players.length,true,true),450)
      } else if (loop) play(i,false,true)
      else stop()
    }
    return a
  })
}
$('playAll').onclick = () => {
  if (sequence) stop()
  else play(0,true,true)
}
$('loop').onclick = () => { $('loop').ariaPressed = String($('loop').ariaPressed !== 'true') }
function progress() {
  $('progress').textContent = items.filter(done).length+' of '+items.length+' rated'
  $('advance').disabled = !done(item())
  $('advance').textContent = finished() && !session.revealed ? 'Review & reveal →' :
    index === items.length-1 ? 'Save & summary →' : 'Save & next →'
  $('back').disabled = index === 0
  $('next').disabled = index === items.length-1
  $('queue').value = index
  Array.from($('rail').children).forEach((el,i) => {
    el.className = (done(items[i])?'rated ':'')+(index===i?'here':'')
  })
}
function answer() {
  return session.ratings[item().id] ??= {voice:null,personality:null,profile:null,acting:null,integrity:null,action:null,note:''}
}
function group(key,title,opts) {
  const heading = append($('questions'),'h3',title)
  heading.id = key+'-title'
  const box = append($('questions'),'div','','row')
  box.id = key
  box.setAttribute('role','group')
  box.setAttribute('aria-labelledby',heading.id)
  for (const [choice,label] of Object.entries(opts)) {
    const b = append(box,'button',label)
    b.ariaPressed = String(session.ratings[item().id]?.[key] === choice)
    b.onclick = () => {
      answer()[key] = choice
      for (const other of box.children) other.ariaPressed = String(other===b)
      schedule()
      progress()
    }
  }
}
function renderDetails() {
  const box = $('answer')
  box.replaceChildren()
  if (!session.revealed) return
  const info = results.details[item().id]
  append(box,'h3',info.model+' · '+info.voice)
  append(box,'p','Intended personality · '+profiles[info.role])
  for (const review of info.reviews) {
    const d = append(box,'details','')
    append(d,'summary',review.model)
    for (const [key,label] of Object.entries(axes)) {
      const words = key === 'profile' ? profiles : verdict
      append(d,'p',label+' · '+words[review[key]])
    }
    append(d,'p',review.evidence)
  }
}
function render() {
  $('eyebrow').textContent = session.revealed ? 'Results · Review your ratings' : 'Blind audition · Character continuity'
  $('title').textContent = 'Reel '+pad(index+1)+' of '+items.length
  $('editHint').textContent = session.revealed ? 'Blind ratings preserved.' : 'Edit any reel before reveal.'
  $('phaseHint').textContent = session.revealed ? 'Changes are saved separately.' : 'Reveal after rating every reel.'
  renderAudio()
  renderDetails()
  $('questions').replaceChildren()
  questions.forEach(q => group(...q))
  $('note').value = session.ratings[item().id]?.note ?? ''
  progress()
}
function go(i) {
  if (moving || i<0 || i>=items.length) return
  $('summary').close()
  index = i
  session.current = item().id
  schedule()
  render()
  window.scrollTo(0,0)
}
function load(response) {
  session = response.session
  results = response.results
  items = response.items
  index = items.findIndex(r => r.id === session.current)
  items.forEach((r,i) => {
    $('queue').add(new Option('Reel '+pad(i+1),i))
    const el = append($('rail'),'button','')
    el.ariaLabel = 'Go to reel '+(i+1)
    el.onclick = () => go(i)
  })
  render()
  $('room').hidden = false
  $('overview').disabled = $('export').disabled = false
  $('status').textContent = 'Saved locally'
}
function agreementReport(box, title, stats) {
  const section = append(box,'section','')
  append(section,'h3',title)
  append(section,'p','Matches count only reels where you made a definite call. A listener’s “Unsure” counts as a miss.')
  for (const [key,category] of [['fresh','New scenes'],['calibration','Earlier scenes']]) {
    if (!Object.keys(stats[key]).length) continue
    const {keep,try:retry,reject} = stats.actions[key]
    append(section,'h4',category)
    append(section,'p',keep+' keep · '+retry+' try for better · '+reject+' reject')
    const table = append(section,'table','')
    const head = table.createTHead().insertRow()
    append(head,'th','Matches')
    for (const judge of Object.keys(stats[key])) append(head,'th',judge)
    const body = table.createTBody()
    for (const [axis,label] of Object.entries(axes)) {
      const row = body.insertRow()
      append(row,'th',label)
      for (const rated of Object.values(stats[key])) {
        const stat = rated[axis]
        append(row,'td',stat.total ? stat.matches+' / '+stat.total : '—')
      }
    }
  }
}
async function reveal() {
  if (!finished() || failed || moving || session.revealed) return
  moving = true
  $('room').inert = true
  $('summary').close()
  try {
    await flush()
    if (failed) return
    const response = await request('/reveal',true)
    session = response.session
    results = response.results
    render()
    window.scrollTo(0,0)
  } catch {
    error('Unable to open results. Reload to see your saved ratings.')
  } finally {
    moving = false
    $('room').inert = false
  }
  if (session.revealed) overview()
}
async function overview() {
  if (moving) return
  stop()
  await flush()
  const box = $('stats')
  box.replaceChildren()
  append(box,'p',$('progress').textContent+'. Select a reel to revisit your ratings.')
  const tools = append(box,'div','','row actions')
  const exp = append(tools,'button','Export ratings')
  exp.id = 'summaryExport'
  exp.onclick = exportRatings
  if (!session.revealed) {
    const b = append(tools,'button','Reveal results','primary')
    b.id = 'reveal'
    b.disabled = !finished() || failed
    b.onclick = reveal
    append(box,'p',finished()
      ? 'Revealing the voices and listener results preserves these blind ratings. You can still make separate edits.'
      : 'Answer all six questions for each reel to unlock the results.','hint')
  } else {
    agreementReport(box,'Agreement with your blind ratings',results.blind)
    if (JSON.stringify(results.latest) !== JSON.stringify(results.blind)) {
      agreementReport(box,'Agreement after your edits',results.latest)
    }
  }
  items.forEach((r,i) => {
    const name = 'Reel '+pad(i+1)+(session.revealed?' · '+results.details[r.id].model:'')
    const b = append(box,'button',name,'jump')
    const t = session.ratings[r.id]
    const count = questions.filter(([key]) => t?.[key]).length
    append(b,'span',done(r) ? actions[t.action] : count ? count+' of 6 answered' : 'Unrated')
    b.onclick = () => go(i)
  })
  if (!$('summary').open) $('summary').showModal()
  $('summary').scrollTop = 0
}
$('note').oninput = () => {answer().note = $('note').value; schedule(220)}
$('close').onclick = () => $('summary').close()
$('overview').onclick = overview
$('advance').onclick = () => (finished() && !session.revealed) || index===items.length-1 ? overview() : go(index+1)
$('back').onclick = () => go(index-1)
$('next').onclick = () => go(index+1)
$('queue').onchange = e => go(Number(e.target.value))
$('export').onclick = exportRatings
document.addEventListener('keydown', e => {
  if (!items || moving || e.repeat || $('summary').open || ['TEXTAREA','SELECT','INPUT'].includes(e.target.tagName)) return
  if (['1','2','3','4'].includes(e.key)) toggle(Number(e.key)-1)
})
request('/ratings').then(load).catch(() => error('Unable to load saved ratings. Reload to try again.'))
