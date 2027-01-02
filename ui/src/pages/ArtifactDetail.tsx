import { useParams, useNavigate } from 'react-router-dom'
import { useHistoryBack } from '@/lib/use-history-back'
import { useState } from 'react'
import {
  ArrowLeft,
  Clock,
  GitBranch,
  Code,
  Edit,
  Save,
  X,
} from 'lucide-react'
import { toast } from 'sonner'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import { Skeleton } from '@/components/ui/skeleton'
import { Textarea } from '@/components/ui/textarea'
import { cn } from '@/lib/utils'
import { ArtifactContent } from '@/components/ArtifactContent'
import { ArtifactMetadataCard } from '@/components/ArtifactMetadataCard'
import { HealthBadge } from '@/components/HealthBadge'
import { ImpactAssessmentCard } from '@/components/ImpactAssessmentCard'
import { getArtifactMeta } from '@/lib/artifact-meta'
import { useArtifact, useArtifactVersions, useEditArtifact } from '@/lib/hooks'
import { ErrorState } from '@/components/StateViews'

function formatTimestamp(timestamp?: string | number) {
  if (!timestamp) return 'Unknown'
  const date = typeof timestamp === 'number' ? new Date(timestamp * 1000) : new Date(timestamp)
  return date.toLocaleString()
}

function VersionHistorySkeleton() {
  return (
    <div className="space-y-2">
      <Skeleton className="h-4 w-32 mb-3" />
      {Array.from({ length: 3 }).map((_, i) => (
        <Skeleton key={i} className="h-12 w-full" />
      ))}
    </div>
  )
}

function ContentSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-64" />
      <Skeleton className="h-4 w-full" />
      <Skeleton className="h-4 w-5/6" />
      <Skeleton className="h-4 w-4/6" />
      <Separator />
      <Skeleton className="h-32 w-full" />
      <Skeleton className="h-32 w-full" />
    </div>
  )
}

function allowsRawEditing(type?: string, entity?: string) {
  if (type === 'decision' && entity?.startsWith('direction-')) return false
  return ![
    'voice_cast', 'voice_take', 'radio_mix', 'radio_plan',
    'render_prompt', 'ai_previz_prompt', 'media_validation', 'generated_video',
    'final_output', 'trial_plan', 'trial_video', 'render_trial', 'trial_review', 'trial_cost_receipt',
  ].includes(type ?? '')
}

export default function ArtifactDetail() {
  const { projectId, artifactType, entityId, version } = useParams()
  const navigate = useNavigate()
  const goBack = useHistoryBack(`/${projectId}/artifacts`)
  const [showRawJson, setShowRawJson] = useState(false)
  const [editing, setIsEditMode] = useState(false)
  const [editedJson, setEditedJson] = useState('')
  const [editRationale, setEditRationale] = useState('')

  const versionNum = version ? parseInt(version, 10) : undefined

  // Fetch artifact detail
  const {
    data: artifact,
    isLoading: artifactLoading,
    error: artifactError,
    refetch: refetchArtifact,
  } = useArtifact(projectId, artifactType, entityId, versionNum)

  // Fetch version history
  const {
    data: versions,
    isLoading: versionsLoading,
    error: versionsError,
  } = useArtifactVersions(projectId, artifactType, entityId)

  // Edit artifact mutation
  const editMutation = useEditArtifact()

  const meta = getArtifactMeta(artifactType ?? '')
  const Icon = meta.icon
  const canEditArtifact = allowsRawEditing(artifactType, entityId)

  const isEditMode = canEditArtifact && editing

  // Loading state
  if (artifactLoading || versionsLoading) {
    return (
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header skeleton */}
        <div className="flex items-center gap-3">
          <Skeleton className="h-9 w-9" />
          <div className="space-y-2 flex-1">
            <Skeleton className="h-7 w-64" />
            <Skeleton className="h-4 w-48" />
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Version history sidebar skeleton */}
          <aside className="lg:col-span-1">
            <VersionHistorySkeleton />
          </aside>

          {/* Content skeleton */}
          <main className="lg:col-span-3">
            <Card>
              <CardContent className="p-6">
                <ContentSkeleton />
              </CardContent>
            </Card>
          </main>
        </div>
      </div>
    )
  }

  // Error state
  if (artifactError || versionsError) {
    const error = artifactError || versionsError
    return (
      <div>
        <div className="mb-6">
          <Button
            variant="ghost"
            size="sm"
            className="gap-1.5"
            onClick={goBack}
          >
            <ArrowLeft className="h-4 w-4" />
            Back
          </Button>
        </div>
        <ErrorState
          message={error instanceof Error ? error.message : 'Failed to load artifact'}
          onRetry={refetchArtifact}
        />
      </div>
    )
  }

  // No data
  if (!artifact) {
    return (
      <div>
        <div className="mb-6">
          <Button
            variant="ghost"
            size="sm"
            className="gap-1.5"
            onClick={goBack}
          >
            <ArrowLeft className="h-4 w-4" />
            Back
          </Button>
        </div>
        <ErrorState message="Artifact not found" />
      </div>
    )
  }

  const currentVersion = versions?.find(v => v.version === versionNum)
  const latestVersion = versions?.reduce((max, item) => Math.max(max, item.version), 0) ?? 0
  const isLatestVersion = versionNum === latestVersion
  const health = artifact.health ?? currentVersion?.health ?? null
  const healthDetails = artifact.health_details ?? currentVersion?.health_details ?? null
  const payloadMetadata = artifact.payload?.metadata as Record<string, unknown> | undefined
  const payloadRef = payloadMetadata?.ref as Record<string, unknown> | undefined

  const artifactRef = projectId && artifactType && entityId && versionNum !== undefined
    ? {
        artifact_type: artifactType,
        entity_id: entityId === 'project' || entityId === '__project__' ? null : entityId,
        version: versionNum,
        path: typeof payloadRef?.path === 'string' ? payloadRef.path : (currentVersion?.path ?? ''),
      }
    : null

  // Extract a human-friendly display name from the artifact data
  const data = artifact?.payload?.data as Record<string, unknown> | undefined
  const displayName = (
    data?.display_name ??
    data?.name ??
    data?.heading ??
    data?.scene_heading ??
    data?.title
  ) as string | undefined

  function switchVersion(newVersion: number) {
    navigate(`/${projectId}/artifacts/${artifactType}/${entityId}/${newVersion}`)
  }

  function enterEditMode() {
    if (!canEditArtifact) {
      toast.error('This artifact is review-only. Update upstream artifacts instead.')
      return
    }
    if (!artifact?.payload?.data) {
      toast.error('No artifact data to edit')
      return
    }
    setEditedJson(JSON.stringify(artifact.payload.data, null, 2))
    setEditRationale('')
    setIsEditMode(true)
  }

  function cancelEdit() {
    setIsEditMode(false)
    setEditedJson('')
    setEditRationale('')
  }

  async function saveEdit() {
    if (!projectId || !artifactType || !entityId) {
      toast.error('Missing required parameters')
      return
    }

    if (!editRationale.trim()) {
      toast.error('Please provide a rationale for this edit')
      return
    }

    let parsedData: Record<string, unknown>
    try {
      parsedData = JSON.parse(editedJson)
    } catch (err) {
      toast.error('Invalid JSON: ' + (err instanceof Error ? err.message : 'Parse error'))
      return
    }

    try {
      const result = await editMutation.mutateAsync({
        projectId,
        artifactType,
        entityId,
        payload: {
          data: parsedData,
          rationale: editRationale,
        },
      })

      toast.success(`Created version ${result.version}`)
      setIsEditMode(false)
      setEditedJson('')
      setEditRationale('')

      // Navigate to the new version
      navigate(`/${projectId}/artifacts/${artifactType}/${entityId}/${result.version}`)
    } catch (err) {
      toast.error('Failed to save edit: ' + (err instanceof Error ? err.message : 'Unknown error'))
    }
  }

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <div className="mb-3">
          <Button
            variant="ghost"
            size="sm"
            className="gap-1.5 text-muted-foreground hover:text-foreground"
            onClick={goBack}
          >
            <ArrowLeft className="h-4 w-4" />
            Back
          </Button>
        </div>

        <div className="flex flex-col items-start gap-4 sm:flex-row sm:items-start">
          <div className={cn('rounded-lg bg-card border border-border p-2.5')}>
            <Icon className={cn('h-6 w-6', meta.color)} />
          </div>
          <div className="flex-1 min-w-0">
            <div className="mb-1 flex flex-wrap items-center gap-2">
              <h1 className="text-2xl font-bold tracking-tight truncate">
                {displayName ?? entityId ?? meta.label}
              </h1>
              <HealthBadge health={health} details={healthDetails} />
            </div>
            <div className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
              <span>{meta.label}</span>
              {entityId && displayName && (
                <>
                  <span className="text-muted-foreground/50">&middot;</span>
                  <span className="truncate font-mono text-xs">{entityId}</span>
                </>
              )}
              <span className="text-muted-foreground/50">&middot;</span>
              <span className="flex items-center gap-1.5">
                <GitBranch className="h-3.5 w-3.5" />
                v{versionNum}
              </span>
            </div>
          </div>
          {!isEditMode && canEditArtifact && (
            <Button
              variant="outline"
              size="sm"
              onClick={enterEditMode}
              className="self-start gap-1.5"
            >
              <Edit className="h-3.5 w-3.5" />
              Edit
            </Button>
          )}
        </div>
      </div>

      <div className="grid min-w-0 grid-cols-1 gap-6 lg:grid-cols-4">
        {/* Version History Sidebar */}
        <aside className="min-w-0 space-y-4 lg:col-span-1">
          <div>
            <h2 className="text-sm font-semibold mb-3 flex items-center gap-1.5">
              <GitBranch className="h-4 w-4" />
              Version History
            </h2>
            {versions && versions.length > 0 ? (
              <div className="space-y-1.5">
                {versions
                  .slice()
                  .sort((a, b) => b.version - a.version)
                  .map(v => (
                    <button
                      key={v.version}
                      aria-label={`Switch to version ${v.version}, health: ${v.health ?? 'unknown'}${v.version === versionNum ? ', currently selected' : ''}`}
                      onClick={() => switchVersion(v.version)}
                      className={cn(
                        'w-full min-w-0 rounded-md border p-2.5 text-left transition-colors',
                        v.version === versionNum
                          ? 'border-primary bg-primary/5'
                          : 'border-border hover:bg-accent/50',
                      )}
                    >
                      <div className="mb-1 flex min-w-0 flex-col items-start gap-2 sm:flex-row sm:flex-wrap sm:items-center">
                        <span className="text-sm font-medium">v{v.version}</span>
                        <HealthBadge
                          health={v.health}
                          details={v.health_details}
                          className="h-auto max-w-full justify-start whitespace-normal break-words text-left leading-tight"
                        />
                      </div>
                      {v.created_at && (
                        <div className="flex items-center gap-1 text-xs text-muted-foreground">
                          <Clock className="h-3 w-3" />
                          {formatTimestamp(v.created_at)}
                        </div>
                      )}
                    </button>
                  ))}
              </div>
            ) : (
              <p className="text-xs text-muted-foreground">No version history available</p>
            )}
          </div>
        </aside>

        {/* Main Content */}
        <main className="min-w-0 space-y-4 lg:col-span-3">
          {artifactRef && (
            <ImpactAssessmentCard
              projectId={projectId ?? ''}
              artifactRef={artifactRef}
              health={health}
              details={healthDetails}
              isLatestVersion={isLatestVersion}
            />
          )}

          <ArtifactMetadataCard currentVersion={currentVersion} meta={payloadMetadata} />

          {/* Content Card */}
          <Card>
            <CardHeader className="flex flex-col gap-3 pb-3 sm:flex-row sm:items-center sm:justify-between">
              <h2 className="text-sm font-semibold">
                {isEditMode ? 'Edit Artifact Data' : 'Content'}
              </h2>
              {!isEditMode && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setShowRawJson(!showRawJson)}
                  className="w-full justify-center gap-1.5 sm:w-auto"
                >
                  <Code className="h-3.5 w-3.5" />
                  {showRawJson ? 'View Formatted' : 'View Raw JSON'}
                </Button>
              )}
            </CardHeader>
            <CardContent>
              {isEditMode ? (
                <div className="space-y-4">
                  <div>
                    <label className="text-sm font-medium mb-2 block">
                      Artifact Data (JSON)
                    </label>
                    <Textarea
                      value={editedJson}
                      onChange={(e) => setEditedJson(e.target.value)}
                      className="font-mono text-xs min-h-[400px]"
                      placeholder="Edit the JSON data..."
                    />
                  </div>
                  <div>
                    <label className="text-sm font-medium mb-2 block">
                      Rationale <span className="text-destructive">*</span>
                    </label>
                    <Textarea
                      value={editRationale}
                      onChange={(e) => setEditRationale(e.target.value)}
                      className="text-sm min-h-[80px]"
                      placeholder="Explain why you are making this edit..."
                    />
                  </div>
                  <div className="flex flex-col gap-2 sm:flex-row">
                    <Button
                      onClick={saveEdit}
                      disabled={editMutation.isPending}
                      className="gap-1.5"
                    >
                      <Save className="h-3.5 w-3.5" />
                      {editMutation.isPending ? 'Saving...' : 'Save Changes'}
                    </Button>
                    <Button
                      variant="outline"
                      onClick={cancelEdit}
                      disabled={editMutation.isPending}
                      className="gap-1.5"
                    >
                      <X className="h-3.5 w-3.5" />
                      Cancel
                    </Button>
                  </div>
                </div>
              ) : (
                <ArtifactContent
                  artifact={artifact}
                  projectId={projectId ?? ''}
                  healthDetails={healthDetails}
                  showRawJson={showRawJson}
                />
              )}
            </CardContent>
          </Card>

          {/* Bible Files (if present) */}
          {artifact.bible_files && Object.keys(artifact.bible_files).length > 0 && (
            <Card>
              <CardHeader className="pb-3">
                <h2 className="text-sm font-semibold">Bible Files</h2>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {Object.entries(artifact.bible_files).map(([filename, content]) => (
                    <details key={filename} className="group">
                      <summary className="cursor-pointer rounded-md border border-border bg-muted/30 p-2 text-sm font-medium hover:bg-muted/50 transition-colors">
                        <span className="font-mono text-xs">{filename}</span>
                      </summary>
                      <div className="mt-2 rounded-md bg-muted p-3">
                        <pre className="font-mono text-xs text-foreground whitespace-pre-wrap overflow-x-auto">
                          {typeof content === 'string' ? content : JSON.stringify(content, null, 2)}
                        </pre>
                      </div>
                    </details>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </main>
      </div>
    </div>
  )
}
