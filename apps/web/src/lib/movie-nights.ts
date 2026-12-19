import type { QueryClient } from '@tanstack/react-query'
import type { MovieNightCandidateList, MovieNightSession, MovieNightSessionList } from '@mcu/shared/movie-night'

import { fetchMovieNights, suggestMovieNightFilm } from './movie-night-api'
import { shareLink } from './share'

/** A film as a night takes it: by its page here, or by its TMDB id with what to show for it. */
export type FilmForNight = Parameters<typeof suggestMovieNightFilm>[1]

/**
 * Add a film to a night, from the night or from the film's own page. It is your pick too (AL2,
 * #422), so it can have made a match: the night is read again, not only its list.
 */
export async function addFilmToNight(queryClient: QueryClient, night: string, film: FilmForNight): Promise<MovieNightCandidateList> {
  const list = await suggestMovieNightFilm(night, film)
  queryClient.setQueryData(['movie-night-candidates', night], list)
  void queryClient.invalidateQueries({ queryKey: ['movie-night', night] })
  return list
}

/**
 * The night a film page adds a film to: the one the person picked, or else the newest open
 * night, read from the API as they tap rather than from the list already on the phone.
 *
 * That list can predate the newest night. On 13 Nov a film page opened seconds after "Start
 * movie night" still held the list read before the night existed, so "Add to movie night" put
 * the film on an older open night and opened that night instead (the end-to-end case that
 * failed twice on `main`). Reading the list again costs one small request on a tap.
 */
export async function nightForFilm(queryClient: QueryClient, picked: string): Promise<string> {
  if (picked) return picked
  const list = await queryClient.fetchQuery({ queryKey: ['movie-nights'], queryFn: fetchMovieNights, staleTime: 0 })
  const newest = list.items.find((night) => night.status === 'open')
  if (!newest) throw new Error('There is no open movie night to add it to.')
  return newest.id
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
