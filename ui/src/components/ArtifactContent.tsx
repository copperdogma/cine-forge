import {
  ScriptViewer,
  StructuredDataViewer,
  ProfileViewer,
  SceneViewer,
  BibleViewer,
  EntityGraphViewer,
  StageReviewViewer,
  DefaultViewer,
} from '@/components/ArtifactViewers'
import { ShotPlanViewer } from '@/components/ShotPlanViewer'
import { AiPrevizViewer } from '@/components/AiPrevizViewer'
import { GeneratedVideoViewer } from '@/components/GeneratedVideoViewer'
import { KeyframeViewer } from '@/components/KeyframeViewer'
import { MediaValidationViewer } from '@/components/MediaValidationViewer'
import { RenderPromptViewer } from '@/components/RenderPromptViewer'
import { StoryboardViewer } from '@/components/StoryboardViewer'
import { FinalOutputViewer } from '@/components/FinalOutputViewer'
import type { ArtifactDetailResponse, ArtifactHealthDetails } from '@/lib/types'

type ArtifactContentProps = {
  artifact: ArtifactDetailResponse
  projectId: string
  healthDetails: ArtifactHealthDetails | null
  showRawJson: boolean
}

export function ArtifactContent({ artifact, projectId, healthDetails, showRawJson }: ArtifactContentProps) {
  const artifactType = artifact.artifact_type
  const data = artifact.payload?.data as Record<string, unknown> | undefined
  if (!data) return null

  // Show raw JSON if toggle is on
  if (showRawJson) {
    return <DefaultViewer data={data} />
  }

  // Route to appropriate viewer
  switch (artifactType) {
    case 'raw_input':
    case 'canonical_script':
      return <ScriptViewer data={data} projectId={projectId} />

    case 'project_config':
    case 'draft_project_config':
      return <StructuredDataViewer data={data} />

    case 'character_profile':
    case 'character_bible':
      return <ProfileViewer data={data} profileType="character" />

    case 'location_profile':
    case 'location_bible':
      return <ProfileViewer data={data} profileType="location" />

    case 'prop_profile':
    case 'prop_bible':
      return <ProfileViewer data={data} profileType="prop" />

    case 'scene':
      return <SceneViewer data={data} />

    case 'bible_manifest':
      return <BibleViewer data={data} bibleFiles={artifact.bible_files} />

    case 'entity_graph':
      return <EntityGraphViewer data={data} />

    case 'stage_review':
      return <StageReviewViewer data={data} projectId={projectId} />

    case 'shot_plan':
      return <ShotPlanViewer data={data} />

    case 'storyboard':
      return <StoryboardViewer data={data} projectId={projectId} />

    case 'keyframe':
      return <KeyframeViewer data={data} projectId={projectId} />

    case 'render_prompt':
    case 'ai_previz_prompt':
      return <RenderPromptViewer data={data} />

    case 'ai_previz_video':
      return (
        <AiPrevizViewer
          data={data}
          projectId={projectId}
          health={artifact.health ?? null}
          healthDetails={healthDetails}
        />
      )

    case 'generated_video':
      return <GeneratedVideoViewer data={data} projectId={projectId} />

    case 'final_output':
      return (
        <FinalOutputViewer
          cutVersion={artifact.version}
          data={data}
          projectId={projectId}
          healthDetails={healthDetails}
        />
      )

    case 'media_validation':
      return <MediaValidationViewer data={data} projectId={projectId} />

    default:
      return <DefaultViewer data={data} />
  }
}
