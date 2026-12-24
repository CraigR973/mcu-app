import { describe, expect, it } from 'vitest'
import type { CompletionSet } from '@mcu/shared'

import { closestToComplete, homeCompletion, yearsAgo } from './home'

function set(name: string, owned: number, total: number): CompletionSet {
  return {
    id: `id-${name}`,
    setType: 'director',
    setKey: name,
    setName: name,
    ownedCount: owned,
    totalCount: total,
    missingCount: total - owned,
    percentComplete: Math.floor((owned / total) * 100),
    lastRefreshed: null,
    personProfilePath: null,
    excludedCount: 0,
    missingFilms: [],
  }
}

const actor = (name: string, owned: number, total: number): CompletionSet => ({ ...set(name, owned, total), setType: 'actor' })
const names = (sets: CompletionSet[]) => sets.map((s) => s.setName)

describe('homeCompletion — AR1 (#449)', () => {
  it('leads with at most two sets one film away, then the closest actor, three in all', () => {
    const out = homeCompletion([set('A', 9, 10), set('B', 19, 20), set('C', 4, 5), set('Far', 10, 40), actor('Actor', 30, 55), set('Done', 6, 6)])
    expect(names(out.lastFilm)).toEqual(['B', 'A'])
    expect(out.near).toBeNull()
    expect(names(out.rows)).toEqual(['Actor'])
    expect(names(out.completed)).toEqual(['Done'])
  })

  it('with none one film away, takes the closest with up to three missing as near, then the actor and the next', () => {
    const out = homeCompletion([set('Three', 7, 10), set('Four', 6, 10), actor('Actor', 30, 55)])
    expect(out.near?.setName).toBe('Three')
    expect(names(out.rows)).toEqual(['Actor', 'Four'])
  })

  it('with nothing close, rows the closest first, and counts an actor there as the actor', () => {
    const out = homeCompletion([actor('Close actor', 6, 10), set('Dir', 10, 20), actor('Other actor', 1, 50)])
    expect(out.lastFilm).toEqual([])
    expect(out.near).toBeNull()
    expect(names(out.rows)).toEqual(['Close actor', 'Dir', 'Other actor'])
  })

  it('does not look for an actor when the lead is one', () => {
    const out = homeCompletion([actor('Actor', 9, 10), set('Dir', 10, 20), actor('Other', 1, 50)])
    expect(names(out.lastFilm)).toEqual(['Actor'])
    expect(names(out.rows)).toEqual(['Dir', 'Other'])
  })
})

describe('closestToComplete — Batch W2', () => {
  it('leads with the fewest films missing, whatever the share', () => {
    const order = closestToComplete([set('Many', 18, 353), set('Two short', 3, 5), set('One short', 10, 11)])
    expect(order.map((s) => s.setName)).toEqual(['One short', 'Two short', 'Many'])
  })

  it('puts a finished set after the unfinished ones', () => {
    const order = closestToComplete([set('Done', 6, 6), set('Nearly', 5, 6)])
    expect(order.map((s) => s.setName)).toEqual(['Nearly', 'Done'])
  })

  it('breaks a tie on the share, then the name', () => {
    const order = closestToComplete([set('B', 8, 10), set('A', 8, 10), set('Higher', 18, 20)])
    expect(order.map((s) => s.setName)).toEqual(['Higher', 'A', 'B'])
  })

  it('leaves the list it was given alone', () => {
    const given = [set('B', 1, 2), set('A', 1, 3)]
    closestToComplete(given)
    expect(given.map((s) => s.setName)).toEqual(['B', 'A'])
  })
})

describe('yearsAgo', () => {
  it('says "a year" for one, and counts the rest', () => {
    expect(yearsAgo(1)).toBe('A year ago')
    expect(yearsAgo(4)).toBe('4 years ago')
  })
})
