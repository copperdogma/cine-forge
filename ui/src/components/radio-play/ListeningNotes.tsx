import type { AuditionReview, Verdict } from '@/lib/casting'

function Finding({ label, verdict }: { label: string, verdict: Verdict }) {
  const status = { accept: 'OK', unsure: 'Uncertain', reject: 'Concern' }
  return (
    <span className={verdict === 'accept' ? 'text-muted-foreground' : 'font-medium text-amber-800 dark:text-amber-300'}>
      {label} · {status[verdict]}
    </span>
  )
}

export function ListeningNotes({ review }: { review: AuditionReview }) {
  const concern = review.warnings.length > 0 || [review.words, review.technical, review.plausible].some(v => v !== 'accept')
  return (
    <div className="space-y-1.5 text-xs leading-relaxed">
      {review.retry_reason && (
        <p>Second attempt · {review.retry_reason}
          {review.prior_cost_usd !== null && <> · First attempt ${review.prior_cost_usd.toFixed(5)}</>}
        </p>
      )}
      <div className="flex flex-wrap gap-x-3 gap-y-1">
        <Finding label="Words" verdict={review.words} />
        <Finding label="Audio" verdict={review.technical} />
        <Finding label="Direction" verdict={review.plausible} />
      </div>
      <details open={concern} className="rounded-md bg-muted/50 px-2.5 py-1.5">
        <summary className="cursor-pointer font-medium">Listening notes · AI opinion</summary>
        <div className="mt-1.5 space-y-1.5">
          {review.warnings.map(warning => <p key={warning} className="text-amber-800 dark:text-amber-300">{warning}</p>)}
          <p>{review.evidence}</p>
          <p className="text-muted-foreground">Transcript · “{review.transcript}”</p>
          {review.reference_take_id && <p className="text-muted-foreground">Compared with take {review.reference_take_id.slice(-6)}</p>}
          {concern && <p>Listen in context and decide whether this reading works.</p>}
        </div>
      </details>
    </div>
  )
}
