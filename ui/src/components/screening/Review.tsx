import { useState } from 'react'
import { toast } from 'sonner'
import { MomentEditor } from '@/components/intent/MomentEditor'
import { Button } from '@/components/ui/button'
import {
  scope, useChoices, useSaveDirection,
  type ChoiceInput, type ChoiceView, type Moment,
} from '@/lib/directorial-intent'
import type { Note, Proposal } from '@/lib/screening'
import { NoteEditor } from './NoteEditor'

interface Props {
  projectId: string
  notes: Note[]
  proposals: Proposal[]
  captureEnd: number
  onChange: (notes: Note[], proposals: Proposal[]) => void
  onPreview: (moment: Moment, skip: boolean) => void
  onTarget: (moment: Moment) => void
}

function groupNotes(notes: Note[]) {
  const groups = new Map<string, Note[]>()
  for (const note of notes) {
    const key = note.needsTime ? 'Confirm timing' : scope(note.moment)
    const group = groups.get(key) ?? []
    group.push(note)
    groups.set(key, group)
  }
  return [...groups].sort(([, a], [, b]) =>
    Number(!!b[0].needsTime) - Number(!!a[0].needsTime) || a[0].moment.start - b[0].moment.start)
}

// Match the same suggestion after a reload or reorder, even if its accepted wording changed.
function proposalId(proposal?: Proposal) {
  if (!proposal) return 'manual'
  const value = JSON.stringify([proposal.kind, proposal.subject, proposal.intent, proposal.reason])
  let hash = 0
  for (let i = 0; i < value.length; i++) hash = Math.imul(hash, 31) + value.charCodeAt(i) | 0
  return 'idea-' + (hash >>> 0).toString(36)
}

type Draft = { note: Note, proposal?: Proposal }

function draftChoice({ note, proposal }: Draft): ChoiceInput {
  return {
    screening_note_id: note.id, screening_proposal_id: proposalId(proposal),
    source_turn: note.text, moment: note.moment, alternatives: [],
    subject: proposal?.subject ?? '', intent: proposal?.intent ?? note.text,
    reason: proposal?.reason ?? '', strength: 'preferred',
  }
}

const labels = { preserve: 'Keep', change: 'Try', question: 'Question', withdrawn: 'Withdrawn' }

type IdeaProps = Draft & {
  choices: ChoiceView[]
  captureEnd: number
  saving: boolean
  saveChoice: (choice: ChoiceInput, done: () => void) => void
  toggle: (row: ChoiceView) => void
  withdraw?: () => void
}

function Idea({ note, proposal, choices, captureEnd, saving, saveChoice, toggle, withdraw }: IdeaProps) {
  const [editing, edit] = useState(false)
  const current = choices.find(row => !row.branch_of && row.choice.screening_note_id === note.id
    && row.choice.screening_proposal_id === proposalId(proposal))
  const actionable = !note.needsTime && proposal?.kind !== 'withdrawn' && proposal?.kind !== 'question'
  return (
    <div className={proposal ? 'space-y-1 rounded-md bg-muted/50 p-2' : ''}>
      {proposal && <>
        <p className="text-xs font-medium text-primary">{labels[proposal.kind]} · {proposal.subject}</p>
        <p>{proposal.intent}</p>
        <p className="text-xs text-muted-foreground">{proposal.reason}</p>
      </>}
      {current ? (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs">{current.active ? 'Saved in notebook' : 'Choice undone'}</span>
          {current.locked
            ? <span className="text-xs">Unlock in the notebook before undoing.</span>
            : <Button type="button" variant="outline" size="sm" disabled={saving}
              onClick={() => toggle(current)}>{current.active ? 'Undo choice' : 'Restore choice'}</Button>}
        </div>
      ) : editing && actionable ? (
        <MomentEditor initial={draftChoice({ note, proposal })} captureEnd={captureEnd}
          cutVersion={note.moment.cut_version} busy={saving} cancel={() => edit(false)}
          submit={choice => saveChoice(choice, () => edit(false))} />
      ) : (
        <div className="flex flex-wrap gap-1">
          {actionable && <Button type="button" variant="outline" size="sm" disabled={saving}
            onClick={() => edit(true)}>{proposal ? 'Review choice' : 'Make a choice'}</Button>}
          {proposal && withdraw && proposal.kind !== 'withdrawn' &&
            <Button type="button" variant="ghost" size="sm" disabled={saving}
              onClick={withdraw}>{proposal.kind === 'question' ? 'Dismiss' : 'Withdraw'}</Button>}
        </div>
      )}
    </div>
  )
}

function Turn({ note, notes, proposals, captureEnd, onChange, onPreview, busy, ...actions }:
  Omit<Props, 'projectId' | 'onTarget'> & { busy: boolean } & Pick<IdeaProps, 'note' | 'choices' | 'saving' | 'saveChoice' | 'toggle'>) {
  const [editing, edit] = useState(false)
  const [removing, remove] = useState(false)
  const linked = proposals.filter(p => p.note_id === note.id)
  function revise(next?: Note) {
    // A changed comment invalidates the interpretation of that comment.
    const keepIdeas = next?.text === note.text
    onChange(next ? notes.map(n => n.id === note.id ? next : n) : notes.filter(n => n.id !== note.id),
      keepIdeas ? proposals : proposals.filter(p => p.note_id !== note.id))
    edit(false)
  }
  if (editing) {
    return <NoteEditor note={note} captureEnd={captureEnd} preview={onPreview}
      cancel={() => edit(false)} update={revise} />
  }
  return (
    <div className="space-y-2 border-t pt-2">
      <p className="text-xs text-muted-foreground">
        {note.speaker === 'assistant' ? 'Assistant director' : note.source === 'typed' ? 'You' : 'You · Mic'}
        {note.visit > 0 && ' · Visit ' + (note.visit + 1)}
      </p>
      <p className="whitespace-pre-wrap">{note.text}</p>
      {note.speaker === 'director' && <>
        <div className="flex flex-wrap gap-1">
          <Button type="button" variant={note.needsTime ? 'outline' : 'ghost'} size="sm"
            disabled={busy} onClick={() => edit(true)}>
            {note.needsTime ? 'Set timing' : 'Edit note or timing'}
          </Button>
          <Button type="button" variant="ghost" size="sm" disabled={busy} onClick={() => remove(!removing)}>{removing ? 'Cancel' : 'Remove'}</Button>
          {removing && <Button type="button" variant="destructive" size="sm"
            disabled={busy} onClick={() => revise()}>Remove from draft</Button>}
        </div>
        {linked.map((proposal, index) => (
          <Idea key={proposalId(proposal) + index} {...actions} note={note} proposal={proposal}
            captureEnd={captureEnd} withdraw={() => onChange(notes,
              proposals.map(p => p === proposal ? { ...p, kind: 'withdrawn' } : p))} />
        ))}
        <Idea {...actions} note={note} captureEnd={captureEnd} />
      </>}
    </div>
  )
}

export function Review({ projectId, ...props }: Props) {
  const { notes, onPreview, onTarget } = props
  const choices = useChoices(projectId, notes[0]?.moment.cut_version)
  const save = useSaveDirection(projectId)
  if (!notes.length) return null
  function saveChoice(choice: ChoiceInput, done: () => void) {
    save.mutate({ create: choice }, {
      onSuccess: () => {
        done()
        toast.success('Choice saved in the director’s notebook')
      },
      onError: e => toast.error(e.message),
    })
  }
  function toggle(row: ChoiceView) {
    save.mutate({ row, revision: { action: row.active ? 'deactivate' : 'activate' } }, {
      onError: e => toast.error(e.message),
    })
  }
  return (
    <div className="min-w-0 space-y-3 text-sm [overflow-wrap:anywhere]">
      <p className="text-xs text-muted-foreground">
        Preview skip omits the selected range once. Saving a choice adds it to the notebook
        without changing the film. Undo keeps its history.
      </p>
      {choices.error && <p role="alert">{choices.error.message}</p>}
      {groupNotes(notes).map(([heading, turns]) => (
        <section key={heading} className="space-y-2 rounded-lg border p-3">
          <h4 className="text-xs font-semibold text-primary">{heading}</h4>
          {!turns[0].needsTime && (
            <div className="flex flex-wrap gap-1">
              <Button type="button" variant="outline" size="sm"
                onClick={() => onPreview(turns[0].moment, false)}>Replay</Button>
              <Button type="button" variant="outline" size="sm"
                onClick={() => onPreview(turns[0].moment, true)}>Preview skip</Button>
              <Button type="button" variant="ghost" size="sm"
                onClick={() => onTarget(turns[0].moment)}>Discuss here</Button>
            </div>
          )}
          {turns.map(note => (
            <Turn key={note.id} {...props} note={note} choices={choices.data ?? []}
              busy={save.isPending} saving={save.isPending || !choices.isSuccess} saveChoice={saveChoice} toggle={toggle} />
          ))}
        </section>
      ))}
    </div>
  )
}
