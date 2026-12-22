import { describe, expect, it } from 'vitest'

import * as core from './core'
import * as index from './index'

/**
 * `core.ts` holds the schemas the web shell reads before any page loads (#436); the index still
 * offers them to every page. The same objects, not copies: a page and the shell parsing one
 * answer must agree, and a schema defined twice would drift.
 */
describe('@mcu/shared/core (#436)', () => {
  it('is offered through the index unchanged', () => {
    const names = Object.keys(core)
    expect(names.length).toBeGreaterThan(20)
    for (const name of names) {
      expect(index[name as keyof typeof index], name).toBe(core[name as keyof typeof core])
    }
  })

  it('holds what sign-in reads, so the shell needs nothing from the index', () => {
    expect(core.tokenPairSchema.parse({
      accessToken: 'a',
      refreshToken: 'r',
      tokenType: 'bearer',
      expiresIn: 900,
    }).tokenType).toBe('bearer')
    expect(core.apiErrorSchema.parse({ detail: 'Wrong PIN' }).detail).toBe('Wrong PIN')
    expect(Object.keys(core)).toEqual(expect.arrayContaining([
      'profileResponseSchema',
      'navSectionsSchema',
      'searchResponseSchema',
      'collectionItemSchema',
      'pushDeviceStatusSchema',
    ]))
  })
})
