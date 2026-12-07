import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import Board from '../Board.vue'
import Projects from '../Projects.vue'

describe('tab titles', () => {
  beforeEach(() => {
    document.title = ''
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({ ok: false, json: async () => ({}) })))
    Object.defineProperty(window, 'matchMedia', {
      writable: true,
      value: vi.fn().mockImplementation((query: string) => ({
        matches: false,
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      })),
    })
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('board sets title from selected project', async () => {
    mount(Board, {
      props: { projectSlug: 'my-project' },
      global: { stubs: { TaskModal: true, teleport: true } },
    })
    await flushPromises()
    expect(document.title).toBe('my-project — Kanban Monitor')
  })

  it('board falls back to default title when no project name', async () => {
    mount(Board, {
      props: { projectSlug: '' },
      global: { stubs: { TaskModal: true, teleport: true } },
    })
    await flushPromises()
    expect(document.title).toBe('multi-agent-kanban-style-test — Kanban Monitor')
  })

  it('projects view sets projects title on mount', async () => {
    mount(Projects)
    await flushPromises()
    expect(document.title).toBe('Projects — Kanban Monitor')
  })
})
