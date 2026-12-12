import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { WORLD_DIR } from '../harness/env.ts'

export interface Call {
  kind: 'call' | 'unfaked' | 'unknown' | string
  host: string
  path: string
  query?: string
  method?: string
  body?: string
  t: number
  [key: string]: unknown
}

/** The calls in the fake world's log. Another process appends to it a line at a time, and a read
 *  can land mid-append: the half-written last line is the next read's, so only the lines a newline
 *  ends count. Read whole, a half line failed main's run on 12 Dec, mid-string, in the leak check. */
export function completeCalls(text: string): Call[] {
  return text
    .slice(0, text.lastIndexOf('\n') + 1)
    .split('\n')
    .filter(Boolean)
    .map((line) => JSON.parse(line) as Call)
}

/** The fake outside world, seen from a case: what the app asked it, and what it should say. */
export const world = {
  log(): Call[] {
    const file = path.join(WORLD_DIR, 'log.jsonl')
    if (!existsSync(file)) return []
    return completeCalls(readFileSync(file, 'utf8'))
  },
  /** Calls to one host (and, optionally, a path fragment) since `since`. */
  calls(host: string, since = 0, pathPart = ''): Call[] {
    return world.log().filter((c) => c.kind === 'call' && c.host === host && c.t >= since && c.path.includes(pathPart))
  },
  /** Anything that tried to leave: an unfaked host, or a path on a faked host nobody wrote. */
  leaks(since = 0): Call[] {
    return world.log().filter((c) => (c.kind === 'unfaked' || c.kind === 'unknown') && c.t >= since)
  },
  scenario(): Record<string, unknown> {
    const file = path.join(WORLD_DIR, 'scenario.json')
    return existsSync(file) ? (JSON.parse(readFileSync(file, 'utf8')) as Record<string, unknown>) : {}
  },
  setScenario(values: Record<string, unknown>): void {
    writeFileSync(path.join(WORLD_DIR, 'scenario.json'), JSON.stringify({ ...world.scenario(), ...values }))
  },
  clearScenario(): void {
    writeFileSync(path.join(WORLD_DIR, 'scenario.json'), '{}')
  },
}
