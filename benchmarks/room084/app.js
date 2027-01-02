'use strict'
const $ = id => document.getElementById(id)
const verdict = {accept:'Yes', unsure:'Unsure', reject:'No'}
const kinds = {plausible:'Acting direction', audience:'Audience', range:'Emotional range', direction:'Acting direction', continuity:'Voice continuity'}
const guides = {
  plausible:'A different reading can still work. Choose No if the acting clearly misses the brief, or Unsure if it’s hard to tell.',
  audience:'Listen for who the speaker has in mind. Choose Unsure if several answers feel equally plausible.',
  range:'Listen to how the actor says the line. Choose the feelings you can hear in the delivery.',
  direction:'Read the scene and direction, then listen for the performance they call for.',
  continuity:'Compare the voices across both recordings. The words and delivery may differ.'
}
const strengths = {subtle:'Subtle', moderate:'Moderate', strong:'Strong'}
const exclusive = key => key === 'flat' || key === 'unclear'
const pad = n => String(n).padStart(2, '0')
let session, results, items, tones, index, players = []
let pending, dirty = false, failed = false, timer, moving = false
const item = () => items[index]
const answers = () => session.ratings
const done = r => {
  const t = answers()[r.id]
  if (r.kind !== 'range') return !!t?.decision
  if (!t || !Object.keys(t.tones).length) return false
  return Object.entries(t.tones).every(([key,value]) => exclusive(key) || !!value)
}
const finished = () => items.every(done)
const revealed = () => session.phase === 'revealed'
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
  return session && revealed() && !done(item())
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
  const clips = item().kind === 'continuity' ? [item().clip, item().baseline] : [item().clip]
  players = clips.map((clip, i) => {
    const label = clips.length === 1 ? 'Performance' : 'Clip '+(i+1)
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
    ? 'Review & reveal →'
    : index === items.length-1 ? 'Save & summary →' : 'Save & next →'
  $('back').disabled = index === 0
  $('next').disabled = index === items.length-1
  $('queue').value = index
  Array.from($('rail').children).forEach((el,i) => {
    el.className = (done(items[i]) ? 'rated ' : '') + (index === i ? 'here' : '')
  })
  for (const id of ['overview', 'queue']) $(id).disabled = incompleteEdit()
  if (incompleteEdit()) {
    $('back').disabled = $('next').disabled = true
  }
  $('rail').inert = incompleteEdit()
  $('note').placeholder = 'other' in (answers()[item().id]?.tones ?? {})
    ? 'How would you describe the tone?' : 'What did you hear?'
}
function choices(r) {
  return r.kind === 'audience' ? tones : verdict
}
function answer() {
  if (item().kind === 'audience') return answers()[item().id] ??= {decision:null, note:''}
  return answers()[item().id] ??= {tones:{}, primary:null, decision:null, note:''}
}
function decision(title) {
  const key = 'decision'
  const heading = append($('questions'),'h3',title)
  heading.id = key+'-title'
  const box = append($('questions'),'div','','row')
  box.id = key
  if (item().kind === 'audience') box.classList.add('audience')
  box.setAttribute('role','group')
  box.setAttribute('aria-labelledby',heading.id)
  for (const [choice,label] of Object.entries(choices(item()))) {
    const b = append(box,'button',label)
    b.dataset.value = choice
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
  const info = results.details[item().id]
  if (info.cue) {
    append(box,'h3','What the actor was asked to do')
    append(box,'p',info.cue)
    append(box,'p','Judge the delivery against the scene direction above. These instructions may differ from what you heard.','hint')
  } else if (info.audience) {
    append(box,'h3','Intended listener')
    append(box,'p',info.audience)
    if (info.context) {
      append(box,'h3','Acting direction')
      append(box,'p',info.context)
      append(box,'p','Several readings may fit. Each judge chose once, then estimated the chances in a separate listen.','hint')
    }
  } else {
    append(box,'h3',info.model+' · '+info.voice)
    append(box,'p',info.target)
  }
  for (const review of info.reviews) {
    const d = append(box,'details','')
    append(d,'summary',review.model)
    if (!review.probabilities) {
      append(d,'p',review.answer,'verdict')
      append(d,'p',review.evidence)
      continue
    }
    append(d,'p','Single choice · '+review.answer,'verdict')
    append(d,'p',review.evidence)
    const ranking = Object.entries(review.probabilities).sort((a,b) => b[1]-a[1])
    const lead = review.top === 'tie' ? 'Tie for first' : tones[review.top]
    append(d,'p','Probability estimate · '+lead,'verdict')
    const list = append(d,'dl','','probabilities')
    for (const [key,percentage] of ranking) {
      append(list,'dt',tones[key])
      append(list,'dd',percentage+'%')
    }
  }
}
function render() {
  const r = item()
  const paired = r.kind === 'continuity'
  $('eyebrow').textContent = pad(index+1)+' / '+pad(items.length)+' · '+kinds[r.kind]
  $('line').textContent = r.kind === 'audience' ? 'Who are they speaking to?' : paired ? 'Listen to both clips' : '“'+r.line+'”'
  $('brief').hidden = !['direction','plausible'].includes(r.kind)
  $('target').textContent = r.direction || ''
  $('context').textContent = r.context || ''
  $('guide').textContent = guides[r.kind]
  $('shortcut').textContent = paired ? '1 for clip 1 · 2 for clip 2' : 'Press 1 to play or pause.'
  $('editHint').textContent = revealed() ? 'Blind ratings preserved.' : 'You can revisit any answer.'
  $('phaseHint').textContent = revealed() ? 'Corrections saved separately' : 'One pass · Judges hidden until reveal'
  renderAudio()
  renderDetails()
  $('questions').replaceChildren()
  if (r.kind === 'range') pickTones()
  else if (r.kind === 'audience') decision('Choose the closest match')
  else if (r.kind === 'plausible') decision('Is this a reasonable way to play the scene?')
  else decision(paired ? 'Do both clips sound like the same actor?' : 'Does the performance fit the direction?')
  $('note').value = answers()[item().id]?.note ?? ''
  progress()
}
function setup(list, first = 0) {
  items = list
  index = first
  $('queue').replaceChildren()
  $('rail').replaceChildren()
  const name = 'Card'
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
  session.current = item().id
  schedule()
  render()
  window.scrollTo(0,0)
}
function load(response) {
  session = response.session
  results = response.results
  tones = response.tones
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
    error('Unable to reveal results. Reload to return to your saved answers.')
  } finally {
    moving = false
    $('room').inert = false
  }
}
async function advance() {
  if (!finished() || revealed()) return
  await transition(async () => {
    const response = await request('/advance',true)
    session = response.session
    results = response.results
    load({session,results,tones,items})
  })
  if (revealed()) overview()
}
async function overview() {
  if (moving) return
  stop()
  await flush()
  const box = $('stats')
  box.replaceChildren()
  $('heading').textContent = revealed() ? 'Review results' : 'Session summary'
  append(box,'p',$('progress').textContent+'. '+(revealed()
    ? 'Open a card to compare the two judges’ answers. Your blind ratings are preserved.'
    : 'Open a card to review your answer.'))
  const tools = append(box,'div','','row actions')
  const exp = append(tools,'button','Export ratings')
  exp.id = 'summaryExport'
  exp.onclick = exportRatings
  if (!revealed()) {
    const b = append(tools,'button','Reveal results','primary')
    b.id = 'advancePhase'
    b.disabled = !finished() || failed
    b.onclick = advance
    const topic = item().kind === 'plausible' ? 'actor instructions' : item().kind === 'audience' ? 'intended listeners' : 'voices'
    append(box,'p',finished()
      ? 'Reveal the '+topic+' and judge feedback. You can still edit your ratings afterward.'
      : 'Rate all cards to reveal the '+topic+' and judge feedback.','hint')
  }
  items.forEach((r,i) => {
    const b = append(box,'button','','jump')
    append(b,'strong',pad(i+1)+' · '+kinds[r.kind])
    if (index === i) b.setAttribute('aria-current','true')
    const t = answers()[r.id]
    if (!done(r)) b.classList.add('unrated')
    append(b,'span',!done(r) ? (t?'In progress':'Unrated') : r.kind==='range'
      ? describeTones(t.tones,t.primary) : choices(r)[t.decision])
    b.onclick = () => go(i)
  })
  if (!$('summary').open) $('summary').showModal()
  $('summary').scrollTop = 0
}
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
  if(!session || moving || e.repeat || $('summary').open || ['TEXTAREA','SELECT'].includes(e.target.tagName)) return
  if(['1','2'].includes(e.key)) toggle(Number(e.key)-1)
})
request('/ratings').then(load).catch(() => error('Unable to load saved ratings. Reload to try again.'))
