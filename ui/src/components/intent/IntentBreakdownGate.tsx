import { BookOpen, Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardTitle } from '@/components/ui/card'
import type { ScriptContextResponse } from '@/lib/api'
import { getRunningRunLabel, getUserFacingRecipeName } from '@/lib/constants'
import { useActiveProjectRun, useProjectInputs, useStartRun } from '@/lib/hooks'
import { startTrackedRun } from '@/lib/run-actions'

type IntentBreakdownGateProps = {
  projectId: string
  hasScriptBreakdown: boolean
  scriptContext?: ScriptContextResponse | null
}

export function IntentBreakdownGate({ projectId, hasScriptBreakdown, scriptContext }: IntentBreakdownGateProps) {
  const { isRunning: hasActiveRun, recipeId: activeRecipeId } = useActiveProjectRun(projectId)

  const requiredRecipeId = hasScriptBreakdown ? 'world_building' : 'mvp_ingest'
  const requiredRunLabel = hasScriptBreakdown ? 'Deep Breakdown' : 'Script Breakdown'
  const { startBreakdown, pending, latestInputPath } = useBreakdownAction(projectId, requiredRecipeId, requiredRunLabel)
  const deepBreakdownBlocked = pending || hasActiveRun
  const deepBreakdownLabel = pending
    ? `Starting ${requiredRunLabel}...`
    : hasActiveRun
      ? getRunningRunLabel(activeRecipeId)
      : `Run ${requiredRunLabel}`
  const activeRunLabel = getUserFacingRecipeName(activeRecipeId)
  const gateTitle = hasActiveRun
    ? `${activeRunLabel} in progress`
    : hasScriptBreakdown
      ? 'Deep Breakdown needed first'
      : 'Script Breakdown needed first'
  const gateDescription = hasActiveRun
    ? activeRecipeId === 'mvp_ingest'
      ? 'We are standardizing your screenplay and extracting the script foundation now. When this finishes, the next step becomes Deep Breakdown.'
      : activeRecipeId === 'world_building'
        ? 'We are building character, location, and world artifacts now. This page unlocks fully as soon as the run finishes.'
        : `We are currently running ${activeRunLabel}. Additional creative controls will unlock when that run completes.`
    : hasScriptBreakdown
      ? 'To do that meaningfully, the system still needs your characters, locations, and story world. Run a Deep Breakdown next — it builds character bibles, location bibles, and an entity relationship graph that the creative direction can reference.'
      : 'To do that meaningfully, the system first needs a clean script foundation. Run a Script Breakdown first — it standardizes your screenplay, extracts scenes, and builds the script context that Deep Breakdown depends on.'
  const gateFootnote = hasActiveRun
    ? activeRecipeId === 'world_building'
      ? 'Building character, location, and world bibles from your screenplay'
      : 'Standardizing your screenplay and extracting the script foundation Deep Breakdown needs'
    : hasScriptBreakdown
      ? 'Builds character, location, and world bibles from your screenplay'
      : 'Standardizes your screenplay and extracts the script foundation Deep Breakdown needs'

  return (
    <Card className="border-dashed border-amber-500/30 bg-amber-500/5">
      <CardContent className="py-8 space-y-5">
        <div className="flex items-start gap-4">
          <BookOpen className="h-10 w-10 text-amber-400 mt-0.5 shrink-0" />
          <div className="space-y-3">
            <CardTitle className="text-lg">{gateTitle}</CardTitle>
            <CardDescription className="text-sm leading-relaxed max-w-2xl">
              Intent & Mood is the bridge between your <span className="text-foreground font-medium">story</span> and
              the <span className="text-foreground font-medium">visual film</span>. It translates your creative
              vision into direction for cinematography, sound, pacing, performance, and world-building.
            </CardDescription>
            <CardDescription className="text-sm leading-relaxed max-w-2xl">
              {gateDescription}
            </CardDescription>
            {scriptContext && (
              <p className="text-xs text-muted-foreground italic">
                Your script: &ldquo;{scriptContext.title}&rdquo; — {scriptContext.genre.toLowerCase()}, {scriptContext.tone.toLowerCase()}
              </p>
            )}
          </div>
        </div>
        <div className="flex flex-col items-start gap-3 pl-0 sm:flex-row sm:items-center sm:pl-14">
          <Button
            onClick={startBreakdown}
            disabled={deepBreakdownBlocked || !latestInputPath}
          >
            {deepBreakdownBlocked ? (
              <Loader2 className="h-4 w-4 animate-spin mr-2" />
            ) : (
              <BookOpen className="h-4 w-4 mr-2" />
            )}
            {deepBreakdownLabel}
          </Button>
          <span className="text-xs text-muted-foreground">
            {gateFootnote}
          </span>
        </div>
      </CardContent>
    </Card>
  )
}

function useBreakdownAction(projectId: string, requiredRecipeId: string, requiredRunLabel: string) {
  const { data: inputs } = useProjectInputs(projectId)
  const latestInputPath = inputs?.[inputs.length - 1]?.stored_path
  const startRun = useStartRun()

  async function startBreakdown() {
    if (!latestInputPath) {
      toast.error('No script uploaded yet. Upload a screenplay first.')
      return
    }
    try {
      await startTrackedRun({
        projectId,
        actionLabel: `Run ${requiredRunLabel}`,
        startRun: startRun.mutateAsync,
        payload: {
          project_id: projectId,
          input_file: latestInputPath,
          default_model: 'claude-sonnet-4-6',
          recipe_id: requiredRecipeId,
          accept_config: true,
        },
      })
      toast.success(`${requiredRunLabel} started — this may take a few minutes`)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to start run')
    }
  }

  return { startBreakdown, pending: startRun.isPending, latestInputPath }
}
