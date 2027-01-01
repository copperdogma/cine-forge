import { useState } from 'react'
import { Check, ChevronDown, ChevronRight } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible'
import type { PropagatedGroupResponse } from '@/lib/api'
import { cn } from '@/lib/utils'

/** Expandable card showing propagated concern group suggestions. */
export function PropagatedGroupCard({
  label,
  color,
  group,
  created,
}: {
  label: string
  color: string
  group: PropagatedGroupResponse
  created: boolean
}) {
  const [open, setOpen] = useState(true)

  return (
    <Collapsible open={open} onOpenChange={setOpen}>
      <Card>
        <CollapsibleTrigger className="w-full cursor-pointer">
          <CardHeader className="py-3 px-4">
            <div className="flex items-center gap-2">
              {open ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
              <span className={cn('text-sm font-medium', color)}>{label}</span>
              <div className="flex-1" />
              {created && (
                <Badge variant="secondary" className="text-xs gap-1">
                  <Check className="h-3 w-3" />
                  Draft created
                </Badge>
              )}
            </div>
          </CardHeader>
        </CollapsibleTrigger>
        <CollapsibleContent>
          <CardContent className="pt-0 px-4 pb-4">
            <p className="text-xs text-muted-foreground mb-3 italic">{group.rationale}</p>
            <div className="space-y-2">
              {Object.entries(group.fields).map(([field, value]) => {
                if (field === 'user_approved' || field === 'scope' || field === 'scene_id') return null
                return (
                  <div key={field} className="text-sm">
                    <span className="text-muted-foreground font-mono text-xs">
                      {field.replace(/_/g, ' ')}:
                    </span>
                    <span className="ml-2 text-foreground">
                      {typeof value === 'string' ? value : JSON.stringify(value)}
                    </span>
                  </div>
                )
              })}
            </div>
          </CardContent>
        </CollapsibleContent>
      </Card>
    </Collapsible>
  )
}
