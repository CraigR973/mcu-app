import { readFileSync, readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

/**
 * AJ2 (#411): nothing on screen assumes exactly two people. The app was written for Craig and
 * Mark, so its words said "the other person", "both of you" and "either of you"; with members
 * those are wrong. This reads every source file's strings and JSX text, comments removed, and
 * fails on a phrase that only makes sense with two. Comments may still say "both people": they
 * describe the history, not the screen.
 */
const TWO_PERSON = [
  'the other person',
  'both of you',
  'you both',
  'either of you',
  'neither of you',
  'the two of you',
  'two-person',
  'both people',
  'both diaries',
]

const sourceRoot = fileURLToPath(new URL('./', import.meta.url))

function sources(directory: string): { path: string; source: string }[] {
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const path = `${directory}/${entry.name}`
    if (entry.isDirectory()) return sources(path)
    if (!/\.tsx?$/.test(entry.name) || /\.test\.tsx?$/.test(entry.name)) return []
    return [{ path: path.slice(sourceRoot.length).replace(/^\/+/, ''), source: readFileSync(path, 'utf8') }]
  })
}

/** Block and JSX comments, then line comments (not the `//` of a URL, which follows a colon). */
function withoutComments(source: string): string {
  return source.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:])\/\/[^\n]*/g, '$1')
}

describe('words for more than two (AJ2)', () => {
  it('reads every source file', () => {
    expect(sources(sourceRoot).length).toBeGreaterThan(200)
  })

  it('has no on-screen phrase that assumes exactly two people', () => {
    const found = sources(sourceRoot).flatMap(({ path, source }) => {
      const text = withoutComments(source).toLowerCase()
      return TWO_PERSON.filter((phrase) => text.includes(phrase)).map((phrase) => `${path}: "${phrase}"`)
    })
    expect(found).toEqual([])
  })

  it('would catch one', () => {
    const caught = (source: string) => TWO_PERSON.some((phrase) => withoutComments(source).toLowerCase().includes(phrase))
    expect(caught("<p>Either of you can hand it over.</p>")).toBe(true)
    expect(caught("const body = 'The other person gets a notification.'")).toBe(true)
    expect(caught('// Both people lend discs\nconst x = 1')).toBe(false)
    expect(caught("{/* both of you */}<a href='https://example.com/a'>Everyone</a>")).toBe(false)
  })
})
