import { RenderInputUsageCard } from '@/components/RenderInputUsageCard'
import { formatMoney, parseRenderInputUsage } from '@/components/render-utils'
import type { Candidate, RevisionPlan } from '@/lib/render-revision'

export function RevisionReceipt({ plan, candidate }: { plan: RevisionPlan, candidate?: Candidate }) {
  const { delivery, shots, slot } = plan
  const estimate = delivery.parameters.estimated_cost_usd
  const inputs = delivery.inputs.map(parseRenderInputUsage).filter(input => input !== null)
  return (
    <div className="space-y-2 text-xs [overflow-wrap:anywhere]">
      <p>
        Clip {slot.index + 1} · {slot.scene} · {shots.length ? shots.join(', ') : 'No shot IDs'} · {delivery.renderer}
        {candidate && ' · ' + (formatMoney(candidate.cost_usd) ?? 'Cost unavailable')}
      </p>
      {!candidate && typeof estimate === 'number' && estimate > 0 && (
        <p className="font-medium">Estimated render cost · {formatMoney(estimate)} USD</p>
      )}
      {delivery.limitations.map((note, index) => (
        <p key={index} className="text-muted-foreground">{note}</p>
      ))}
      {delivery.blockers.map((issue, index) => (
        <p key={index} role="alert" className="text-destructive">{issue}</p>
      ))}
      <details>
        <summary className="cursor-pointer font-medium">
          {candidate ? 'What the renderer received' : 'Inspect planned instructions and references'}
        </summary>
        <div className="mt-2 space-y-2">
          <p className="max-h-48 overflow-auto rounded-lg bg-muted p-3 whitespace-pre-wrap">{delivery.instructions}</p>
          {Object.entries(delivery.parameters).map(([key, value]) => (
            <p key={key}><span className="font-medium">{key}</span> · {String(value)}</p>
          ))}
          {candidate?.request_id && <p>Provider request · {candidate.request_id}</p>}
          {candidate && <p>Media digest · {candidate.digest}</p>}
          {inputs.length ? <RenderInputUsageCard inputs={inputs} title="Reference use" />
            : <p>No separate reference inputs.</p>}
        </div>
      </details>
    </div>
  )
}
