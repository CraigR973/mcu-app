import type { LucideIcon } from 'lucide-react'
import { BellRing, Bot, Boxes, Clapperboard, Disc3, FileQuestion, Download, Popcorn, CalendarDays, Film, Bookmark, Home, Store, LayoutDashboard, MoveRight, Plus, PoundSterling, Settings2, ShieldCheck, HandHeart, ScrollText, Sparkles, Tag, Trash2, UserRound } from 'lucide-react'

import type { NavSections } from '@mcu/shared'

export interface NavItem {
  label: string
  path: string
  icon: LucideIcon
  /**
   * Which `nav/sections` count decides whether this item is shown.
   *
   * Absent means "always shown". Present means **hidden while that count is 0** and
   * visible the moment it is not — `DECISIONS.md` #154. Measured on 2026-09-14, all four
   * of these tables held zero rows, so five of fourteen destinations led to a page with
   * nothing on it. Since Batch V1 Loans is always shown (#228), so three items carry it.
   */
  showWhen?: keyof NavSections
  /** Other names the command palette finds it by: a page's old name, once it moves (AC4). */
  aliases?: string[]
  /** A page only someone with full access can use: hidden from a member (AJ1, #411). */
  fullAccess?: true
}

export interface NavGroup {
  label: string
  items: NavItem[]
}

/** Not in the sidebar — it has no link there — but it is a real route, so the
 *  command palette's page index needs it named separately from `navItems`. */
export const HOME_ITEM: NavItem = { label: 'Archive shortcut', path: '/', icon: Home }

/**
 * Every non-admin destination, flat, because the command palette searches destinations
 * while the shell groups them by the job somebody is doing.
 *
 * **Batch S3 took this from fifteen defined entries to nine, by two different means**,
 * because the menu had two different problems (`DECISIONS.md` #154):
 *
 * - **Merged what was thin but real.** Home, Stats and Insights are one reading page at
 *   `/dashboard`; Notifications and AI settings are one `/settings` page. Four items
 *   become two, and `/settings/ai` stops being a destination reachable only from the
 *   header — it was defined here but placed in no group at all.
 * - **Hid what is empty.** Box sets and Collections carry `showWhen` and stay out of the
 *   menu until their table has a row. Loans did too until Batch V1: Craig asked for it
 *   always, for Mark and for him (#228), so where a disc went can be looked up before the
 *   first loan as well as after. Deals did until Batch X2, whose empty page now says when
 *   each source last answered.
 *
 * With those two empty **a signed-in non-admin sees ten destinations**, down from
 * fourteen.
 */
export const navItems: NavItem[] = [
  { label: 'Movies', path: '/movies', icon: Film },
  // Batch Y2 (#265). Both people: moving a disc is editing it (#264).
  { label: 'Move discs', path: '/collection/move', icon: MoveRight, fullAccess: true },
  { label: 'Box sets', path: '/box-sets', icon: Boxes, showWhen: 'boxSets' },
  { label: 'Collections', path: '/collections', icon: Sparkles, showWhen: 'collections' },
  // AC4: the Cinemas page (AB7) is Movie night's At the cinema view; `/cinemas` redirects there,
  // and the palette still finds it as Cinemas.
  { label: 'At the cinema', path: '/movie-night/cinema', icon: Clapperboard, aliases: ['Cinemas'] },
  { label: 'Releases', path: '/calendar', icon: CalendarDays },
  { label: 'Wanted', path: '/wanted', icon: Bookmark },
  // Batch X2 (#154, #165 amended for Deals alone): always shown. When it hid on empty, a
  // blind eBay scan looked the same as a quiet day; the page now says when each source last
  // answered.
  // AJ2 (#411): deals are money, which a member never sees.
  { label: 'Deals', path: '/deals', icon: Tag, fullAccess: true },
  // Batch T8a. Each person's eBay price alerts; nothing to hide when empty, since the
  // page is where the first one is set.
  // AJ1 (#411): eBay alerts are full access, so a member is not shown the page.
  { label: 'Price alerts', path: '/price-alerts', icon: BellRing, fullAccess: true },
  // Batch S3: Home now *is* Stats and Insights. `/stats` redirects here rather than 404,
  // because it is in people's history and in the command palette. `/insights` is the
  // full Completion view again since W2, behind Home's row of sets.
  { label: 'Home', path: '/dashboard', icon: LayoutDashboard },
  // Batch V1: always shown, for both (#228). Lending and "Mark returned" stay admin-only,
  // on the film page and on Loans itself. The API still counts loans in `nav/sections`;
  // nothing reads that count now, and leaving the response alone keeps an older web build
  // parsing it while Vercel and Railway deploy at different moments.
  { label: 'Loans', path: '/loans', icon: HandHeart },
  // Batch 35. Both people vote, so it is an ordinary sidebar item.
  { label: 'Movie night', path: '/movie-night', icon: Popcorn },
  // Batch 31. The chat itself.
  { label: 'Assistant', path: '/assistant', icon: Bot },
  // Batch S3. Notifications + AI settings, one page. AI settings was defined as a
  // destination before this batch and sat in no group — reachable only from the header.
  { label: 'Settings', path: '/settings', icon: Settings2 },
]

/** Batch 7's write surface. Admin-only, matching the routes and the API. */
export const adminNavItems: NavItem[] = [
  { label: 'Add a disc', path: '/collection/add', icon: Plus },
  { label: 'Trash', path: '/trash', icon: Trash2 },
  { label: 'Audit log', path: '/audit', icon: ScrollText },
  { label: 'Retailers', path: '/retailers', icon: Store },
  // Batch S3. Moved here from the foot of the old Stats page.
  { label: 'Export', path: '/export', icon: Download },
  // Batch T7. Where Craig settles the Blu-ray.com pages the matcher would not.
  { label: 'Disc specs', path: '/specs', icon: Disc3 },
  // Batch T9. Where Craig settles the films TMDB never matched.
  { label: 'Identify films', path: '/identify', icon: FileQuestion },
  // Batch W2. The valuation's run and the bid trial, moved off Home (#249).
  { label: 'Collection value', path: '/valuation', icon: PoundSterling },
  // AJ3 (#411). Who can sign in, and what each person may do.
  { label: 'People', path: '/admin/people', icon: UserRound },
  { label: 'Admin', path: '/admin', icon: ShieldCheck },
]

/**
 * The sidebar's information architecture.
 *
 * Built by name rather than by index. The previous version indexed into `navItems`
 * (`navItems[10]`, `navItems[13]`) so **removing one entry silently re-pointed three
 * groups at the wrong destinations** — and adding one left `AI settings` in no group at
 * all, which is how it ended up reachable only from the header. A lookup by path cannot
 * drift that way, and `byPath` throws rather than rendering a hole.
 */
function byPath(path: string): NavItem {
  const item = navItems.find((candidate) => candidate.path === path)
  if (!item) throw new Error(`nav-items: no destination at ${path}`)
  return item
}

export const navGroups: NavGroup[] = [
  {
    label: 'The archive',
    items: [byPath('/movies'), byPath('/collection/move'), byPath('/wanted'), byPath('/box-sets'), byPath('/collections')],
  },
  {
    label: 'Plan a movie night',
    items: [byPath('/movie-night'), byPath('/movie-night/cinema'), byPath('/calendar')],
  },
  {
    label: 'Explore',
    items: [byPath('/deals'), byPath('/price-alerts'), byPath('/dashboard'), byPath('/loans')],
  },
  { label: 'Personal', items: [byPath('/assistant'), byPath('/settings')] },
]

export const adminNavGroup: NavGroup = {
  label: 'Administration',
  items: adminNavItems,
}

/**
 * Whether a destination should appear, given what the API says is behind it.
 *
 * **`undefined` counts as "show".** The shell renders before `nav/sections` resolves, and
 * on a cold or offline load it may never resolve — hiding four destinations because a
 * count has not arrived yet would make the menu flicker, and hiding them permanently
 * because the request failed would be worse than the emptiness this feature is fixing.
 * So an unknown count shows the item; only a count that is genuinely `0` hides it.
 */
export function isVisible(item: NavItem, sections: NavSections | undefined): boolean {
  if (!item.showWhen) return true
  if (!sections) return true
  return sections[item.showWhen] > 0
}

/** The groups with their empty destinations removed, and any group left with nothing in
 *  it dropped entirely — a heading over no links is its own kind of dead menu item. */
export function visibleGroups(
  groups: NavGroup[],
  sections: NavSections | undefined,
  fullAccess = true,
): NavGroup[] {
  return groups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => isVisible(item, sections) && withinReach(item, fullAccess)),
    }))
    .filter((group) => group.items.length > 0)
}

/** AJ1 (#411): a member is never offered a page that only someone with full access can use. */
export function withinReach(item: NavItem, fullAccess: boolean): boolean {
  return fullAccess || !item.fullAccess
}

// ---------------------------------------------------------------------------
// Batch T3 — five tabs, a title in the top bar, and a "You" page
// ---------------------------------------------------------------------------

/** Everything that is not in the bottom bar lives on this page — `DECISIONS.md` #201. */
export const YOU_ITEM: NavItem = { label: 'You', path: '/you', icon: UserRound }

/**
 * The destinations the phone's bottom bar carries, in its order. Search is the fifth slot,
 * and is a button rather than a page. The "You" page lists everything *not* here.
 */
export const BOTTOM_BAR_PATHS = ['/dashboard', '/movies', '/collection/add', '/movie-night'] as const

const IN_THE_BAR = new Set<string>(BOTTOM_BAR_PATHS)

/**
 * The phone's top-level pages: the four bottom tabs and You — Batch V1, snag 5.
 *
 * Until V1 every menu destination counted, so Wanted, Deals, Settings and the rest had no
 * back arrow on a phone though the only way to them was through You. Now a page is
 * top-level only when the bottom bar or the person's initial reaches it directly.
 */
const TOP_LEVEL_PATHS = new Set<string>(['/', YOU_ITEM.path, ...BOTTOM_BAR_PATHS, '/movie-night/cinema'])

/** The destinations the You page lists: every one the bottom bar does not carry. */
const LISTED_ON_YOU = new Set<string>(
  [...navItems, ...adminNavItems].map(({ path }) => path).filter((path) => !IN_THE_BAR.has(path)),
)

/** A destination's second view, which answers as the destination itself: Releases is two
 *  calendars, and the cinema one is Releases to the top bar and the back arrow (AC7). */
const VIEW_OF: Record<string, string> = { '/calendar/cinema': '/calendar' }

/** Pages below a destination, named by what they show rather than where they sit. */
const SUB_PAGE_TITLES: Array<[prefix: string, title: string]> = [
  ['/movies/', 'Film'],
  ['/films/tmdb/', 'Film'],
  // AC4: a film's showings, under Movie night's At the cinema view.
  ['/movie-night/cinema/', 'At the cinema'],
  // AC5: a cinema trip; the film's name is the page's own heading.
  ['/movie-night/trips/', 'Cinema trip'],
  ['/movie-night/', 'Movie night'],
  ['/box-sets/', 'Box set'],
  ['/collections/', 'Collection'],
  ['/settings/', 'Settings'],
  // AE9 (#355): a person's page; their name is the page's own heading.
  ['/people/', 'Person'],
]

/**
 * Pages with no menu entry that sit below no destination's path, each with its name and the
 * page it is opened from — Batch T8b. "Your eBay" is reached from Settings' eBay tab, so
 * that is where its back arrow goes when there is no history to go back through.
 */
const OFF_MENU_PAGES: Record<string, { title: string; parent: string }> = {
  '/needs-you': { title: 'Needs you', parent: '/you' },
  '/ebay': { title: 'Your eBay', parent: '/settings' },
  // Batch W2. Every completion set, behind Home's row of the closest to complete.
  '/insights': { title: 'Completion', parent: '/dashboard' },
}

/**
 * Which destination the menu marks for a page: the one whose path is the longest that holds it
 * — AC4. At the cinema sits below Movie night, so a cinema page marks At the cinema alone, while
 * a movie night's own page still marks Movie night.
 */
export function activePath(pathname: string, items: NavItem[]): string | null {
  return items
    .map(({ path }) => path)
    .filter((path) => pathname === path || pathname.startsWith(`${path}/`))
    .sort((a, b) => b.length - a.length)[0] ?? null
}

/** A bottom tab or You, as opposed to anything reached from one. Everything else gets a back
 *  arrow in the phone's top bar. Movie night's At the cinema view is one of its tab's two views. */
export function isTopLevel(pathname: string): boolean {
  return TOP_LEVEL_PATHS.has(pathname)
}

/** What the phone's top bar calls this page when the page itself has not said. */
export function titleForPath(requested: string): string | null {
  const pathname = VIEW_OF[requested] ?? requested
  const exact = [...navItems, ...adminNavItems, YOU_ITEM].find(({ path }) => path === pathname)
  if (exact) return exact.label
  const offMenu = OFF_MENU_PAGES[pathname]
  if (offMenu) return offMenu.title
  const sub = SUB_PAGE_TITLES.find(([prefix]) => pathname.startsWith(prefix))
  if (sub) return sub[1]
  const parent = [...navItems, ...adminNavItems]
    .filter(({ path }) => pathname.startsWith(`${path}/`))
    .sort((a, b) => b.path.length - a.path.length)[0]
  return parent?.label ?? null
}

/** Where the back arrow goes when there is no history to go back through — a page opened
 *  from a notification or a shared link. A page the You page lists goes to You, where the
 *  person would have opened it from; anything below a destination goes to that destination. */
export function parentPath(requested: string): string {
  const pathname = VIEW_OF[requested] ?? requested
  if (LISTED_ON_YOU.has(pathname)) return YOU_ITEM.path
  const offMenu = OFF_MENU_PAGES[pathname]
  if (offMenu) return offMenu.parent
  if (pathname.startsWith('/films/')) return '/movies'
  const parent = [...navItems, ...adminNavItems]
    .filter(({ path }) => pathname.startsWith(`${path}/`))
    .sort((a, b) => b.path.length - a.path.length)[0]
  return parent?.path ?? '/dashboard'
}
