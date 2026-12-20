import type { ReactNode } from 'react'
import { X } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Dialog } from '@/components/ui/dialog'

/** A sheet over a movie night: its heading and Close stay put, the rest scrolls — AL2 (#422).
 *  `tall` is for one with a search in it, whose results need the room. */
export function NightSheet({ title, detail, tall = false, onClose, children }: {
  title: string
  detail: string
  tall?: boolean
  onClose: () => void
  children: ReactNode
}) {
  return (
    <Dialog open onClose={onClose} label={title} className={`flex flex-col overflow-hidden ${tall ? 'h-[92dvh] sm:h-[80dvh]' : ''}`}>
      <div className="flex shrink-0 items-start justify-between gap-3 px-4 pb-3 pt-4 sm:px-6">
        <div className="min-w-0">
          <h2 className="section-heading">{title}</h2>
          <p className="mt-1 text-sm text-muted-foreground">{detail}</p>
        </div>
        <Button type="button" variant="ghost" size="icon" className="-mr-2 -mt-1" onClick={onClose} aria-label="Close">
          <X aria-hidden />
        </Button>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 pb-4 sm:px-6">{children}</div>
    </Dialog>
  )
}
