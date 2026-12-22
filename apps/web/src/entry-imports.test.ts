import { existsSync, readFileSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'

/**
 * **What the entry chunk holds** — 22 Dec (#436). A guard beside the budget (#393).
 *
 * Every module `main.tsx` reaches through static imports is in the entry chunk, the one script a
 * first open must download before Home can draw. The pages' calls (`lib/api.ts`) and their
 * schemas (`@mcu/shared`'s index, `schemas.ts`) were in it, 75 kB of the 780 kB budget, because
 * the shell imported a few calls from the same files. The shell now imports `lib/api-core.ts`
 * and `@mcu/shared/core`, and this walk fails, naming the chain, if anything in the shell reaches
 * the others again: the budget alone would only say the chunk had grown, not why.
 *
 * Type-only imports are skipped (the compiler erases them), and so are dynamic `import()`s,
 * which are what load each page.
 */

const src = dirname(fileURLToPath(import.meta.url))
const shared = resolve(src, '../../../packages/shared')
const sharedExports = (JSON.parse(readFileSync(join(shared, 'package.json'), 'utf8')) as {
  exports: Record<string, string>
}).exports

function resolveFile(base: string): string | null {
  for (const candidate of [base, `${base}.ts`, `${base}.tsx`, join(base, 'index.ts'), join(base, 'index.tsx')]) {
    if (/\.tsx?$/.test(candidate) && existsSync(candidate)) return candidate
  }
  return null
}

function resolveSpecifier(from: string, specifier: string): string | null {
  if (specifier.startsWith('@/')) return resolveFile(join(src, specifier.slice(2)))
  if (specifier.startsWith('.')) return resolveFile(resolve(dirname(from), specifier))
  if (specifier === '@mcu/shared' || specifier.startsWith('@mcu/shared/')) {
    const key = specifier === '@mcu/shared' ? '.' : `./${specifier.slice('@mcu/shared/'.length)}`
    const target = sharedExports[key]
    if (!target) throw new Error(`@mcu/shared has no export ${key}`)
    return join(shared, target)
  }
  return null // a package from node_modules
}

/** Every static, value-carrying import or re-export in a module's source. */
function staticImports(source: string): string[] {
  const found: string[] = []
  const withBindings = /^(import|export)\s+([^;'"]*?)\s+from\s+['"]([^'"]+)['"]/gm
  for (const [, , clause, specifier] of source.matchAll(withBindings)) {
    const bindings = clause.trim()
    if (bindings.startsWith('type ')) continue
    const named = /^\{([\s\S]*)\}$/.exec(bindings)
    if (named) {
      const parts = named[1].split(',').map((part) => part.trim()).filter(Boolean)
      if (parts.length > 0 && parts.every((part) => part.startsWith('type '))) continue
    }
    found.push(specifier)
  }
  for (const [, specifier] of source.matchAll(/^import\s+['"]([^'"]+)['"]/gm)) found.push(specifier)
  return found
}

/** Each module the entry reaches, with the module that first imported it. */
function walk(entry: string): Map<string, string | null> {
  const parent = new Map<string, string | null>([[entry, null]])
  const queue = [entry]
  while (queue.length > 0) {
    const file = queue.shift()!
    for (const specifier of staticImports(readFileSync(file, 'utf8'))) {
      const target = resolveSpecifier(file, specifier)
      if (target && !parent.has(target)) {
        parent.set(target, file)
        queue.push(target)
      }
    }
  }
  return parent
}

const entry = join(src, 'main.tsx')
const reached = walk(entry)
const name = (file: string) => relative(resolve(src, '../../..'), file)

function chain(file: string): string {
  const steps: string[] = []
  for (let at: string | null | undefined = file; at; at = reached.get(at)) steps.unshift(name(at))
  return steps.join(' → ')
}

describe('the entry chunk (#436, #393)', () => {
  it('reads every import form the source uses', () => {
    expect(
      staticImports(
        [
          "import type { A } from 'type-only'",
          "import { type B, type C } from 'inline-type-only'",
          "import { d, type E } from 'mixed'",
          "import F from 'default'",
          "import * as G from 'namespace'",
          "export * from 'reexport'",
          "export type { H } from 'type-reexport'",
          "import './side-effect.css'",
          "const page = lazy(() => import('dynamic'))",
          'import {\n  i,\n  type J,\n} from \'multiline\'',
        ].join('\n'),
      ),
    ).toEqual(['mixed', 'default', 'namespace', 'reexport', 'multiline', './side-effect.css'])
  })

  it("reaches the shell's own calls and schemas, so the walk is following real imports", () => {
    expect(reached.has(join(src, 'lib/api-core.ts'))).toBe(true)
    expect(reached.has(join(shared, 'src/core.ts'))).toBe(true)
    expect(reached.has(join(src, 'components/SearchBar.tsx'))).toBe(true)
  })

  it.each([
    ['the pages’ calls', 'apps/web/src/lib/api.ts'],
    ['the pages’ schemas', 'packages/shared/src/schemas.ts'],
    ['Administration, an admin’s page', 'apps/web/src/pages/AdminPage.tsx'],
    ['the review assigning panel', 'apps/web/src/components/admin/AssignReviewsPanel.tsx'],
  ])('leaves out %s', (_label, path) => {
    const file = resolve(src, '../../..', path)
    expect(existsSync(file)).toBe(true)
    expect(reached.has(file) ? chain(file) : null).toBeNull()
  })
})
