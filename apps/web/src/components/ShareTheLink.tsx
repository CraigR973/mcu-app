import { useMutation } from '@tanstack/react-query'
import { Link2 } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { queryErrorMessage } from '@/lib/query-state'
import type { ShareOutcome } from '@/lib/share'

/** "Share the link", and what became of it: for a movie night's sheets and a trip's page, where it
 *  is how to tell somebody the app could not (AL3, #422). */
export function ShareTheLink({ share, variant = 'outline', small = false }: {
  share: () => Promise<ShareOutcome>
  variant?: 'default' | 'outline'
  /** Beside a line about somebody, not under it (AL4). */
  small?: boolean
}) {
  const send = useMutation({ mutationFn: share })
  return (
    <>
      <Button type="button" variant={variant} size={small ? 'sm' : 'default'} className={small ? undefined : 'w-full'} onClick={() => send.mutate()} disabled={send.isPending}>
        {small ? null : <Link2 aria-hidden />} Share the link
      </Button>
      {send.data === 'copied' || send.data === 'shared' ? (
        <p role="status" className="mt-2 text-center text-sm text-muted-foreground">{send.data === 'copied' ? 'Link copied.' : 'Link shared.'}</p>
      ) : null}
      {send.isError ? <p role="alert" className="mt-2 text-sm text-destructive">{queryErrorMessage(send.error, 'The link could not be shared.')}</p> : null}
    </>
  )
}
