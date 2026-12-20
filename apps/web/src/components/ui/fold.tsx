import type { ReactNode } from 'react'
import { ChevronDown } from 'lucide-react'

/** A list folded away under its name and count, closed to begin with. */
export function Fold({ title, label, children }: { title: string; label: string; children: ReactNode }) {
  return (
    <details className="archive-panel group px-4">
      <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between text-sm font-semibold [&::-webkit-details-marker]:hidden">
        {title}
        <ChevronDown className="h-4 w-4 text-muted-foreground transition-transform group-open:rotate-180" aria-hidden />
      </summary>
      <ul aria-label={label} className="divide-y divide-border border-t border-border">{children}</ul>
    </details>
  )
}
