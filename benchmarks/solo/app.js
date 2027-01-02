'use strict'
const $ = id => document.getElementById(id)
const actions = {keep:'Keep', try:'Good enough, try for better', reject:'Reject'}
const picks = {A:'Take A', B:'Take B', C:'Take C', tie:'Tie', none:'Reject all three'}
const pad = n => String(n).padStart(2, '0')
let session, results, items, comparison, index, solo, players = []
let pending, dirty = false, failed = false, timer, moving = false
const item = () => items[index]
const answers = () => solo ? session.ratings : session.choices
const done = r => {
  const t = answers()[r.id]
  return solo ? !!(t?.quality && t.action) : !!t?.pick
}
const finished = () => items.every(done)
const revealed = () => session.phase === 'revealed'
const editingSolo = () => revealed() && solo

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
    error('Your changes could not be saved. Export your answers here before reloading.')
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
  players = Object.keys(item().clips).sort().map((letter, i) => {
    const label = solo ? 'Performance' : 'Take ' + letter
    const track = append($('players'), 'div', '', 'track')
    const button = append(track, 'button', '▶', 'play')
    const info = append(track, 'div', '')
    const row = append(info, 'div', '', 'between')
    append(row, 'strong', label)
    const time = append(row, 'span', '0.0 s', 'time')
    const range = append(info, 'input', '')
    range.type = 'range'
    range.min = 0
    range.max = 1000
    range.value = 0
    range.setAttribute('aria-label','Seek ' + label)
    const a = new Audio(item().clips[letter])
    a.loop = $('loop').ariaPressed === 'true'
    button.setAttribute('aria-label', 'Play ' + label)
    button.onclick = () => toggle(i)
    a.onplay = () => {button.textContent = 'Ⅱ'; button.ariaLabel = 'Pause ' + label}
    a.onpause = () => {button.textContent = '▶'; button.ariaLabel = 'Play ' + label}
    a.ontimeupdate = () => {
      range.value = 1000*a.currentTime/a.duration || 0
      time.textContent = a.currentTime.toFixed(1) + ' s'
    }
    range.oninput = () => {if (a.duration) a.currentTime = a.duration*range.value/1000}
    return a
  })
}
function progress() {
  $('progress').textContent = items.filter(done).length + ' of ' + items.length + ' rated'
  $('advance').disabled = !done(item())
  $('advance').textContent = finished() && !revealed()
    ? (solo ? 'Review & compare →' : 'Review & reveal →')
    : index === items.length-1 ? 'Save & summary →' : 'Save & next →'
  $('back').disabled = index === 0
  $('next').disabled = index === items.length-1
  $('queue').value = index
  ;[...$('rail').children].forEach((el,i) => {
    el.className = (done(items[i]) ? 'rated ' : '') + (index === i ? 'here' : '')
  })
}
function answer() {
  return answers()[item().id] ??= solo ? {quality:null, action:null, note:''} : {pick:null, note:''}
}
function group(key, title, opts) {
  const heading = append($('questions'),'h3',title)
  heading.id = key + '-title'
  const box = append($('questions'),'div','','row')
  box.id = key
  box.setAttribute('role','group')
  box.setAttribute('aria-labelledby',heading.id)
  const t = answer()
  for (const [k,label] of Object.entries(opts)) {
    const choice = key === 'quality' ? Number(k) : k
    const b = append(box,'button',label)
    b.ariaPressed = String(t[key] === choice)
    b.onclick = () => {
      t[key] = choice
      for (const other of box.children) other.ariaPressed = String(other === b)
      schedule()
      progress()
    }
  }
}
function render() {
  const r = item()
  $('eyebrow').textContent = pad(index+1)+' / '+items.length+' · '+ (
    revealed() ? (solo ? 'Review individual takes' : 'Review favourites') :
    solo ? 'Pass 1 of 2 · Rate each take' : 'Pass 2 of 2 · Choose favourites')
  $('line').textContent = '“'+r.line+'”'
  $('brief').textContent = r.brief
  $('guide').textContent = solo ?
    'Listen to this take on its own. You’ll compare performances of the same line in the next pass.' :
    'Listen in any order. Choose the performance you’d use, or reject all three.'
  if (editingSolo()) $('guide').textContent = 'Review your individual ratings. Edits are saved separately from your blind answers.'
  $('shortcut').textContent = solo ? 'Press 1 to play or pause.' : 'Press 1, 2 or 3 to play or pause.'
  $('switch').hidden = !revealed()
  $('switch').textContent = solo ? 'Review favourites' : 'Review individual ratings'
  $('editHint').textContent = revealed() ? 'Blind answers saved.' : 'Editable before moving on.'
  $('phaseHint').textContent = revealed() ? 'Blind answers preserved' :
    solo ? 'Compare after rating all takes' : 'Reveal after comparing all scenes'
  $('answer').textContent = ''
  if (results && !solo) {
    const d = results.latest.details[r.id]
    $('answer').textContent = 'First take '+d.original+' · System pick '+d.system+' · Usable on first pass '+(d.usable.join(', ')||'none')
  }
  renderAudio()
  $('questions').replaceChildren()
  if (solo) {
    group('quality','How convincing is the acting?',{1:'1',2:'2',3:'3',4:'4',5:'5'})
    const anchors = append($('questions'),'div','','hint anchors')
    for (const label of ['Poor','Decent','Excellent']) append(anchors,'span',label)
    group('action','What would you do with this take?',actions)
    append($('questions'),'p','The middle option means you could use this take, but you’d still like another try.','hint')
  } else {
    group('pick','Which is your favourite?',picks)
  }
  $('note').value = answer().note
  $('note').oninput = () => {answer().note = $('note').value; schedule(220)}
  progress()
}
function setup(list, first = 0) {
  items = list
  index = first
  $('queue').replaceChildren()
  $('rail').replaceChildren()
  const name = solo ? 'Take' : 'Scene'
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
  if (!editingSolo()) {
    session.current = item().id
    schedule()
  }
  render()
  window.scrollTo(0,0)
}
function load(response) {
  session = response.session
  results = response.results
  solo = session.phase === 'solo'
  if (!solo) comparison = response.items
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
  append(section,'p',r.usable_scenes+' of '+r.scenes+' scenes had a usable take.')
  append(section,'p','Astra matched your call on '+r.recognized+' of '+r.total_takes+' takes.')
  if (r.baseline_recognition) {
    const describe = (label, counts) => append(section,'p',label+' · '+(counts.matches||0)+' matches, '+
      (counts.false_accepts||0)+' false accepts, '+(counts.false_rejects||0)+' false rejects, '+
      (counts.unsure||0)+' unsure.')
    describe('Original prompt',r.baseline_recognition)
    describe('Revised prompt',r.recognition)
  }
  append(section,'p','You preferred the system pick in '+r.favourite_matches+' of '+r.decisive+' decisive comparisons.')
  append(section,'p','Scenes with a usable alternative to a rejected system pick · '+r.alternates)
  append(section,'h4','On hearing the same take again')
  append(section,'p','Different acting score · '+r.repeat_quality_changes+' of '+r.repeats)
  append(section,'p','Different decision · '+r.repeat_action_changes+' of '+r.repeats)
  append(section,'p','Switched between keeping and trying for better at the same score · '+r.retry_at_same_quality)
  append(section,'p','Switched between usable and rejected · '+r.threshold_crossings)
}
async function overview() {
  if (moving) return
  stop()
  await flush()
  const box = $('stats')
  box.replaceChildren()
  append(box,'p',$('progress').textContent+'. Select any item to revisit it.')
  if (results) {
    report('Blind answers',results.blind)
    const metrics = value => JSON.stringify(value, (k,v) => k === 'revision' ? undefined : v)
    if (metrics(results.blind)!==metrics(results.latest)) report('After your edits',results.latest)
  }
  const tools = append(box,'div','','row actions')
  const exp = append(tools,'button','Export ratings')
  exp.id = 'summaryExport'
  exp.onclick = exportRatings
  if (!revealed()) {
    const b = append(tools,'button',solo ? 'Compare takes →' : 'Reveal results','primary')
    b.id = 'advancePhase'
    b.disabled = !finished() || failed
    b.onclick = advance
    append(box,'p',solo ?
      'Finish rating every take to compare them. Your individual ratings stay hidden until you finish the comparison.' :
      'Finish all scenes to reveal the system picks. Your blind choices are saved separately from later edits.','hint')
  }
  items.forEach((r,i) => {
    const b = append(box,'button',pad(i+1)+' · '+r.line,'jump')
    const t = answers()[r.id]
    append(b,'span',!done(r) ? 'Unrated' : solo ? t.quality+'/5 · '+actions[t.action] : picks[t.pick])
    b.onclick = () => go(i)
  })
  if (!$('summary').open) $('summary').showModal()
  $('summary').scrollTop = 0
}
$('switch').onclick = () => transition(async () => {
  if (solo) {
    solo = false
    setup(comparison,comparison.findIndex(r=>r.id===session.current))
  } else {
    const payload = await request('/solo')
    solo = true
    setup(payload.items)
  }
})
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
  if(['1','2','3'].includes(e.key)) toggle(Number(e.key)-1)
})
request('/ratings').then(load).catch(() => error('Unable to load saved ratings. Reload to try again.'))
