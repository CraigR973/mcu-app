import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import type { NightInvite } from '@mcu/shared'

export type ShownInvite = NightInvite & { turnedDown?: boolean }

/** As the API orders them: those for today first, the newest at the top, then the planned ones. */
function place(invite: NightInvite): number {
  return invite.plannedStart ? Date.parse(invite.plannedStart) : -Date.parse(invite.createdAt)
}

/**
 * The movie nights somebody was asked to, with any they have just said they can't make — AL4
 * (#422). An answered invitation leaves Needs you at once, so each is kept here, in its place and
 * with the way to take it back, until they leave the page.
 */
export function useNightInvites(asked: NightInvite[] | undefined) {
  const queryClient = useQueryClient()
  const [turnedDown, setTurnedDown] = useState<NightInvite[]>([])
  const kept = new Set(turnedDown.map((invite) => invite.sessionId))
  const invites: ShownInvite[] = [
    ...turnedDown.map((invite) => ({ ...invite, turnedDown: true })),
    ...(asked ?? []).filter((invite) => !kept.has(invite.sessionId)),
  ].sort((a, b) => place(a) - place(b))

  async function answered(sessionId: string, cantMakeIt: boolean) {
    if (cantMakeIt) {
      const invite = asked?.find((one) => one.sessionId === sessionId)
      if (invite) setTurnedDown((now) => [...now.filter((one) => one.sessionId !== sessionId), invite])
      return
    }
    // Back among the invitations before it is let go of here, so the row never blinks out.
    await queryClient.invalidateQueries({ queryKey: ['needs-you'] })
    setTurnedDown((now) => now.filter((one) => one.sessionId !== sessionId))
  }
  return { invites, answered }
}
