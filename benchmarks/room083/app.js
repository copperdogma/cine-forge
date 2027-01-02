'use strict'
const $ = id => document.getElementById(id)
const verdict = {accept:'Yes', unsure:'Unsure', reject:'No'}
const actions = {keep:'Keep', try:'Good enough, try for better', reject:'Reject'}
const strengths = {subtle:'Subtle', moderate:'Moderate', strong:'Strong'}
const exclusive = key => key === 'flat' || key === 'unclear'
const pad = n => String(n).padStart(2, '0')
let session, results, items, guided, tones, index, blind, players = []
let pending, dirty = false, failed = false, timer, moving = false
const item = () => items[index]
const answers = () => blind ? session.ratings : session.guided
const done = r => {
  const t = answers()[r.id]
  if (!blind) return !!(t?.voice && t.drift && t.direction && t.action)
  if (!t?.acting || !Object.keys(t.tones).length) return false
  return Object.entries(t.tones).every(([key,value]) => exclusive(key) || !!value)
}
const finished = () => items.every(done)
const revealed = () => session.phase === 'revealed'
const editingBlind = () => revealed() && blind
function append(parent, tag, text, cls) {
  const el = document.createElement(tag)
  if (cls) el.className = cls
  el.textContent = text
  parent.append(el)
  return el
}
function error(message) {
  $('alert').textContent = message
  if ($('summary').open) $('summary').close()
}
async function request(path, post = false) {
  const options = post ? {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(session)
  } : {}
  const res = await fetch(path, options)
  if (!res.ok) throw Error('Request failed')
  return res.json()
}
function incompleteEdit() {
  return session && editingBlind() && !done(item())
}
function schedule(delay = 0) {
  dirty = true
  if (failed) return
  clearTimeout(timer)
  if (incompleteEdit()) {
    $('status').textContent = 'Finish your edit to save'
    return
  }
  $('status').textContent = 'Saving…'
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
    error('Your changes could not be saved. Export your answers here before reloading.')
  }
}
async function flush() {
  clearTimeout(timer)
  while (pending) await pending
  while (!failed && dirty && !incompleteEdit()) {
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
  if (failed || incompleteEdit()) {
    a.href = URL.createObjectURL(new Blob([JSON.stringify({session,results},null,2)],{type:'application/json'}))
    a.download = 'cineforge-unsaved-ratings.json'
    setTimeout(() => URL.revokeObjectURL(a.href), 10000)
  } else {
    a.href = '/export'
    a.download = ''
  }
  a.click()
}
function stop() {
  for (const player of players) player.pause()
}
function toggle(i) {
  const player = players[i]
  if (!player) return
  if (!player.paused) return player.pause()
  stop()
  player.play().catch(e => {
    if (e.name !== 'AbortError') error('Unable to play this recording.')
  })
}
function renderAudio() {
  stop()
  $('players').replaceChildren()
  const clips = blind ? [item().clip] : [item().clip, item().baseline]
  players = clips.map((clip, i) => {
    const label = i ? 'Neutral reference' : 'Performance to rate'
    const track = append($('players'), 'div', '', 'track')
    const button = append(track, 'button', '▶', 'play')
    const info = append(track, 'div', '')
    const row = append(info, 'div', '', 'between')
    append(row, 'strong', label)
    const time = append(row, 'span', '—', 'time')
    const range = append(info, 'input', '')
    range.type = 'range'
    range.min = 0
    range.max = 1000
    range.value = 0
    range.setAttribute('aria-label','Seek ' + label)
    const a = new Audio(clip)
    a.loop = $('loop').ariaPressed === 'true'
    button.setAttribute('aria-label', 'Play ' + label)
    button.onclick = () => toggle(i)
    a.onplay = () => {
      track.classList.add('active')
      button.textContent = 'Ⅱ'
      button.ariaLabel = 'Pause ' + label
    }
    a.onpause = () => {
      track.classList.remove('active')
      button.textContent = '▶'
      button.ariaLabel = 'Play ' + label
    }
    a.onloadedmetadata = a.ontimeupdate = () => {
      range.value = 1000*a.currentTime/a.duration || 0
      time.textContent = a.currentTime.toFixed(1)+' / '+a.duration.toFixed(1)+' s'
    }
    range.oninput = () => {if (a.duration) a.currentTime = a.duration*range.value/1000}
    return a
  })
}
function progress() {
  $('progress').textContent = items.filter(done).length + ' of ' + items.length + ' rated'
  $('advance').disabled = !done(item())
  $('advance').textContent = finished() && !revealed()
    ? (blind ? 'Review & start pass 2 →' : 'Review & reveal →')
    : index === items.length-1 ? 'Save & summary →' : 'Save & next →'
  $('back').disabled = index === 0
  $('next').disabled = index === items.length-1
  $('queue').value = index
  Array.from($('rail').children).forEach((el,i) => {
    el.className = (done(items[i]) ? 'rated ' : '') + (index === i ? 'here' : '')
  })
  for (const id of ['overview', 'switch', 'queue']) $(id).disabled = incompleteEdit()
  if (incompleteEdit()) {
    $('back').disabled = $('next').disabled = true
  }
  $('rail').inert = incompleteEdit()
  $('note').placeholder = blind && 'other' in (answers()[item().id]?.tones ?? {})
    ? 'How would you describe the tone?' : 'What did you hear?'
}
function answer() {
  return answers()[item().id] ??= blind ? {tones:{}, primary:null, acting:null, note:''}
    : {voice:null, drift:null, direction:null, action:null, note:''}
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
    b.ariaPressed = String(answers()[item().id]?.[key] === choice)
    b.onclick = () => {
      answer()[key] = choice
      for (const other of box.children) other.ariaPressed = String(other===b)
      schedule()
      progress()
    }
  }
}
function describeTones(values, primary) {
  return Object.entries(values).map(([key,value]) =>
    (primary===key ? '★ ' : '') + tones[key] + (value ? ' ('+strengths[value]+')' : '')
  ).join(', ')
}
function intensityRows() {
  const box = $('intensity')
  box.replaceChildren()
  const t = answers()[item().id]
  const selected = Object.keys(t?.tones ?? {}).filter(key=>!exclusive(key))
  if (!selected.length) return
  append(box,'h3','How strong is each emotion?')
  append(box,'p','Rate each one. You can star the main emotion if one stands out.','hint')
  for (const key of selected) {
    const row = append(box,'div','','strength')
    row.dataset.tone = key
    const label = append(row,'div','','between')
    append(label,'strong',tones[key])
    const star = append(label,'button','','primaryTone')
    star.setAttribute('aria-label','Mark '+tones[key]+' as primary')
    star.onclick = () => {
      t.primary = t.primary === key ? null : key
      for (const b of box.querySelectorAll('.primaryTone')) {
        const active = b.closest('.strength').dataset.tone === t.primary
        b.ariaPressed = String(active)
        b.textContent = active ? '★ Primary' : '☆ Primary'
      }
      schedule()
    }
    star.ariaPressed = String(t.primary===key)
    star.textContent = t.primary===key ? '★ Primary' : '☆ Primary'
    const choices = append(row,'div','','row')
    choices.setAttribute('role','group')
    choices.setAttribute('aria-label',tones[key]+' intensity')
    for (const [value,name] of Object.entries(strengths)) {
      const choice = append(choices,'button',name)
      choice.dataset.value = value
      choice.ariaPressed = String(t.tones[key]===value)
      choice.onclick = () => {
        t.tones[key] = value
        for (const b of choices.children) b.ariaPressed = String(b===choice)
        schedule()
        progress()
      }
    }
  }
}
function pickTones() {
  const heading = append($('questions'),'h3','Which emotions could you hear?')
  heading.id = 'tone-title'
  append($('questions'),'p','Choose all that fit, even if you’re torn between them. Tap again to remove.','hint')
  const box = append($('questions'),'div','','row')
  box.id = 'tone'
  box.setAttribute('role','group')
  box.setAttribute('aria-labelledby',heading.id)
  for (const [key,label] of Object.entries(tones)) {
    const b = append(box,'button',label)
    b.dataset.tone = key
    b.ariaPressed = String(key in (answers()[item().id]?.tones ?? {}))
    b.onclick = () => {
      const t = answer()
      if (key in t.tones) delete t.tones[key]
      else {
        if (exclusive(key)) t.tones = {}
        else {
          delete t.tones.flat
          delete t.tones.unclear
        }
        t.tones[key] = null
      }
      if (!(t.primary in t.tones)) t.primary = null
      for (const other of box.children) other.ariaPressed = String(other.dataset.tone in t.tones)
      intensityRows()
      schedule()
      progress()
    }
  }
  append($('questions'),'div','').id = 'intensity'
  intensityRows()
}
function renderDetails() {
  const box = $('answer')
  box.replaceChildren()
  if (!revealed()) return
  const info = blind ? Object.values(results.details).find(d => d.blind_id===item().id) : results.details[item().id]
  append(box,'h3',info.model+' · '+info.voice)
  append(box,'p',info.arm === 'front' ? 'Acting cues at the start' : 'Second acting cue midway through')
  append(box,'p','Intended tone · '+tones[info.tone])
  if (blind) append(box,'p',info.direction)
  for (const review of info.reviews) {
    const d = append(box,'details','')
    append(d,'summary',review.model)
    append(d,'p','Emotions heard · '+describeTones(review.tones,review.primary))
    append(d,'p','Convincing acting · '+verdict[review.acting])
    append(d,'p','Same voice · '+verdict[review.voice])
    append(d,'p','Changed speaker during take · '+verdict[review.drift])
    append(d,'p','Followed direction · '+verdict[review.direction])
    append(d,'p',review.evidence)
  }
}
function render() {
  const r = item()
  $('eyebrow').textContent = pad(index+1)+' / '+items.length+' · '+ (
    revealed() ? (blind ? 'Review first impressions' : 'Review direction ratings') :
    blind ? 'Pass 1 of 2 · First impressions' : 'Pass 2 of 2 · Direction')
  $('line').textContent = '“'+r.line+'”'
  $('brief').hidden = blind
  $('target').textContent = r.direction || ''
  $('context').textContent = r.context || ''
  $('guide').textContent = blind ?
    'Listen for changes in feeling as the line unfolds. You’ll see the direction in the second pass.' :
    'Rate the performance. Use the neutral reference only to check whether the speaker sounds the same.'
  if (editingBlind()) $('guide').textContent = 'Changes are saved separately from your original blind answers.'
  $('shortcut').textContent = blind ? 'Press 1 to play or pause.' : '1 for performance · 2 for reference'
  $('switch').hidden = !revealed()
  $('switch').textContent = blind ? 'Review pass 2' : 'Review pass 1'
  $('editHint').textContent = revealed() ? 'Blind ratings preserved.' : 'Revisit any take in this pass.'
  $('phaseHint').textContent = revealed() ? 'Corrections saved separately' :
    blind ? 'Start pass 2 after rating all takes' : 'Reveal after rating all takes'
  renderAudio()
  renderDetails()
  $('questions').replaceChildren()
  if (blind) {
    pickTones()
    group('acting','Does the acting sound convincing?',verdict)
  } else {
    group('voice','Does this sound like the same speaker as the reference?',verdict)
    group('drift','Does the voice change to a different speaker during this take?',verdict)
    group('direction','Does the performance convey the full direction?',verdict)
    append($('questions'),'p','When two emotions are requested, listen for both.','hint')
    group('action','Would you keep the performance?',actions)
  }
  $('note').value = answers()[item().id]?.note ?? ''
  progress()
}
function setup(list, first = 0) {
  items = list
  index = first
  $('queue').replaceChildren()
  $('rail').replaceChildren()
  const name = 'Take'
  items.forEach((r,i) => {
    $('queue').add(new Option(name+' '+pad(i+1),i))
    const el = append($('rail'),'button','')
    el.ariaLabel = 'Go to '+name.toLowerCase()+' '+(i+1)
    el.onclick = () => go(i)
  })
  render()
  window.scrollTo(0,0)
}
function go(i) {
  if (moving || i < 0 || i >= items.length) return
  $('summary').close()
  index = i
  if (!editingBlind()) {
    session.current = item().id
    schedule()
  }
  render()
  window.scrollTo(0,0)
}
function load(response) {
  session = response.session
  results = response.results
  tones = response.tones
  blind = session.phase === 'blind'
  if (!blind) guided = response.items
  setup(response.items,response.items.findIndex(r => r.id === session.current))
  $('room').hidden = false
  $('overview').disabled = $('export').disabled = false
  $('status').textContent = 'Saved locally'
}
async function transition(fetchData) {
  if (failed || moving) return
  stop()
  moving = true
  $('room').inert = true
  $('summary').close()
  try {
    await flush()
    if (!failed) await fetchData()
  } catch {
    error('Unable to open this pass. Reload to return to your saved answers.')
  } finally {
    moving = false
    $('room').inert = false
  }
}
async function advance() {
  if (!finished() || revealed()) return
  await transition(async () => {
    load(await request('/advance',true))
  })
  if (revealed()) overview()
}
function report(title, r) {
  const section = append($('stats'),'section','')
  append(section,'h3',title)
  append(section,'p','Matches count only your definite ratings. A judge’s uncertain answer counts as a miss on those ratings.')
  for (const [key,category] of [['broad','Broad emotions'],['nuanced','Subtle emotions']]) {
    const judges = Object.keys(r[key])
    append(section,'h4',category)
    const table = append(section,'table','')
    const tr = append(table,'tr','')
    append(tr,'th','Agreement')
    for (const j of judges) append(tr,'th',j)
    for (const [axis,label] of Object.entries({acting:'Acting',voice:'Same speaker',drift:'Speaker change',direction:'Direction'})) {
      const row = append(table,'tr','')
      append(row,'th',label)
      for (const j of judges) {
        const n = r[key][j][axis]
        append(row,'td',n.total ? n.matches+' / '+n.total : '—')
      }
    }
  }
}
async function overview() {
  if (moving) return
  stop()
  await flush()
  const box = $('stats')
  box.replaceChildren()
  append(box,'p',$('progress').textContent+'. Select a take to revisit it.')
  if (results) {
    report('Original ratings',results.blind)
    if (JSON.stringify(results.blind)!==JSON.stringify(results.latest)) report('After your edits',results.latest)
  }
  const tools = append(box,'div','','row actions')
  const exp = append(tools,'button','Export ratings')
  exp.id = 'summaryExport'
  exp.onclick = exportRatings
  if (!revealed()) {
    const b = append(tools,'button',blind ? 'Start pass 2 · See directions →' : 'Reveal results','primary')
    b.id = 'advancePhase'
    b.disabled = !finished() || failed
    b.onclick = advance
    append(box,'p',blind ?
      'Pass 2 saves your first impressions and shuffles the takes. You can edit your first ratings again after the reveal.' :
      'Reveal the generators and judges once you finish all takes. You can edit both passes afterward. Your original ratings will be preserved.','hint')
  }
  items.forEach((r,i) => {
    const b = append(box,'button','Take '+pad(i+1),'jump')
    const t = answers()[r.id]
    append(b,'span',!done(r) ? (t?'In progress':'Unrated') : blind ? describeTones(t.tones,t.primary)+' · Acting '+verdict[t.acting] : actions[t.action])
    b.onclick = () => go(i)
  })
  if (!$('summary').open) $('summary').showModal()
  $('summary').scrollTop = 0
}
$('switch').onclick = () => transition(async () => {
  if (blind) {
    blind = false
    setup(guided,guided.findIndex(r=>r.id===session.current))
  } else {
    const payload = await request('/blind')
    const id = results.details[item().id].blind_id
    blind = true
    setup(payload.items,payload.items.findIndex(r=>r.id===id))
  }
})
$('note').oninput = () => {answer().note = $('note').value; schedule(220)}
$('close').onclick = () => $('summary').close()
$('overview').onclick = overview
$('advance').onclick = () => (finished() && !revealed()) || index===items.length-1 ? overview() : go(index+1)
$('back').onclick = () => go(index-1)
$('next').onclick = () => go(index+1)
$('queue').onchange = e => go(Number(e.target.value))
$('loop').onclick = () => {
  $('loop').ariaPressed = String($('loop').ariaPressed!=='true')
  for (const a of players) a.loop = $('loop').ariaPressed === 'true'
}
$('export').onclick = exportRatings
document.addEventListener('keydown',e => {
  if(e.repeat || $('summary').open || ['TEXTAREA','SELECT'].includes(e.target.tagName)) return
  if(['1','2'].includes(e.key)) toggle(Number(e.key)-1)
})
request('/ratings').then(load).catch(() => error('Unable to load saved ratings. Reload to try again.'))
