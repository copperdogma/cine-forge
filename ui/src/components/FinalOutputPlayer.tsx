import { RevisionPanel } from './revision/RevisionPanel'
import { ScreeningPanel } from './screening/ScreeningPanel'
import type { Moment } from '@/lib/directorial-intent'
import { useRef } from 'react'
import { Link } from 'react-router-dom'
import { Download, ExternalLink } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { DirectorChoices } from '@/components/intent/DirectorChoices'

type FinalOutputPlayerProps = {
  scenes: Moment[]
  projectId: string
  captureEnd: number
  cutVersion: number
  videoUrl: string
  validationDetailHref: string | null
}

export function FinalOutputPlayer({
  scenes,
  projectId,
  captureEnd,
  cutVersion,
  videoUrl,
  validationDetailHref,
}: FinalOutputPlayerProps) {
  const videoRef = useRef<HTMLVideoElement>(null)

  return (
    <>
      <video
        ref={videoRef}
        controls
        playsInline
        preload="metadata"
        className="w-full rounded-xl border border-border bg-black"
        src={videoUrl}
      />
      <ScreeningPanel scenes={scenes} captureEnd={captureEnd} projectId={projectId}
        cutVersion={cutVersion} videoRef={videoRef} />
      <RevisionPanel projectId={projectId} cutVersion={cutVersion} videoUrl={videoUrl} videoRef={videoRef} />
      <DirectorChoices captureEnd={captureEnd} projectId={projectId} cutVersion={cutVersion} videoRef={videoRef} />
      <div className="flex flex-wrap gap-2">
        <Button asChild variant="outline" size="sm">
          <a href={videoUrl} target="_blank" rel="noreferrer">
            <ExternalLink className="h-3.5 w-3.5" />
            Open Media
          </a>
        </Button>
        <Button asChild variant="outline" size="sm">
          <a href={videoUrl} download="final_output.mp4">
            <Download className="h-3.5 w-3.5" />
            Download
          </a>
        </Button>
        {validationDetailHref && (
          <Button asChild variant="outline" size="sm">
            <Link to={validationDetailHref}>
              <ExternalLink className="h-3.5 w-3.5" />
              Validation Detail
            </Link>
          </Button>
        )}
      </div>
    </>
  )
}
