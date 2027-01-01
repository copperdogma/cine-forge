import { Clock, Package } from 'lucide-react'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import { ProvenanceBadge } from '@/components/ProvenanceBadge'
import type { ArtifactVersionSummary } from '@/lib/types'

type ArtifactMetadataCardProps = {
  currentVersion?: ArtifactVersionSummary
  meta?: Record<string, unknown>
}

export function ArtifactMetadataCard({ currentVersion, meta }: ArtifactMetadataCardProps) {
  return (
    <Card>
      <CardHeader className="pb-3">
        <h2 className="text-sm font-semibold">Metadata</h2>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
          {currentVersion?.producing_module && (
            <div className="flex items-start gap-2">
              <Package className="h-4 w-4 text-muted-foreground flex-shrink-0 mt-0.5" />
              <div className="min-w-0 flex-1">
                <p className="text-xs text-muted-foreground mb-0.5">Producing Module</p>
                <p className="font-mono text-xs truncate">{currentVersion.producing_module}</p>
              </div>
            </div>
          )}
          {currentVersion?.created_at && (
            <div className="flex items-start gap-2">
              <Clock className="h-4 w-4 text-muted-foreground flex-shrink-0 mt-0.5" />
              <div className="min-w-0 flex-1">
                <p className="text-xs text-muted-foreground mb-0.5">Created At</p>
                <p className="text-xs">{new Date(currentVersion.created_at).toLocaleString()}</p>
              </div>
            </div>
          )}
        </div>

        {currentVersion?.intent && (
          <>
            <Separator />
            <div>
              <p className="text-xs text-muted-foreground mb-1">Intent</p>
              <p className="text-xs leading-relaxed">{currentVersion.intent}</p>
            </div>
          </>
        )}

        <Separator />

        {/* Provenance */}
        <div>
          <p className="text-xs text-muted-foreground mb-2">Provenance</p>
          <ProvenanceBadge
            model={
              (meta?.producing_role as string) ||
              (meta?.producing_module as string) ||
              'unknown'
            }
            confidence={
              typeof meta?.confidence === 'number'
                ? Math.round(meta.confidence * 100)
                : 0
            }
            rationale={
              (meta?.rationale as string) ||
              (meta?.intent as string) ||
              undefined
            }
          />
        </div>
      </CardContent>
    </Card>
  )
}
