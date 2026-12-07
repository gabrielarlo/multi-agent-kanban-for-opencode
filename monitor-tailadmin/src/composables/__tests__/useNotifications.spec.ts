import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import {
  dayKey,
  ticketUrl,
  pruneToToday,
  createNotifications,
  NOTIFICATIONS_PREFIX,
  MAX_ENTRIES,
} from '../useNotifications'

// jsdom has no usable localStorage here (opaque origin), so provide a plain one.
function makeStorage() {
  const map = new Map()
  return {
    get length() {
      return map.size
    },
    key: (i) => Array.from(map.keys())[i] ?? null,
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => {
      map.set(k, String(v))
    },
    removeItem: (k) => {
      map.delete(k)
    },
    clear: () => map.clear(),
  }
}

describe('useNotifications', () => {
  let store

  beforeEach(() => {
    store = makeStorage()
    vi.stubGlobal('localStorage', store)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('builds a ticket url that opens the board with the task selected', () => {
    expect(ticketUrl('proj', 'T-1')).toBe('/proj?task=T-1')
    expect(ticketUrl('a b', 'KAN-2')).toBe('/a%20b?task=KAN-2')
  })

  it('prunes older day buckets and keeps today', () => {
    store.setItem(NOTIFICATIONS_PREFIX + '2000-01-01', JSON.stringify([{ id: 'old' }]))
    store.setItem(NOTIFICATIONS_PREFIX + '2000-01-02', JSON.stringify([{ id: 'older' }]))
    store.setItem(NOTIFICATIONS_PREFIX + dayKey(), JSON.stringify([{ id: 'today' }]))
    pruneToToday()
    expect(store.getItem(NOTIFICATIONS_PREFIX + '2000-01-01')).toBeNull()
    expect(store.getItem(NOTIFICATIONS_PREFIX + '2000-01-02')).toBeNull()
    expect(store.getItem(NOTIFICATIONS_PREFIX + dayKey())).not.toBeNull()
  })

  it('records today events newest first and caps the bucket', () => {
    const n = createNotifications()
    for (let i = 0; i < MAX_ENTRIES + 5; i++) {
      n.record({ task: { id: 'T-' + i, title: 't' + i }, projectId: 'p', projectName: 'P', kind: 'done', label: 'Done' })
    }
    expect(n.items.value.length).toBe(MAX_ENTRIES)
    expect(n.items.value[0].taskId).toBe('T-' + (MAX_ENTRIES + 4))
    expect(n.items.value[n.items.value.length - 1].taskId).toBe('T-5')
  })

  it('ignores records without a task id', () => {
    const n = createNotifications()
    n.record({ projectId: 'p' })
    expect(n.items.value).toHaveLength(0)
  })

  it('degrades gracefully when storage writes throw', () => {
    vi.spyOn(store, 'setItem').mockImplementation(() => {
      throw new Error('quota')
    })
    const n = createNotifications()
    expect(() => n.record({ task: { id: 'T-1' }, projectId: 'p', projectName: 'P' })).not.toThrow()
  })
})
