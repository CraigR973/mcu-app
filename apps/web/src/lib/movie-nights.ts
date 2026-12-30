import type { QueryClient } from '@tanstack/react-query'
import type { MovieList, MovieNightSession, MovieNightSessionList } from '@mcu/shared/movie-night'

import type { ListOn } from './movie-night-api'
import { shareLink } from './share'

/** What a list's reads are kept under. */
export function listKey(list: ListOn): [string, string] {
  return ['movie-list', 'nightId' in list ? `night:${list.nightId}` : `watchlist:${list.watchlistId}`]
}

/** A list as a write left it. Its ideas are read again, as they leave out what is on it, and so
 *  are the watchlists, which count their films. */
export function putList(queryClient: QueryClient, on: ListOn, list: MovieList): void {
  queryClient.setQueryData(listKey(on), list)
  void queryClient.invalidateQueries({ queryKey: ['movie-list-ideas'] })
  void queryClient.invalidateQueries({ queryKey: ['watchlists'] })
  void queryClient.invalidateQueries({ queryKey: ['watchlist'] })
}

/** The whole night as a change left it, in place of the one on the phone. A read already on its way
 *  may be from before the change, so what it says is not used, and the night is asked for again. */
export async function putNight(queryClient: QueryClient, night: MovieNightSession): Promise<void> {
  const only = { queryKey: ['movie-night', night.id], exact: true }
  const onItsWay = queryClient.isFetching(only) > 0
  await queryClient.cancelQueries(only)
  queryClient.setQueryData(only.queryKey, night)
  if (onItsWay) void queryClient.invalidateQueries(only)
}

/** A night just started goes at the top of the list on the phone at once, as the API orders
 *  it (newest first), so nothing reads the list without it while it is read again. */
export function withNewNight(list: MovieNightSessionList | undefined, night: MovieNightSession): MovieNightSessionList | undefined {
  return list ? { ...list, items: [night, ...list.items.filter((item) => item.id !== night.id)] } : list
}

/** A night's own link, through the phone's share sheet, or copied where there is none (Batch T4).
 *  It does not say "tonight": the night may be planned for next week. */
export function shareNight(night: Pick<MovieNightSession, 'invitePath'>) {
  return shareLink({ title: 'Movie night', text: 'Help pick the film.', url: `${window.location.origin}${night.invitePath}` })
}
