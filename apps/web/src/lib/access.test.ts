import { describe, expect, it } from 'vitest'

import { hasFullAccess } from './access'

describe('full access (AJ1, #411)', () => {
  it('is the admin and Mark’s role, never a member or someone not signed in', () => {
    expect(hasFullAccess('admin')).toBe(true)
    expect(hasFullAccess('viewer')).toBe(true)
    expect(hasFullAccess('member')).toBe(false)
    expect(hasFullAccess(undefined)).toBe(false)
    expect(hasFullAccess(null)).toBe(false)
  })
})
