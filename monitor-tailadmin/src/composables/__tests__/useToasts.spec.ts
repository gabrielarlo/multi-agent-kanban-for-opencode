import { describe, it, expect } from 'vitest'
import { createSeenTracker } from '../useToasts'

describe('createSeenTracker', () => {
  it('seeds on the first snapshot without emitting', () => {
    const t = createSeenTracker()
    expect(t.update([{ id: 'T-1', state: 'Done', questions: [{ id: 'q1' }] }])).toEqual([])
  })

  it('emits a done event only on a transition into Done', () => {
    const t = createSeenTracker()
    t.update([{ id: 'T-1', state: 'Review' }])
    const ev = t.update([{ id: 'T-1', state: 'Done' }])
    expect(ev).toHaveLength(1)
    expect(ev[0]).toMatchObject({ kind: 'done', label: 'Done' })
    expect(t.update([{ id: 'T-1', state: 'Done' }])).toEqual([])
  })

  it('emits a question event for a new unanswered question only', () => {
    const t = createSeenTracker()
    t.update([{ id: 'T-1', state: 'Planned', questions: [{ id: 'q1', answered: true }] }])
    expect(t.update([{ id: 'T-1', state: 'Planned', questions: [{ id: 'q1', answered: true }] }])).toEqual([])
    const ev = t.update([{ id: 'T-1', state: 'Planned', questions: [{ id: 'q2', answered: false }] }])
    expect(ev).toHaveLength(1)
    expect(ev[0]).toMatchObject({ kind: 'question', label: 'New question' })
  })

  it('ignores archived tasks and keeps trackers independent per project', () => {
    const a = createSeenTracker()
    const b = createSeenTracker()
    a.update([{ id: 'T-1', state: 'Review' }])
    expect(b.update([{ id: 'T-1', state: 'Done' }])).toEqual([])
    expect(a.update([{ id: 'T-1', state: 'Done' }, { id: 'T-2', state: 'Done', archived: true }])).toHaveLength(1)
  })

  it('emits needs-human only on transition, not on first snapshot or repeats', () => {
    const t = createSeenTracker()
    // first snapshot seeds: no emit even if already needs-human
    expect(t.update([{ id: 'T-1', state: 'Planned', autoRounds: 12 }])).toEqual([])

    // transition to 12/12 emits once
    const t2 = createSeenTracker()
    t2.update([{ id: 'T-1', state: 'Planned', autoRounds: 11 }])
    const ev = t2.update([{ id: 'T-1', state: 'Planned', autoRounds: 12 }])
    expect(ev).toHaveLength(1)
    expect(ev[0]).toMatchObject({ kind: 'human', label: 'Needs human', task: { id: 'T-1' } })
    // identical poll emits nothing
    expect(t2.update([{ id: 'T-1', state: 'Planned', autoRounds: 12 }])).toEqual([])

    // hold set emits once
    const t3 = createSeenTracker()
    t3.update([{ id: 'T-1', state: 'Planned', autoRounds: 0, hold: '' }])
    const evHold = t3.update([{ id: 'T-1', state: 'Planned', autoRounds: 0, hold: 'editor' }])
    expect(evHold).toHaveLength(1)
    expect(evHold[0]).toMatchObject({ kind: 'human', label: 'Needs human' })
    expect(t3.update([{ id: 'T-1', state: 'Planned', autoRounds: 0, hold: 'editor' }])).toEqual([])
  })

  it('re-emits needs-human after leaving and re-entering, and Done stays done-only', () => {
    const t = createSeenTracker()
    t.update([{ id: 'T-1', state: 'Planned', autoRounds: 12 }])
    // leave needs-human
    t.update([{ id: 'T-1', state: 'Planned', autoRounds: 0, hold: '' }])
    // re-enter emits again
    const ev = t.update([{ id: 'T-1', state: 'Planned', autoRounds: 12 }])
    expect(ev).toHaveLength(1)
    expect(ev[0]).toMatchObject({ kind: 'human' })

    // Done transition emits only done (not human) even if counters were high
    const t2 = createSeenTracker()
    t2.update([{ id: 'T-2', state: 'Review', autoRounds: 12 }])
    const evDone = t2.update([{ id: 'T-2', state: 'Done', autoRounds: 12 }])
    expect(evDone).toHaveLength(1)
    expect(evDone[0]).toMatchObject({ kind: 'done', label: 'Done' })
  })
})
