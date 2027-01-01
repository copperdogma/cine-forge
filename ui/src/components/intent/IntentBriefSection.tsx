import { useQuery } from '@tanstack/react-query'
import { getCreativeBriefPreview } from '@/lib/api'
import { CreativeBriefPreviewCard } from '@/components/intent/CreativeBriefPreviewCard'
import { DirectorChoices } from '@/components/intent/DirectorChoices'

export function IntentBriefSection({ projectId }: { projectId: string }) {
  const { data: creativeBrief, isLoading: creativeBriefLoading } = useQuery({
    queryKey: ['creative-brief', projectId],
    queryFn: () => getCreativeBriefPreview(projectId),
  })

  return (
    <>
      <CreativeBriefPreviewCard brief={creativeBrief} isLoading={creativeBriefLoading} />
      <DirectorChoices key={projectId} projectId={projectId} />
    </>
  )
}
