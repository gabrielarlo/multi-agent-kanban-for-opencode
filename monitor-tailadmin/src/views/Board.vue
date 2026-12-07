<template>
  <div class="min-h-screen bg-slate-100 text-slate-900 antialiased dark:bg-slate-950 dark:text-slate-100">
    <header id="site-header" class="sticky top-0 z-40 border-b border-slate-200/80 bg-white/80 backdrop-blur-md dark:border-slate-800 dark:bg-slate-900/80">
      <div class="px-4 py-2 flex items-center gap-3 flex-wrap">
        <div class="flex items-center gap-2 min-w-0">
          <span class="w-8 h-8 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white font-bold flex items-center justify-center shadow-sm">K</span>
          <div class="min-w-0">
            <h1 class="font-bold leading-tight truncate">Multi-Agent Kanban Monitor</h1>
            <router-link to="/" class="text-xs text-slate-500 dark:text-slate-400 truncate hover:underline focus-visible:outline-2 focus-visible:outline-indigo-500 inline-flex items-center min-h-[44px]">← Projects · {{ projectName }}</router-link>
          </div>
        </div>
        <div class="w-full sm:w-auto sm:ml-auto flex items-center gap-2 text-sm flex-wrap">
          <span class="text-slate-500 tabular-nums dark:text-slate-400">{{ clock }}</span>
          <span class="flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400"><span class="w-2 h-2 rounded-full bg-emerald-500 inline-block motion-safe:animate-pulse"></span>live</span>
          <button @click="openModels" class="border border-slate-300 rounded-lg px-2 py-1 text-xs min-h-[44px] max-w-[220px] truncate bg-white hover:bg-slate-100 dark:bg-slate-900 dark:border-slate-700 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500" :title="selectedModel || 'Choose model'">Model: {{ shortModel(selectedModel) || '…' }}</button>
          <button @click="cycleTheme" :aria-label="'Theme: ' + theme + ' (click to change)'" :title="'Theme: ' + theme" class="border border-slate-300 rounded-lg min-h-[44px] min-w-[44px] inline-flex items-center justify-center text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg v-if="theme === 'dark'" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" class="w-4 h-4"><path stroke-linecap="round" d="M10 2v1.5M10 16.5V18M2 10h1.5M16.5 10H18M4.3 4.3l1 1M14.7 14.7l1 1M4.3 15.7l1-1M14.7 5.3l1-1"/><circle cx="10" cy="10" r="3.2"/></svg>
            <svg v-else-if="theme === 'light'" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" class="w-4 h-4"><path stroke-linejoin="round" d="M15.5 13.5A6.5 6.5 0 0 1 6.5 4.5a6.5 6.5 0 1 0 9 9Z"/></svg>
            <svg v-else viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" class="w-4 h-4"><rect x="2.5" y="4" width="15" height="10" rx="1.5"/><path stroke-linecap="round" d="M7.5 17h5"/></svg>
          </button>
          <button @click="showLegend = true" aria-label="Board legend" title="Board legend" class="border border-slate-300 rounded-lg min-h-[44px] min-w-[44px] inline-flex items-center justify-center text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path stroke-linecap="round" d="M10 9v4.5"/><circle cx="10" cy="6.5" r=".7" fill="currentColor" stroke="none"/></svg>
          </button>
          <button @click="showSettings = true" aria-label="Settings" title="Settings" class="border border-slate-300 rounded-lg min-h-[44px] min-w-[44px] inline-flex items-center justify-center text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" class="w-4 h-4" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M8.2 2.8h3.6l.5 1.7c.4.2.8.4 1.1.6l1.7-.6 1.8 3.1-1.3 1.2v1.2l1.3 1.2-1.8 3.1-1.7-.6c-.3.2-.7.4-1.1.6l-.5 1.7H8.2l-.5-1.7c-.4-.2-.8-.4-1.1-.6l-1.7.6-1.8-3.1 1.3-1.2V9.8L3.1 8.6l1.8-3.1 1.7.6c.3-.2.7-.4 1.1-.6l.5-1.7Z"/><circle cx="10" cy="10" r="2.5"/></svg>
          </button>
          <button @click="openSearch" aria-label="Search tickets" title="Search tickets" class="border border-slate-300 rounded-lg min-h-[44px] min-w-[44px] inline-flex items-center justify-center text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><circle cx="9" cy="9" r="5.5"/><path stroke-linecap="round" d="M13.5 13.5 17 17"/></svg>
          </button>
          <button v-if="local" @click="showAdd = true" aria-label="Add task" title="Add task" class="bg-indigo-600 text-white rounded-lg min-h-[44px] min-w-[44px] inline-flex items-center justify-center shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" class="w-4 h-4"><path stroke-linecap="round" d="M10 4v12M4 10h12"/></svg>
          </button>
          <button @click="load" aria-label="Refresh board" title="Refresh board" class="border border-slate-300 rounded-lg min-h-[44px] min-w-[44px] inline-flex items-center justify-center text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" stroke-linejoin="round" d="M16.5 10a6.5 6.5 0 1 1-1.9-4.6M16.5 2.5v3.5h-3.5"/></svg>
          </button>
        </div>
      </div>
    </header>

    <section id="agents-bar" class="sticky top-[var(--sticky-top,57px)] z-30 bg-slate-100/95 pb-2 px-4 pt-3 backdrop-blur-md dark:bg-slate-950/95">
      <div class="flex items-baseline gap-2">
        <h2 class="text-sm font-semibold">Agents — current work</h2>
        <span v-if="models.length" class="text-xs bg-indigo-50 text-indigo-700 border border-indigo-200 rounded-full px-2 py-0.5 dark:bg-indigo-950 dark:text-indigo-300 dark:border-indigo-800">{{ selectedModel }}</span>
        <span class="ml-auto text-xs text-slate-500 dark:text-slate-400">updates every 5s</span>
        <button type="button" class="sm:hidden inline-flex items-center justify-center min-h-[44px] min-w-[44px] rounded-lg text-slate-600 hover:bg-slate-200 dark:text-slate-300 dark:hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500" :aria-label="agentsCollapsed ? 'Show agents' : 'Hide agents'" :title="agentsCollapsed ? 'Show agents' : 'Hide agents'" :aria-expanded="!agentsCollapsed" aria-controls="agents-grid" @click="agentsCollapsed = !agentsCollapsed">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" class="w-4 h-4 transition-transform" :class="agentsCollapsed ? '' : 'rotate-180'"><path stroke-linecap="round" stroke-linejoin="round" d="M5 8l5 5 5-5"/></svg>
        </button>
      </div>
      <p class="text-xs text-slate-400 mt-0.5 dark:text-slate-500" title="Sweeper ticks every 5s (LaunchAgent)">Next pickup sweep in <span role="timer" aria-label="Next pickup sweep countdown" class="font-semibold tabular-nums text-slate-600 dark:text-slate-300">{{ pickupIn }}s</span> · every 5s.</p>
      <div id="agents-grid" v-show="!agentsCollapsed" class="grid grid-cols-1 sm:!grid sm:grid-cols-2 lg:grid-cols-4 gap-2 mt-2">
        <div v-for="a in agents" :key="a.id" class="bg-white border border-slate-200 rounded-xl px-2.5 py-2 shadow-sm dark:bg-slate-900 dark:border-slate-800" :class="a.task ? 'ring-2 ring-indigo-400 border-indigo-400 dark:ring-indigo-500 dark:border-indigo-500' : ''">
          <div class="flex items-center gap-2 min-w-0">
            <span class="w-6 h-6 shrink-0 rounded-md flex items-center justify-center text-xs font-bold" :class="agentBadge(a.id)">{{ agentInitial(a.id) }}</span>
            <span class="font-semibold text-sm truncate">{{ a.name }}</span>
            <span class="ml-auto shrink-0 text-xs"><span v-if="a.task" class="text-indigo-600 dark:text-indigo-400 inline-flex items-center gap-1.5"><span class="relative flex w-2 h-2"><span class="motion-safe:animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-500 opacity-75"></span><span class="relative inline-flex rounded-full h-2 w-2 bg-indigo-600 dark:bg-indigo-400"></span></span>{{ a.task }}</span><span v-else class="text-slate-500 dark:text-slate-400">● idle</span></span>
          </div>
          <div v-if="a.task || a.lastAction" class="mt-1 text-xs text-slate-500 truncate dark:text-slate-400">{{ a.lastAction || (a.task + ' · ' + taskState(a.task)) }}</div>
          <div v-else-if="lastByAgent(a.id)" class="mt-1 text-xs text-slate-500 truncate dark:text-slate-400">{{ lastByAgent(a.id) }}</div>
        </div>
      </div>
    </section>

    <main class="p-3">
      <div v-if="loadError" class="mb-3 bg-red-50 border border-red-200 text-red-800 rounded-xl px-3 py-2 text-sm flex items-center gap-2 flex-wrap dark:bg-red-950/60 dark:border-red-800 dark:text-red-200">
        <span>Could not load board data ({{ loadError }}).</span>
        <button @click="load" class="underline font-medium min-h-[44px] min-w-[32px] px-1.5 py-0 rounded focus-visible:outline-2 focus-visible:outline-red-500">Retry</button>
      </div>
      <div v-if="unknown" class="mb-3 bg-amber-50 border border-amber-200 text-amber-800 rounded-xl px-3 py-2 text-sm dark:bg-amber-950/50 dark:border-amber-800 dark:text-amber-200">
        <span>Unknown project "{{ projectSlug }}".</span>
        <router-link to="/" class="underline font-medium ml-1">Back to projects</router-link>
      </div>
      <div v-else-if="!local && !loading" class="mb-3 bg-slate-100 border border-slate-200 text-slate-600 rounded-xl px-3 py-2 text-sm dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300">Read-only: this board is served by another monitor. Queue, steer, add, delete and sync are disabled here.</div>
      <div v-if="loading" class="space-y-2" aria-live="polite" aria-label="Loading board">
        <div class="h-4 w-32 rounded bg-slate-200 dark:bg-slate-800 motion-safe:animate-shimmer bg-[length:200%_100%] bg-gradient-to-r from-slate-200 via-slate-100 to-slate-200 dark:from-slate-800 dark:via-slate-700 dark:to-slate-800"></div>
        <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <div v-for="i in 6" :key="i" class="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-2 space-y-2">
            <div class="h-3 w-16 rounded bg-slate-200 dark:bg-slate-800 motion-safe:animate-shimmer bg-[length:200%_100%] bg-gradient-to-r from-slate-200 via-slate-100 to-slate-200 dark:from-slate-800 dark:via-slate-700 dark:to-slate-800"></div>
            <div class="h-16 rounded-lg bg-slate-100 dark:bg-slate-800"></div>
          </div>
        </div>
      </div>
      <div v-else-if="!unknown" class="grid grid-cols-1 md:grid-cols-3 xl:grid-cols-6 gap-2 items-start">
        <section v-for="col in columns" :key="col.name" class="rounded-xl border border-slate-200 bg-white min-w-0 shadow-sm dark:bg-slate-900 dark:border-slate-800">
          <header class="sticky top-[var(--cols-top,118px)] z-20 rounded-t-[10px] shadow-[0_1px_2px_rgba(0,0,0,0.08)] px-3 py-2 min-h-[42px] font-semibold text-sm flex items-center border-b-2" :class="col.header">
            {{ col.name }}
            <span v-if="hasPending(col.name)" title="Waiting for user answers" aria-label="Waiting for user answers" class="ml-1 inline-flex items-center justify-center w-4 h-4 rounded-full bg-amber-400 text-white text-[11px] font-bold leading-none">?</span>
            <button v-if="col.name === 'Done'" @click="openSpecs()" class="ml-auto border border-slate-300 rounded-lg px-1.5 py-0 min-h-[44px] min-w-[44px] inline-flex items-center justify-center text-slate-500 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500" title="View specs.md" aria-label="View specs.md">
              <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" class="w-4 h-4" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M6 2.5h5.5L15 6v11.5H6zM11.5 2.5V6H15M8.5 10h4M8.5 12.5h4"/></svg>
            </button>
            <button v-if="col.name === 'Done'" @click="showArchived = true" class="ml-1 mr-1 border border-slate-300 rounded-lg px-1.5 py-0 min-h-[24px] min-w-[32px] inline-flex items-center justify-center gap-1 text-slate-500 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500" title="Show archived tickets" aria-label="Show archived tickets">
              <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" class="w-4 h-4" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M3 5.5h14v2H3zM5 7.5V16h10V7.5M8 10h4"/></svg>
              <span v-if="archivedTotal" class="text-[11px] font-semibold tabular-nums">{{ archivedTotal }}</span>
            </button>
            <span :class="col.name === 'Done' ? '' : 'ml-auto'" class="text-xs bg-slate-100 rounded-full px-2 dark:bg-slate-800 dark:text-slate-300">{{ tasksByState(col.name).length }}</span>
          </header>
          <div class="p-2 space-y-2">
            <p v-if="!tasksByState(col.name).length" class="text-xs text-slate-400 text-center py-4 dark:text-slate-500">empty</p>
            <article v-for="t in tasksByState(col.name)" :key="t.id" class="border border-slate-200 rounded-xl p-2 text-sm bg-white shadow-sm min-w-0 transition-all duration-200 hover:shadow-md hover:-translate-y-0.5 dark:bg-slate-900 dark:border-slate-700 motion-safe:animate-slide-up" :class="[isProcessing(t) ? 'ring-2 ring-indigo-400 border-indigo-400 dark:ring-indigo-500 dark:border-indigo-500' : '', t.pending ? 'ring-2 ring-amber-400 border-amber-400 dark:ring-amber-500 dark:border-amber-500' : '']">
              <div v-if="isProcessing(t)" aria-hidden="true" class="h-1 -mx-2 -mt-2 mb-2 rounded-t-xl overflow-hidden bg-indigo-100 dark:bg-indigo-950"><div class="h-full w-1/4 rounded-full bg-indigo-500 motion-safe:animate-sweep dark:bg-indigo-400"></div></div>
              <div class="text-xs text-slate-500 dark:text-slate-400">{{ t.id }}</div>
              <h3 class="font-bold leading-snug break-words">{{ t.title }}</h3>
              <p v-if="t.goal" class="text-xs text-slate-600 mt-0.5 break-words dark:text-slate-300">{{ t.goal }}</p>
              <div v-if="t.model" class="mt-1.5 text-[11px] font-mono bg-slate-100 border border-slate-200 rounded-md px-1.5 py-0.5 truncate dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300" :title="t.model">{{ t.model }}</div>
              <div v-if="t.ownerChain" class="mt-1 text-[11px] text-slate-400 truncate dark:text-slate-500">{{ t.ownerChain }}</div>
              <div v-if="t.blockedBy && t.blockedBy.length" class="mt-1 min-w-0">
                <span v-if="isBlocked(t)" class="inline-flex items-center rounded-full bg-rose-50 border border-rose-200 px-2 py-0.5 text-[11px] font-medium text-rose-700 dark:bg-rose-950/50 dark:border-rose-800 dark:text-rose-300">Blocked</span>
                <span v-else class="inline-flex items-center rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[11px] font-medium text-emerald-700 dark:bg-emerald-950/50 dark:border-emerald-800 dark:text-emerald-300">Unblocked</span>
                <div class="text-[11px] text-slate-500 mt-0.5 truncate dark:text-slate-400" :title="'Blocked by ' + blockersText(t)">Blocked by: {{ blockersText(t) }}</div>
              </div>
              <div v-if="t.ac && t.ac.length" class="mt-1 text-xs text-slate-600 dark:text-slate-300">
                <div class="text-[11px] text-slate-500 dark:text-slate-400">{{ acDone(t) }}/{{ t.ac.length }} AC</div>
                <ul class="space-y-0.5">
                  <li v-for="(a, i) in visibleAcs(t)" :key="i" class="flex items-center gap-1 min-w-0">
                    <input type="checkbox" :checked="acIsDone(a)" disabled class="shrink-0 h-3 w-3 rounded border-slate-300 dark:border-slate-600" />
                    <span class="truncate" :class="acIsDone(a) ? 'line-through text-slate-400 dark:text-slate-500' : ''">{{ acText(a) }}</span>
                  </li>
                  <li v-if="t.ac.length > 2 && !expanded[t.id]"><button @click="expanded[t.id] = true" class="text-indigo-600 text-[11px] min-h-[44px] min-w-[32px] px-1.5 py-0 -ml-2 rounded hover:underline dark:text-indigo-400">+ {{ t.ac.length - 2 }} more</button></li>
                </ul>
              </div>
              <details v-if="t.verdict" class="group mt-1 text-[11px] rounded-lg px-1.5 py-0.5 border" :class="t.verdict.startsWith('block') ? 'bg-red-50 border-red-200 text-red-800 dark:bg-red-950/50 dark:border-red-800 dark:text-red-200' : 'bg-amber-50 border-amber-200 text-amber-800 dark:bg-amber-950/50 dark:border-amber-800 dark:text-amber-200'"><summary class="cursor-pointer break-words whitespace-normal"><span class="group-open:hidden">Challenge: {{ truncate(t.verdict, 40) }}</span><span class="hidden group-open:inline">Challenge: {{ t.verdict }}</span></summary><p class="break-words mt-0.5">{{ t.verdict }}</p></details>
              <details v-if="t.implNotes" class="mt-1 text-[11px] rounded-lg px-1.5 py-0.5 border bg-slate-50 border-slate-200 text-slate-700 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300"><summary class="cursor-pointer break-words whitespace-normal">Implementation: {{ truncate(t.implNotes, 40) }}</summary><p class="break-words mt-0.5 whitespace-pre-wrap">{{ t.implNotes }}</p></details>
              <details v-if="t.review" :open="t.state === 'Review' || t.state === 'Done' || t.review.toLowerCase().startsWith('approve') || t.review.toLowerCase().startsWith('send-back')" class="mt-1 text-[11px] rounded-lg px-1.5 py-0.5 border" :class="t.review.toLowerCase().startsWith('send-back') ? 'bg-red-50 border-red-200 text-red-800 dark:bg-red-950/50 dark:border-red-800 dark:text-red-200' : 'bg-emerald-50 border-emerald-200 text-emerald-800 dark:bg-emerald-950/50 dark:border-emerald-800 dark:text-emerald-200'"><summary class="cursor-pointer break-words whitespace-normal font-medium">{{ t.review.toLowerCase().startsWith('send-back') ? 'Review: send-back' : t.review.toLowerCase().startsWith('approve') ? 'Review: approve' : 'Review' }} · {{ truncate(t.review, 40) }}</summary><p class="break-words mt-1 whitespace-pre-wrap">{{ t.review }}</p></details>
              <div v-if="t.done" class="mt-1 text-[11px] rounded bg-green-50 border border-green-200 text-green-800 px-1.5 py-0.5 dark:bg-green-950/50 dark:border-green-800 dark:text-green-200">Done: {{ t.done }}</div>
              <button v-if="t.synced" type="button" @click="openSpecs()" title="View synced specs file" aria-label="View synced specs file" class="mt-1 inline-flex items-center gap-1 rounded-lg bg-emerald-50 border border-emerald-200 px-1.5 py-0 min-h-[32px] text-[11px] font-medium text-emerald-700 hover:bg-emerald-100 dark:bg-emerald-950/50 dark:border-emerald-800 dark:text-emerald-300 dark:hover:bg-emerald-900 transition-colors focus-visible:outline-2 focus-visible:outline-emerald-500">
                <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" class="w-3 h-3" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M4 10.5l4 4 8-9"/></svg>
                View specs.md
              </button>
              <details v-if="t.questions && t.questions.length" :open="openCount(t) > 0" class="mt-1 text-[11px] rounded-lg px-1.5 py-0.5 border bg-amber-50 border-amber-300 text-amber-900 dark:bg-amber-950/50 dark:border-amber-700 dark:text-amber-200"><summary class="cursor-pointer truncate font-medium">Questions: {{ openCount(t) }} open{{ openCount(t) === 1 ? '' : 's' }} · {{ truncate(firstOpen(t), 30) }}</summary>
                <ul class="mt-1 space-y-1">
                  <li v-for="q in t.questions" :key="q.id" class="break-words">
                    <span class="font-medium">{{ q.id }}:</span> {{ q.text }}
                    <span v-if="q.options && q.options.length" class="opacity-80">({{ q.options.join(' / ') }})</span>
                    <span v-if="q.answered" class="block text-green-700 dark:text-green-300">→ {{ q.answer }}</span>
                  </li>
                </ul>
                <button @click="selected = t" class="mt-1 text-amber-800 underline min-h-[44px] dark:text-amber-300">Answer in preview</button>
              </details>
              <div v-if="t.last || t.pickedUpAt" class="mt-1 text-[11px] text-slate-500 truncate dark:text-slate-400"><span v-if="t.last">Last: {{ t.last }} · {{ t.autoRounds }}/12</span><span v-if="t.last && t.pickedUpAt"> · </span><span v-if="t.pickedUpAt">Picked up {{ ago(t.pickedUpAt) }}</span></div>
              <div class="mt-2 flex flex-wrap gap-1.5">
                <button @click="selected = t" class="border border-slate-300 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center text-slate-500 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500" title="Preview" :aria-label="'Preview ' + t.id">
                  <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" class="w-4 h-4"><path d="M2 10s3-5.5 8-5.5S18 10 18 10s-3 5.5-8 5.5S2 10 2 10Z"/><circle cx="10" cy="10" r="2.2"/></svg>
                </button>
                <button v-if="local && t.state === 'Done'" @click="openRerun(t)" class="border border-indigo-300 text-indigo-700 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center hover:bg-indigo-50 dark:border-indigo-700 dark:text-indigo-300 dark:hover:bg-indigo-950 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500" title="Re-run from Planned" :aria-label="'Re-run ' + t.id + ' from Planned'">
                  <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M16.5 10a6.5 6.5 0 1 1-1.9-4.6M16.5 2.5v3.5h-3.5"/></svg>
                </button>
                <button v-if="local && t.state === 'Done'" @click="openSync(t)" class="border border-emerald-300 text-emerald-700 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center hover:bg-emerald-50 dark:border-emerald-700 dark:text-emerald-300 dark:hover:bg-emerald-950 transition-colors focus-visible:outline-2 focus-visible:outline-emerald-500" title="Sync specs & archive" :aria-label="'Sync specs and archive ' + t.id">
                  <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" class="w-4 h-4"><path stroke-linecap="round" stroke-linejoin="round" d="M4 4v4h4M16 16v-4h-4"/><path stroke-linecap="round" d="M16 8a6 6 0 0 0-10.2-2.2L4 8m0 4a6 6 0 0 0 10.2 2.2L16 12"/></svg>
                </button>
                <button v-if="local && t.state === 'Done'" @click="openArchive(t)" class="border border-amber-300 text-amber-700 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center hover:bg-amber-50 dark:border-amber-700 dark:text-amber-300 dark:hover:bg-amber-950 transition-colors focus-visible:outline-2 focus-visible:outline-amber-500" title="Archive ticket" :aria-label="'Archive ' + t.id">
                  <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" class="w-4 h-4" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M3 5.5h14v2H3zM5 7.5V16h10V7.5M8 10h4"/></svg>
                </button>
                <button v-if="local && t.state !== 'Done'" @click="openDelete(t)" class="border border-red-300 text-red-600 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center hover:bg-red-50 active:bg-red-100 transition-colors dark:border-red-700 dark:text-red-400 dark:hover:bg-red-950 focus-visible:outline-2 focus-visible:outline-red-500" title="Delete ticket" :aria-label="'Delete ' + t.id">
                  <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" class="w-3.5 h-3.5" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M3 5.5h14M8 5V3.5h4V5M6 5.5l.8 10a1 1 0 0 0 1 .9h4.4a1 1 0 0 0 1-.9l.8-10M8.5 9v5M11.5 9v5"/></svg>
                </button>
                <button v-if="local && !t.trigger && nextAgent(t)" @click="onRun(t, nextAgent(t))" :disabled="isBlocked(t)" :title="isBlocked(t) ? 'Blocked by ' + blockersText(t) : ''" class="flex-1 border border-indigo-300 text-indigo-700 rounded-lg px-2 min-h-[32px] text-xs font-medium hover:bg-indigo-50 active:bg-indigo-100 transition-colors dark:border-indigo-700 dark:text-indigo-300 dark:hover:bg-indigo-950 dark:active:bg-indigo-900 focus-visible:outline-2 focus-visible:outline-indigo-500 disabled:opacity-60">{{ isBlocked(t) ? 'Blocked' : 'Queue to ' + shortAgent(nextAgent(t)) }}</button>
                <button v-else-if="isProcessing(t)" class="flex-1 bg-indigo-50 border border-indigo-200 text-indigo-700 rounded-lg px-2 min-h-[32px] text-xs dark:bg-indigo-950 dark:border-indigo-800 dark:text-indigo-300">● Processing...</button>
                <button v-else-if="t.trigger" class="flex-1 bg-slate-100 border border-slate-300 text-slate-600 rounded-lg px-2 min-h-[32px] text-xs dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300">Queued...</button>
                <button v-if="local && t.trigger" @click="onCancel(t)" class="border border-amber-300 text-amber-700 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] text-xs inline-flex items-center justify-center hover:bg-amber-50 dark:border-amber-700 dark:text-amber-400 dark:hover:bg-amber-950 transition-colors focus-visible:outline-2 focus-visible:outline-amber-500" title="Cancel" :aria-label="'Cancel ' + t.id">
                  <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-3.5 h-3.5"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
                </button>
              </div>
            </article>
          </div>
        </section>
      </div>
    </main>

    <TaskModal v-if="selected" :task="selected" :project="props.projectSlug" :readonly="!local" :blocked="isBlocked(selected)" @close="selected = null" @run="onRun" @cancel="onCancel" @delete="onDelete" @rerun="openRerun" @sync="openSync" @archive="openArchive" />

    <div v-if="showModels" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-4 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Choose model">
        <div class="flex justify-between items-center mb-3 gap-2">
          <h2 class="text-lg font-semibold">Choose model</h2>
          <button @click="showModels = false" aria-label="Close model picker" title="Close model picker" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <div class="relative mb-2">
          <input id="model-search" v-model="modelQuery" placeholder="Search models..." aria-label="Search models" class="w-full border border-slate-300 rounded-lg p-2 pr-11 text-sm bg-white dark:bg-slate-800 dark:border-slate-700 min-h-[44px] focus-visible:outline-2 focus-visible:outline-indigo-500" />
          <button v-if="modelQuery" @click="clearModelSearch" aria-label="Clear model search" title="Clear model search" type="button" class="absolute right-1.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-800 min-h-[32px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <ul class="max-h-[50vh] overflow-y-auto space-y-1" role="listbox" aria-label="Models">
          <li v-for="m in filteredModels" :key="m" class="flex items-stretch gap-1">
            <button @click="pickModel(m)" role="option" :aria-selected="m === selectedModel" class="flex-1 min-w-0 text-left px-3 py-2 rounded-lg text-sm min-h-[44px] truncate transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500" :class="m === selectedModel ? 'bg-indigo-50 text-indigo-700 font-medium dark:bg-indigo-950 dark:text-indigo-300' : 'hover:bg-slate-100 dark:hover:bg-slate-800'">{{ m }}</button>
            <button @click="toggleFavorite(m)" :aria-label="(favoriteModels.includes(m) ? 'Unfavorite ' : 'Favorite ') + m" :aria-pressed="favoriteModels.includes(m)" :title="(favoriteModels.includes(m) ? 'Unfavorite ' : 'Favorite ') + m" class="shrink-0 min-h-[44px] min-w-[44px] px-1.5 py-0 rounded inline-flex items-center justify-center focus-visible:outline-2 focus-visible:outline-indigo-500" :class="favoriteModels.includes(m) ? 'text-amber-500 dark:text-amber-400' : 'text-slate-500 hover:text-amber-500 dark:text-slate-400 dark:hover:text-amber-400'">
              <svg viewBox="0 0 20 20" :fill="favoriteModels.includes(m) ? 'currentColor' : 'none'" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linejoin="round" d="M10 2.5l2.3 4.9 5.2.7-3.8 3.7.9 5.2L10 14.6 5.4 17l.9-5.2L2.5 8.1l5.2-.7z"/></svg>
            </button>
          </li>
        </ul>
        <p v-if="!filteredModels.length" class="text-xs text-slate-500 text-center py-4 dark:text-slate-400">No models match.</p>
      </div>
    </div>

    <div v-if="showSearch" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" @click.self="closeSearch">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-4xl p-4 sm:p-6 dark:bg-slate-900 dark:border dark:border-slate-700 flex flex-col max-h-[90vh]" role="dialog" aria-modal="true" aria-label="Search tickets">
        <div class="flex justify-between items-center mb-3 gap-2 shrink-0">
          <h2 class="text-lg font-semibold">Search tickets</h2>
          <button @click="closeSearch" aria-label="Close search" title="Close search" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <div class="relative mb-3 shrink-0">
          <input id="search-input" v-model="searchQuery" @input="onSearchInput" placeholder="Search by id, title, goal, notes..." aria-label="Search tickets" class="w-full border border-slate-300 rounded-lg p-2 pr-11 text-sm bg-white dark:bg-slate-800 dark:border-slate-700 min-h-[44px] focus-visible:outline-2 focus-visible:outline-indigo-500" />
          <button v-if="searchQuery" @click="clearSearch" aria-label="Clear search" title="Clear search" class="absolute right-1.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-800 min-h-[32px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <div class="overflow-y-auto max-h-[70vh] space-y-2 pr-1 min-h-0">
          <p v-if="!searchQuery.trim()" class="text-sm text-slate-500 text-center py-6 dark:text-slate-400">Type to search this project's tickets.</p>
          <p v-else-if="searching" class="text-sm text-slate-500 text-center py-6 dark:text-slate-400">Searching...</p>
          <p v-else-if="!searchResults.length" class="text-sm text-slate-500 text-center py-6 dark:text-slate-400">No results for "{{ searchQuery.trim() }}".</p>
          <button v-for="r in searchResults" :key="r.id" @click="selectSearchResult(r)" class="w-full text-left border border-slate-200 rounded-xl px-3 py-2 bg-white hover:bg-slate-50 dark:bg-slate-800 dark:border-slate-700 dark:hover:bg-slate-700 transition-colors min-h-[44px] focus-visible:outline-2 focus-visible:outline-indigo-500">
            <div class="flex items-center gap-2 min-w-0">
              <span class="text-[11px] font-mono text-slate-500 dark:text-slate-400 shrink-0">{{ r.id }}</span>
              <span class="text-[11px] rounded-full px-2 py-0.5 bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-200 shrink-0">{{ r.state }}</span>
              <span class="text-sm font-medium truncate min-w-0">{{ r.title }}</span>
            </div>
            <p v-if="r.goal" class="text-xs text-slate-500 mt-1 truncate dark:text-slate-400">{{ r.goal }}</p>
          </button>
        </div>
      </div>
    </div>

    <div v-if="showArchive && archiveTarget" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" @click.self="closeArchive">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Archive ticket">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Archive ticket</h2>
          <button @click="closeArchive" aria-label="Close archive dialog" title="Close archive dialog" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <p class="text-sm text-slate-700 dark:text-slate-200">Archive <span class="font-semibold">{{ archiveTarget.id }} — {{ archiveTarget.title }}</span>?</p>
        <p class="text-xs text-slate-500 mt-2 dark:text-slate-400">Archive this Done ticket? It will be hidden from the board.</p>
        <div class="mt-4 flex gap-2 flex-col sm:flex-row">
          <button @click="closeArchive" class="w-full sm:w-auto border border-slate-300 rounded-lg px-3 py-2 text-sm min-h-[44px] hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">Cancel</button>
          <button @click="doArchive" :disabled="archiving" class="w-full sm:flex-1 bg-amber-600 text-white px-3 py-2 rounded-lg text-sm font-medium min-h-[44px] shadow-sm hover:bg-amber-500 active:bg-amber-700 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-500">{{ archiving ? 'Archiving...' : 'Archive ticket' }}</button>
        </div>
        <p v-if="archiveError" class="text-xs text-red-600 mt-2 dark:text-red-400">{{ archiveError }}</p>
      </div>
    </div>

    <div v-if="showRerun && rerunTarget" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" @click.self="closeRerun">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Re-run ticket">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Re-run ticket</h2>
          <button @click="closeRerun" aria-label="Close re-run dialog" title="Close re-run dialog" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <p class="text-sm text-slate-700 dark:text-slate-200">Re-run <span class="font-semibold">{{ rerunTarget.id }} — {{ rerunTarget.title }}</span>?</p>
        <p class="text-xs text-slate-500 mt-2 dark:text-slate-400">This will move it back to Planned and queue the challenger.</p>
        <div class="mt-4 flex gap-2 flex-col sm:flex-row">
          <button @click="closeRerun" class="w-full sm:w-auto border border-slate-300 rounded-lg px-3 py-2 text-sm min-h-[44px] hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">Cancel</button>
          <button @click="doRerun" :disabled="rerunning" class="w-full sm:flex-1 bg-indigo-600 text-white px-3 py-2 rounded-lg text-sm font-medium min-h-[44px] shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">{{ rerunning ? 'Re-running...' : 'Re-run from Planned' }}</button>
        </div>
        <p v-if="rerunError" class="text-xs text-red-600 mt-2 dark:text-red-400">{{ rerunError }}</p>
      </div>
    </div>

    <div v-if="showDelete && deleteTarget" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" @click.self="closeDelete">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Delete ticket">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Delete ticket</h2>
          <button @click="closeDelete" aria-label="Close delete dialog" title="Close delete dialog" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <p class="text-sm text-slate-700 dark:text-slate-200">Delete <span class="font-semibold">{{ deleteTarget.id }} — {{ deleteTarget.title }}</span>? This cannot be undone.</p>
        <div class="mt-4 flex gap-2 flex-col sm:flex-row">
          <button @click="closeDelete" class="w-full sm:w-auto border border-slate-300 rounded-lg px-3 py-2 text-sm min-h-[44px] hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">Cancel</button>
          <button @click="doDelete" :disabled="deleting" class="w-full sm:flex-1 bg-red-600 text-white px-3 py-2 rounded-lg text-sm font-medium min-h-[44px] shadow-sm hover:bg-red-500 active:bg-red-700 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-500">{{ deleting ? 'Deleting...' : 'Delete ticket' }}</button>
        </div>
        <p v-if="deleteError" class="text-xs text-red-600 mt-2 dark:text-red-400">{{ deleteError }}</p>
      </div>
    </div>

    <div v-if="showArchived" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" @click.self="showArchived = false">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-lg max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Archived tickets">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Archived tickets</h2>
          <button @click="showArchived = false" aria-label="Close archived tickets" title="Close archived tickets" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <p class="text-xs text-slate-500 mb-3 dark:text-slate-400">Done tickets hidden from the board. Synced tickets auto-delete after {{ retentionDays }} days. Deleting removes the file only; the count stays.</p>
        <div class="max-h-[70vh] overflow-y-auto space-y-2">
          <p v-if="!archivedList.length" class="text-sm text-slate-500 dark:text-slate-400">No archived tickets.</p>
          <article v-for="t in archivedList" :key="t.id" class="border border-slate-200 rounded-xl p-3 bg-slate-50 dark:bg-slate-800 dark:border-slate-700">
            <div class="text-xs text-slate-500 dark:text-slate-400">{{ t.id }}</div>
            <h3 class="font-semibold text-sm break-words">{{ t.title }}</h3>
            <p v-if="t.goal" class="text-xs text-slate-600 mt-1 break-words dark:text-slate-300">{{ t.goal }}</p>
            <div class="mt-1 flex flex-wrap items-center gap-1.5">
              <span class="text-[11px] text-amber-700 dark:text-amber-300">Archived</span>
              <button v-if="t.synced && !t.fileDeleted" type="button" @click="openSpecs()" title="View synced specs file" aria-label="View synced specs file" class="inline-flex items-center gap-1 rounded-lg bg-emerald-50 border border-emerald-200 px-1.5 py-0 min-h-[32px] text-[11px] font-medium text-emerald-700 hover:bg-emerald-100 dark:bg-emerald-950/50 dark:border-emerald-800 dark:text-emerald-300 dark:hover:bg-emerald-900 transition-colors focus-visible:outline-2 focus-visible:outline-emerald-500">>
                <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" class="w-3 h-3" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M4 10.5l4 4 8-9"/></svg>
                View specs.md
              </button>
              <span v-else-if="t.synced && t.fileDeleted" class="inline-flex items-center rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[11px] font-medium text-emerald-700 dark:bg-emerald-950/50 dark:border-emerald-800 dark:text-emerald-300">Synced</span>
              <span v-if="t.fileDeleted" class="inline-flex items-center rounded-full bg-slate-200 border border-slate-300 px-2 py-0.5 text-[11px] font-medium text-slate-600 dark:bg-slate-700 dark:border-slate-600 dark:text-slate-200">File deleted</span>
              <span v-if="t.synced && !t.fileDeleted && autoDeleteOn(t)" class="text-[11px] text-slate-500 dark:text-slate-400">Auto-deletes {{ autoDeleteOn(t) }}</span>
              <span v-else-if="!t.synced && !t.fileDeleted" class="inline-flex items-center rounded-full bg-slate-100 border border-slate-200 px-2 py-0.5 text-[11px] font-medium text-slate-600 dark:bg-slate-700 dark:border-slate-600 dark:text-slate-200">Archive only</span>
            </div>
            <div v-if="!t.synced && !t.fileDeleted && local" class="mt-2 flex gap-2 flex-col sm:flex-row">
              <button @click="syncArchived(t)" class="flex-1 border border-emerald-300 text-emerald-700 rounded-lg px-2 min-h-[44px] text-xs font-medium hover:bg-emerald-50 dark:border-emerald-700 dark:text-emerald-300 dark:hover:bg-emerald-950 transition-colors focus-visible:outline-2 focus-visible:outline-emerald-500">Sync to specs.md</button>
              <button @click="deleteArchived(t)" class="flex-1 border border-red-300 text-red-600 rounded-lg px-2 min-h-[44px] text-xs font-medium hover:bg-red-50 dark:border-red-700 dark:text-red-400 dark:hover:bg-red-950 transition-colors focus-visible:outline-2 focus-visible:outline-red-500">Delete file</button>
            </div>
          </article>
        </div>
      </div>
    </div>

    <div v-if="showSpecs" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" @click.self="closeSpecs">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-4xl max-h-[90vh] flex flex-col p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Specs file content">
        <div class="flex justify-between items-center mb-4 gap-2 shrink-0">
          <div class="min-w-0">
            <h2 class="text-lg font-semibold">Specs file</h2>
            <p class="text-xs text-slate-500 truncate dark:text-slate-400">{{ specsPath }}</p>
          </div>
          <button @click="closeSpecs" aria-label="Close specs dialog" title="Close specs dialog" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <div class="flex-1 min-h-0 overflow-y-auto rounded-lg border border-slate-200 bg-slate-50 dark:border-slate-700 dark:bg-slate-950">
          <p v-if="specsLoading" class="p-4 text-sm text-slate-500 dark:text-slate-400">Loading...</p>
          <p v-else-if="specsError" class="p-4 text-sm text-red-600 dark:text-red-400">{{ specsError }}</p>
          <p v-else-if="!specsContent" class="p-4 text-sm text-slate-500 dark:text-slate-400">No specs.md yet.</p>
          <pre v-else class="p-4 text-xs text-slate-800 whitespace-pre-wrap break-words font-mono dark:text-slate-200">{{ specsContent }}</pre>
        </div>
      </div>
    </div>

    <div v-if="showSync && syncTask" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Sync specs and archive">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Sync specs & archive</h2>
          <button @click="closeSync" aria-label="Close sync dialog" title="Close sync dialog" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <p class="text-sm text-slate-700 dark:text-slate-200">Sync <span class="font-semibold">{{ syncTask.id }} — {{ syncTask.title }}</span> to this project's <code class="text-xs">specs.md</code>. This will archive the ticket.</p>
        <p class="mt-3"><span class="inline-flex items-center gap-1.5 rounded-full bg-indigo-100 px-3 py-1 text-xs font-medium text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300" :title="props.projectSlug">{{ projectName || props.projectSlug }}</span></p>
        <p class="text-[11px] text-slate-500 mt-2 dark:text-slate-400">Upserts the ticket section in specs.md and marks the ticket archived.</p>
        <div class="mt-4 flex gap-2 flex-col sm:flex-row">
          <button @click="closeSync" class="w-full sm:w-auto border border-slate-300 rounded-lg px-3 py-2 text-sm min-h-[44px] hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">Cancel</button>
          <button @click="doSync" :disabled="syncing" class="w-full sm:flex-1 bg-emerald-600 text-white px-3 py-2 rounded-lg text-sm font-medium min-h-[44px] shadow-sm hover:bg-emerald-500 active:bg-emerald-700 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-500">{{ syncing ? 'Syncing...' : 'Sync & archive' }}</button>
        </div>
        <p v-if="syncError" class="text-xs text-red-600 mt-2 dark:text-red-400">{{ syncError }}</p>
      </div>
    </div>

    <div v-if="showLegend" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Board legend">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Board legend</h2>
          <button @click="showLegend = false" aria-label="Close legend" title="Close legend" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <div class="max-h-[70vh] overflow-y-auto pr-1 text-sm text-slate-700 dark:text-slate-200 space-y-4">
          <div>
            <p class="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">Columns (left to right, no skipping)</p>
            <ul class="space-y-1">
              <li class="flex items-center gap-2"><span class="inline-block w-2.5 h-2.5 rounded-full bg-slate-300 dark:bg-slate-600 shrink-0"></span><span><span class="font-medium">Backlog</span> — captured goal.</span></li>
              <li class="flex items-center gap-2"><span class="inline-block w-2.5 h-2.5 rounded-full bg-amber-300 dark:bg-amber-500 shrink-0"></span><span><span class="font-medium">Planned</span> — plan written.</span></li>
              <li class="flex items-center gap-2"><span class="inline-block w-2.5 h-2.5 rounded-full bg-violet-300 dark:bg-violet-500 shrink-0"></span><span><span class="font-medium">Challenged</span> — challenger verdict.</span></li>
              <li class="flex items-center gap-2"><span class="inline-block w-2.5 h-2.5 rounded-full bg-indigo-400 dark:bg-indigo-500 shrink-0"></span><span><span class="font-medium">In Progress</span> — editor implementing.</span></li>
              <li class="flex items-center gap-2"><span class="inline-block w-2.5 h-2.5 rounded-full bg-sky-300 dark:bg-sky-500 shrink-0"></span><span><span class="font-medium">Review</span> — reviewer checking.</span></li>
              <li class="flex items-center gap-2"><span class="inline-block w-2.5 h-2.5 rounded-full bg-emerald-400 dark:bg-emerald-500 shrink-0"></span><span><span class="font-medium">Done</span> — approved.</span></li>
            </ul>
          </div>
          <div>
            <p class="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">Card states</p>
            <ul class="space-y-1">
              <li class="flex items-center gap-2"><span class="inline-block w-8 h-3 rounded ring-2 ring-indigo-400 border border-indigo-400 bg-white dark:bg-slate-900 shrink-0"></span><span><span class="font-medium">Processing</span> — agent is working (pulsing bar).</span></li>
              <li class="flex items-center gap-2"><span class="inline-block w-8 h-3 rounded ring-2 ring-amber-400 border border-amber-400 bg-white dark:bg-slate-900 shrink-0"></span><span><span class="font-medium">Pending</span> — waiting on an answer or trigger.</span></li>
              <li class="flex items-center gap-2"><span class="inline-block w-8 h-3 rounded bg-emerald-50 border border-emerald-200 dark:bg-emerald-950/50 dark:border-emerald-800 shrink-0"></span><span><span class="font-medium">Synced</span> — specs.md updated.</span></li>
            </ul>
          </div>
          <div>
            <p class="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">Card actions</p>
            <ul class="space-y-1">
              <li><span class="font-medium">Queue / Cancel request</span> — start or cancel the next agent run.</li>
              <li><span class="font-medium">Preview</span> — open the task card.</li>
              <li><span class="font-medium">Edit / Steer</span> — update task details or give direction.</li>
              <li><span class="font-medium">Sync specs &amp; archive</span> — upsert specs.md and archive the ticket.</li>
              <li><span class="font-medium">Archive</span> / <span class="font-medium">Delete</span> — remove from board (with confirmation).</li>
              <li><span class="font-medium">Re-run</span> — re-queue a Done ticket.</li>
            </ul>
          </div>
          <div>
            <p class="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">Agent status</p>
            <ul class="space-y-1">
              <li class="flex items-center gap-2"><span class="inline-block w-2.5 h-2.5 rounded-full bg-slate-400 shrink-0"></span><span><span class="font-medium">Idle</span> — no active task.</span></li>
              <li class="flex items-center gap-2"><span class="inline-block w-2.5 h-2.5 rounded-full bg-indigo-500 animate-pulse shrink-0"></span><span><span class="font-medium">Working</span> — active task.</span></li>
            </ul>
          </div>
          <div>
            <p class="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400 mb-1">Keyboard</p>
            <ul class="space-y-1">
              <li><kbd class="px-1.5 py-0.5 rounded border border-slate-300 bg-slate-100 text-[11px] font-mono dark:border-slate-700 dark:bg-slate-800">Esc</kbd> — close any modal.</li>
              <li><kbd class="px-1.5 py-0.5 rounded border border-slate-300 bg-slate-100 text-[11px] font-mono dark:border-slate-700 dark:bg-slate-800">Ctrl/Cmd + K</kbd> — open search.</li>
            </ul>
          </div>
        </div>
      </div>
    </div>

    <div v-if="showSettings" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" @click.self="showSettings = false">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-labelledby="settings-modal-title">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 id="settings-modal-title" class="text-lg font-semibold">Settings</h2>
          <button @click="showSettings = false" aria-label="Close settings" title="Close settings" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[44px] rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4" aria-hidden="true"><path stroke-linecap="round" d="M5 5l10 10M15 5 5 15"/></svg>
          </button>
        </div>
        <div class="space-y-2">
          <label for="toast-dismiss-duration" class="block text-sm font-medium text-slate-700 dark:text-slate-200">Toaster dismiss duration</label>
          <select id="toast-dismiss-duration" v-model.number="toastDismissMs" @change="onToastDurationChange()" class="w-full min-h-[44px] border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white text-slate-900 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <option v-for="ms in TOAST_DISMISS_OPTIONS" :key="ms" :value="ms">{{ ms / 1000 }}s</option>
          </select>
          <p class="text-xs text-slate-500 dark:text-slate-400">Applies to new notifications.</p>
          <button type="button" @click="testToaster()" class="w-full min-h-[44px] border border-slate-300 rounded-lg px-3 py-2 text-sm font-medium text-slate-700 bg-white hover:bg-slate-100 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-700 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">Test toaster</button>
        </div>
        <div class="space-y-2 pt-2 border-t border-slate-200 dark:border-slate-700">
          <label for="retention-days" class="block text-sm font-medium text-slate-700 dark:text-slate-200">Auto-delete synced tickets after (days)</label>
          <input id="retention-days" v-model.number="retentionDays" type="number" min="0" step="1" class="w-full min-h-[44px] border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white text-slate-900 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500" />
          <p class="text-xs text-slate-500 dark:text-slate-400">Synced archived tickets older than this are deleted by the prune sweep (every 30s). 0 disables. Default 90.</p>
          <p v-if="retentionError" class="text-xs text-red-600 dark:text-red-400">{{ retentionError }}</p>
          <button @click="saveRetention" :disabled="savingRetention" class="w-full sm:w-auto bg-indigo-600 text-white px-3 py-2 rounded-lg text-sm font-medium min-h-[44px] shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">{{ savingRetention ? 'Saving...' : 'Save retention' }}</button>
        </div>
        <div class="space-y-2 pt-2 border-t border-slate-200 dark:border-slate-700">
          <label for="ticket-prefix" class="block text-sm font-medium text-slate-700 dark:text-slate-200">Ticket prefix</label>
          <input id="ticket-prefix" v-model="ticketPrefix" type="text" maxlength="16" placeholder="T" class="w-full min-h-[44px] border border-slate-300 rounded-lg px-3 py-2 text-sm uppercase bg-white text-slate-900 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500" />
          <p class="text-xs text-slate-500 dark:text-slate-400">Used for new ticket IDs (e.g. BUG-000001). Existing tickets keep their IDs. 1-16 chars, starts with a letter. Default T.</p>
          <p v-if="ticketPrefixError" class="text-xs text-red-600 dark:text-red-400">{{ ticketPrefixError }}</p>
          <button @click="saveTicketPrefix" :disabled="savingPrefix" class="w-full sm:w-auto bg-indigo-600 text-white px-3 py-2 rounded-lg text-sm font-medium min-h-[44px] shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">{{ savingPrefix ? 'Saving...' : 'Save prefix' }}</button>
        </div>
      </div>
    </div>

    <div v-if="showAdd" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700">
        <div class="flex justify-between items-center mb-4">
          <h2 class="text-lg font-semibold">Add task</h2>
          <button @click="showAdd = false" aria-label="Close add dialog" title="Close add dialog" class="text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <label class="block text-xs font-medium mb-1" for="add-title">Title (optional)</label>
        <input id="add-title" v-model="newTitle" placeholder="Title (auto-filled by planner if empty)" class="w-full border border-slate-300 rounded-lg p-2 text-sm mb-2 bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500" />
        <label class="block text-xs font-medium mb-1" for="add-goal">Goal</label>
        <textarea id="add-goal" v-model="newGoal" rows="2" placeholder="Goal (one sentence)" class="w-full border border-slate-300 rounded-lg p-2 text-sm mb-2 bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500"></textarea>
        <label class="block text-xs font-medium mb-1" for="add-blocked">Blocked by (optional)</label>
        <div class="relative mb-2">
          <div class="flex flex-wrap items-center gap-1.5 border border-slate-300 rounded-lg p-1.5 min-h-[44px] bg-white dark:bg-slate-800 dark:border-slate-700 focus-within:outline-2 focus-within:outline-indigo-500" @click="focusBlocked">
            <span v-for="id in blockedPicked" :key="id" class="inline-flex items-center gap-1 rounded-full bg-indigo-50 border border-indigo-200 text-indigo-800 pl-2.5 pr-1 py-0.5 text-xs font-medium dark:bg-indigo-950 dark:border-indigo-800 dark:text-indigo-200">
              {{ id }}
              <button type="button" @mousedown.prevent="removeBlocked(id)" :aria-label="'Remove ' + id" :title="'Remove ' + id" class="tap-compact inline-flex items-center justify-center w-5 h-5 rounded-full hover:bg-indigo-200 dark:hover:bg-indigo-800 focus-visible:outline-2 focus-visible:outline-indigo-500">
                <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" class="w-3 h-3"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
              </button>
            </span>
            <input id="add-blocked" ref="blockedInput" v-model="blockedQuery" @focus="blockedOpen = true" @blur="blockedOpen = false" @keydown.down.prevent="blockedIndex = Math.min(blockedIndex + 1, blockedSuggestions.length - 1)" @keydown.up.prevent="blockedIndex = Math.max(blockedIndex - 1, 0)" @keydown.enter.prevent="commitBlocked()" @keydown.backspace="blockedQuery === '' && removeLastBlocked()" @keydown.escape="blockedOpen = false" :placeholder="blockedPicked.length ? '' : 'Type to search tickets…'" role="combobox" aria-expanded="true" aria-autocomplete="list" aria-controls="blocked-suggest" autocomplete="off" class="flex-1 min-w-[120px] bg-transparent p-1 text-sm focus:outline-none" />
          </div>
          <ul v-if="blockedOpen && blockedSuggestions.length" id="blocked-suggest" role="listbox" aria-label="Matching tickets" class="absolute z-10 inset-x-0 top-full mt-1 max-h-[40vh] overflow-y-auto bg-white border border-slate-200 rounded-xl shadow-lg dark:bg-slate-800 dark:border-slate-700">
            <li v-for="(s, i) in blockedSuggestions" :key="s.id" role="option" :aria-selected="i === blockedIndex">
              <button type="button" tabindex="-1" @mousedown.prevent="pickBlocked(s)" class="w-full min-w-0 text-left px-3 py-2 min-h-[44px] hover:bg-indigo-50 dark:hover:bg-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500" :class="i === blockedIndex ? 'bg-indigo-50 dark:bg-slate-700' : ''">
                <span class="text-xs font-mono font-medium">{{ s.id }}</span>
                <span class="block text-xs text-slate-500 truncate dark:text-slate-400">{{ s.state }} · {{ truncate(s.title || s.goal || '', 50) }}</span>
              </button>
            </li>
          </ul>
        </div>
        <label class="block text-xs font-medium mb-1" for="add-ac">Acceptance criteria</label>
        <textarea id="add-ac" v-model="newAc" rows="3" placeholder="Acceptance criteria (one per line)" class="w-full border border-slate-300 rounded-lg p-2 text-sm mb-3 bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500"></textarea>
        <button @click="createTask" :disabled="(!newTitle.trim() && !newGoal.trim()) || creating" class="w-full bg-indigo-600 text-white px-3 py-2 rounded-lg text-sm font-medium min-h-[44px] shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">Create in Backlog</button>
        <p v-if="addError" class="text-xs text-red-600 mt-2 dark:text-red-400">{{ addError }}</p>
      </div>
    </div>

    <ToastStack :toasts="toasts" @activate="openToastTicket" @dismiss="dismissToast" />
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted, onUnmounted, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import TaskModal from "../components/TaskModal.vue";
import ToastStack from "../components/ToastStack.vue";
import { useToasts, createSeenTracker, saveSettings, TOAST_DISMISS_OPTIONS } from "../composables/useToasts";
import { acText, acDone as acIsDone } from "../lib/ac";

const props = defineProps({ projectSlug: { type: String, default: "" } });
const route = useRoute();
const router = useRouter();
let deepLinkHandled = false;

const columns = [
  { name: "Backlog", header: "bg-slate-100 border-slate-300 dark:bg-slate-800 dark:border-slate-700" },
  { name: "Planned", header: "bg-blue-50 border-blue-300 dark:bg-blue-950 dark:border-blue-800" },
  { name: "Challenged", header: "bg-amber-50 border-amber-300 dark:bg-amber-950 dark:border-amber-800" },
  { name: "In Progress", header: "bg-indigo-50 border-indigo-300 dark:bg-indigo-950 dark:border-indigo-800" },
  { name: "Review", header: "bg-violet-50 border-violet-300 dark:bg-violet-950 dark:border-violet-800" },
  { name: "Done", header: "bg-green-50 border-green-300 dark:bg-green-950 dark:border-green-800" },
];
const NEXT_AGENT = { Backlog: "kanban-planner", Planned: "kanban-challenger", Challenged: "kanban-editor", "In Progress": "kanban-editor", Review: "kanban-reviewer" };

const tasks = ref([]);
const agents = ref([]);
const agentsCollapsed = ref(false);
const loading = ref(true);
const selected = ref(null);
const expanded = ref({});
const projectName = ref(props.projectSlug || "multi-agent-kanban-style-test");
const local = ref(true);
const unknown = ref(false);
const boardTitle = () => {
  const name = (projectName.value || "").trim();
  return !unknown.value && name ? name + " — Kanban Monitor" : "Kanban Monitor";
};
watch([projectName, unknown], () => { document.title = boardTitle(); }, { immediate: true });
const models = ref([]);
const selectedModel = ref("");
const favoriteModels = ref([]);
const showAdd = ref(false);
const showModels = ref(false);
const modelQuery = ref("");
const showSearch = ref(false);
const searchKey = () => "kanban-search:" + (props.projectSlug || "");
function loadSearchQuery() { try { return localStorage.getItem(searchKey()) || ""; } catch { return ""; } }
const searchQuery = ref(loadSearchQuery());
const searchResults = ref([]);
const searching = ref(false);
let searchReqId = 0;
let searchTimer = null;
const showLegend = ref(false);
const showSettings = ref(false);
const showSync = ref(false);
const syncTask = ref(null);
const syncProject = ref("");
const projects = ref([]);
const syncing = ref(false);
const syncError = ref("");
const showArchive = ref(false);
const archiveTarget = ref(null);
const archiving = ref(false);
const showSpecs = ref(false);
const specsLoading = ref(false);
const specsError = ref("");
const specsContent = ref("");
const specsPath = ref("specs.md");
const archiveError = ref("");
const showRerun = ref(false);
const rerunTarget = ref(null);
const rerunning = ref(false);
const rerunError = ref("");
const showDelete = ref(false);
const deleteTarget = ref(null);
const deleting = ref(false);
const deleteError = ref("");
const showArchived = ref(false);
const archivedTasks = ref([]);
const deletedArchivedCount = ref(0);
const deletedArchived = ref([]);
const archivedList = computed(() => [
  ...archivedTasks.value,
  ...deletedArchived.value
    .filter((r) => r && r.id && !archivedTasks.value.some((t) => t.id === r.id))
    .map((r) => ({ id: r.id, title: r.title || r.id, goal: r.goal || "",
                   synced: !!r.synced, fileDeleted: true })),
]);
const archivedTotal = computed(() => archivedList.value.length);
const newTitle = ref(""), newGoal = ref(""), newAc = ref(""), newBlockedBy = ref("");
const creating = ref(false), addError = ref("");
const blockedOpen = ref(false);
const blockedIndex = ref(0);
const blockedPicked = ref([]);
const blockedQuery = ref("");
const blockedInput = ref(null);
function focusBlocked() { blockedInput.value && blockedInput.value.focus(); }
const blockedSuggestions = computed(() => {
  const q = (blockedQuery.value || "").trim().toLowerCase();
  const picked = new Set(blockedPicked.value.map((s) => String(s).toUpperCase()));
  const matches = tasks.value.filter((t) => !picked.has((t.id || "").toUpperCase()))
    .filter((t) => !q || (t.id || "").toLowerCase().includes(q) || ((t.title || "") + " " + (t.goal || "")).toLowerCase().includes(q));
  matches.sort((a, b) => ((b.state !== "Done") - (a.state !== "Done")) || String(a.id).localeCompare(String(b.id)));
  return matches.slice(0, 6);
});
function pickBlocked(s) {
  const id = typeof s === "string" ? s : s.id;
  if (!id || blockedPicked.value.includes(id)) { blockedQuery.value = ""; return; }
  blockedPicked.value.push(id);
  blockedQuery.value = "";
  blockedOpen.value = true;
  focusBlocked();
}
function commitBlocked() {
  const s = blockedSuggestions.value[blockedIndex.value];
  if (s) return pickBlocked(s);
  const raw = (blockedQuery.value || "").trim().toUpperCase().replace(/,$/, "");
  if (/^[A-Z][A-Z0-9]*-\d+$/.test(raw) && !blockedPicked.value.includes(raw)) blockedPicked.value.push(raw);
  blockedQuery.value = "";
}
function removeBlocked(id) { blockedPicked.value = blockedPicked.value.filter((x) => x !== id); focusBlocked(); }
function removeLastBlocked() { blockedPicked.value.pop(); }
watch(blockedQuery, () => { blockedIndex.value = 0; });
const loadError = ref("");
const { toasts, toastDismissMs, pushToast, dismissToast, unlockNotifyOnGesture } = useToasts();
const seenTracker = createSeenTracker();
const retentionDays = ref(90);
const retentionError = ref("");
const savingRetention = ref(false);
const ticketPrefix = ref("T");
const ticketPrefixError = ref("");
const savingPrefix = ref(false);
const clock = ref("");
const nowMs = ref(Date.now());
const SWEEP_SECONDS = 5;
const sweepLastRunMs = ref(null);
const pickupIn = computed(() => {
  if (sweepLastRunMs.value != null) {
    const elapsed = (nowMs.value - sweepLastRunMs.value) / 1000;
    if (elapsed >= 0) return Math.max(1, SWEEP_SECONDS - Math.floor(elapsed % SWEEP_SECONDS));
  }
  return SWEEP_SECONDS - (Math.floor(nowMs.value / 1000) % SWEEP_SECONDS);
});
const theme = ref("system");
let pollTimer = null, clockTimer = null;
let cleanupNotifyUnlock;
let mq = null;
let ro = null;

function tasksByState(s) { return tasks.value.filter((t) => t.state === s); }
function hasPending(s) { return tasksByState(s).some((t) => t.pending); }
function openCount(t) { return (t.questions || []).filter((q) => !q.answered).length; }
function firstOpen(t) { const q = (t.questions || []).find((q) => !q.answered); return q ? q.text : ""; }
function nextAgent(t) { return t.trigger ? "" : NEXT_AGENT[t.state] || ""; }
function shortAgent(a) { return a.replace("kanban-", ""); }
function shortModel(m) { return (m || "").length > 28 ? (m || "").slice(0, 28) + "…" : m; }
function truncate(s, n) { return s && s.length > n ? s.slice(0, n) + "…" : s || ""; }
function isBlocked(t) {
  const ids = t?.blockedBy || [];
  if (!ids.length) return false;
  return ids.some((id) => {
    const b = tasks.value.find((x) => x.id === id);
    return !b || b.state !== "Done";
  });
}
function blockersText(t) { return (t?.blockedBy || []).join(", "); }
function isProcessing(t) { return agents.value.some((a) => a.task === t.id); }
function visibleAcs(t) { return expanded.value[t.id] ? t.ac : (t.ac || []).slice(0, 2); }
function acDone(t) { return (t.ac || []).filter(acIsDone).length; }
const filteredModels = computed(() => {
  const q = modelQuery.value.trim().toLowerCase();
  const list = q ? models.value.filter((m) => m.toLowerCase().includes(q)) : models.value.slice();
  return list.sort((a, b) => (favoriteModels.value.includes(b) ? 1 : 0) - (favoriteModels.value.includes(a) ? 1 : 0));
});
function openModels() { modelQuery.value = ""; showModels.value = true; nextTick(() => { const el = document.getElementById("model-search"); if (el) el.focus(); }); }
function clearModelSearch() { modelQuery.value = ""; nextTick(() => { const el = document.getElementById("model-search"); if (el) el.focus(); }); }
function openSearch() { showSearch.value = true; searchQuery.value = loadSearchQuery(); searchResults.value = []; searching.value = false; if (searchQuery.value.trim()) runSearch(searchQuery.value.trim()); nextTick(() => { const el = document.getElementById("search-input"); if (el) el.focus(); }); }
function closeSearch() { showSearch.value = false; if (searchTimer) { clearTimeout(searchTimer); searchTimer = null; } }
function clearSearch() { searchQuery.value = ""; searchResults.value = []; searching.value = false; if (searchTimer) { clearTimeout(searchTimer); searchTimer = null; } try { localStorage.removeItem(searchKey()); } catch { /* private mode */ } nextTick(() => { const el = document.getElementById("search-input"); if (el) el.focus(); }); }
function onSearchInput() {
  try { localStorage.setItem(searchKey(), searchQuery.value); } catch { /* private mode */ }
  if (searchTimer) clearTimeout(searchTimer);
  const q = searchQuery.value.trim();
  if (!q) { searchResults.value = []; searching.value = false; return; }
  searching.value = true;
  searchTimer = setTimeout(() => runSearch(q), 250);
}
async function runSearch(q) {
  const id = ++searchReqId;
  searching.value = true;
  try {
    const res = await fetch("/api/tasks/search?project=" + encodeURIComponent(props.projectSlug || "") + "&q=" + encodeURIComponent(q));
    const body = await res.json().catch(() => ({}));
    if (id !== searchReqId) return;
    searchResults.value = Array.isArray(body.results) ? body.results : [];
  } catch {
    if (id !== searchReqId) return;
    searchResults.value = [];
  } finally {
    if (id === searchReqId) searching.value = false;
  }
}
function selectSearchResult(r) {
  const full = tasks.value.find((t) => t.id === r.id) || archivedTasks.value.find((t) => t.id === r.id) || { id: r.id, title: r.title, state: r.state, goal: r.goal };
  closeSearch();
  selected.value = full;
}
async function pickModel(m) { selectedModel.value = m; showModels.value = false; await saveModel(); }
async function toggleFavorite(m) {
  const i = favoriteModels.value.indexOf(m);
  if (i === -1) favoriteModels.value.push(m);
  else favoriteModels.value.splice(i, 1);
  await saveFavoriteModels();
}
function pushSettingsToast(message) {
  pushToast({ id: "settings-" + Date.now(), title: message }, projectName.value || "Settings", { kind: "done", label: "Settings" });
}
function onToastDurationChange() {
  saveSettings({ toastDismissMs: toastDismissMs.value });
  pushSettingsToast("Toaster duration saved");
}
function testToaster() {
  pushToast({ id: "toaster-test", title: "Sample notification" }, projectName.value || "Settings", { kind: "done", label: "Test" });
}
function openToastTicket(toast) {
  const found = tasks.value.find((t) => t.id === toast.taskId) || archivedTasks.value.find((t) => t.id === toast.taskId);
  if (found) selected.value = found;
}
function taskState(id) { return (tasks.value.find((t) => t.id === id) || {}).state || ""; }
function autoDeleteOn(t) {
  if (!t.synced || !(retentionDays.value > 0)) return "";
  const raw = t.doneAt || t.updatedAt || "";
  const ts = Date.parse(raw);
  if (isNaN(ts)) return "after " + retentionDays.value + " days";
  const d = new Date(ts + retentionDays.value * 86400000);
  return "on " + d.toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" });
}
function syncArchived(t) { showArchived.value = false; openSync(t); }
async function deleteArchived(t) {
  if (!confirm("Delete " + t.id + " — " + (t.title || "") + "? The MD file will be removed.")) return;
  await fetch("/api/tasks/" + encodeURIComponent(t.id) + pj(), { method: "DELETE" });
  selected.value = null;
  await load();
}
async function saveRetention() {
  savingRetention.value = true; retentionError.value = "";
  try {
    const res = await fetch("/api/settings" + pj(), { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ syncedRetentionDays: retentionDays.value }) });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) { retentionError.value = body.error || "save failed"; return; }
    retentionDays.value = body.syncedRetentionDays;
    pushSettingsToast("Retention saved");
  } finally { savingRetention.value = false; }
}
async function saveTicketPrefix() {
  savingPrefix.value = true; ticketPrefixError.value = "";
  try {
    const res = await fetch("/api/settings" + pj(), { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ticketPrefix: ticketPrefix.value }) });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) { ticketPrefixError.value = body.error || "save failed"; return; }
    ticketPrefix.value = body.ticketPrefix;
    pushSettingsToast("Ticket prefix saved");
  } finally { savingPrefix.value = false; }
}
function lastByAgent(id) {
  const map = { "kanban-planner": "planner", "kanban-challenger": "challenger", "kanban-editor": "editor", "kanban-reviewer": "reviewer" };
  const tag = map[id];
  const found = [...tasks.value].reverse().find((t) => (t.last || "").includes(tag));
  return found ? found.id + " timed out" : "";
}
function ago(iso) {
  const mins = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  if (mins < 1) return "just now";
  if (mins < 60) return mins + "m ago";
  const h = Math.floor(mins / 60);
  return h < 48 ? h + "h ago" : Math.floor(h / 24) + "d ago";
}
function agentInitial(id) {
  return { "kanban-planner": "P", "kanban-challenger": "P", "kanban-editor": "E", "kanban-reviewer": "R" }[id] || "?";
}
function agentBadge(id) {
  return {
    "kanban-planner": "bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300",
    "kanban-challenger": "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300",
    "kanban-editor": "bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300",
    "kanban-reviewer": "bg-violet-100 text-violet-800 dark:bg-violet-950 dark:text-violet-300",
  }[id] || "bg-slate-100 dark:bg-slate-800";
}
const COOKIE = "color-scheme";
function readCookie() {
  const m = document.cookie.match(/(?:^|; )color-scheme=(light|dark)(?:;|$)/);
  return m ? m[1] : null;
}
function writeCookie(v) {
  document.cookie = COOKIE + "=" + v + "; Path=/; Max-Age=31536000; SameSite=Lax";
}
function clearCookie() {
  document.cookie = COOKIE + "=; Path=/; Max-Age=0; SameSite=Lax";
}
function applyTheme(t) {
  theme.value = t;
  const meta = document.querySelector('meta[name="color-scheme"]');
  const dark = t === "dark" || (t === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
  if (t === "system") clearCookie();
  else writeCookie(t);
  if (meta) meta.content = t === "system" ? "light dark" : t;
  document.documentElement.classList.toggle("dark", dark);
}
function cycleTheme() {
  applyTheme(theme.value === "system" ? "light" : theme.value === "light" ? "dark" : "system");
}
function syncSystemTheme() {
  if (theme.value === "system") document.documentElement.classList.toggle("dark", mq ? mq.matches : false);
}

function fetchWithTimeout(url, opts = {}, ms = 8000) {
  const c = new AbortController();
  const t = setTimeout(() => c.abort(), ms);
  return fetch(url, { ...opts, signal: c.signal }).finally(() => clearTimeout(t));
}
let hiddenRetry = null
function onVis() { if (!document.hidden && loadError.value) load() }
async function load() {
  if (document.hidden) {
    if (loading.value && !hiddenRetry) hiddenRetry = setTimeout(() => { hiddenRetry = null; if (!document.hidden) load() }, 800)
    return
  }
  const deadline = setTimeout(() => { if (loading.value) { loadError.value = loadError.value || "Request timed out"; loading.value = false } }, 10000)
  try {
    const [m, p, s, st] = await Promise.all([
      fetchWithTimeout("/api/models").then((r) => r.json()).catch(() => null),
      fetchWithTimeout("/projects.json", { cache: "no-store" }).then((r) => r.json()).catch(() => null),
      fetchWithTimeout("/api/sweep-status", { cache: "no-store" }).then((r) => r.json()).catch(() => null),
      fetchWithTimeout("/api/settings" + pj(), { cache: "no-store" }).then((r) => r.json()).catch(() => null),
    ]);
    if (st && typeof st.syncedRetentionDays === "number") retentionDays.value = st.syncedRetentionDays;
    if (st && typeof st.ticketPrefix === "string") ticketPrefix.value = st.ticketPrefix;
    if (st && typeof st.deletedArchivedCount === "number") deletedArchivedCount.value = st.deletedArchivedCount;
    if (st && Array.isArray(st.deletedArchived)) deletedArchived.value = st.deletedArchived;
    if (m) models.value = m.defaults || [];
    selectedModel.value = (st && st.selectedModel) || (m && m.selected) || "";
    if (st && Array.isArray(st.favoriteModels)) favoriteModels.value = st.favoriteModels;
    if (s && s.lastRun) { const t = Date.parse(s.lastRun); if (!isNaN(t)) sweepLastRunMs.value = t; }
    if (p && p.projects) {
      projects.value = p.projects;
      const entry = p.projects.find((e) => e.id === props.projectSlug);
      if (entry) {
        unknown.value = false;
        projectName.value = entry.name || entry.id;
        if (!syncProject.value) syncProject.value = entry.id;
      } else {
        unknown.value = true;
        tasks.value = [];
      }
    }
  } catch { /* meta is best-effort; board fetch below still reports */ }
  try {
    const pb = await fetchWithTimeout("/api/projects/" + encodeURIComponent(props.projectSlug) + "/board", { cache: "no-store" }).then(async (r) => { if (!r.ok) { const b = await r.json().catch(() => null); throw new Error((b && b.error) || ("board " + r.status)); } return r.json(); });
    const b = pb.board || {};
    local.value = !!pb.local;
    if (!Array.isArray(b.tasks)) throw new Error("bad board payload");
    const allTasks = b.tasks;
    const nextTasks = allTasks.filter((t) => !t.archived);
    archivedTasks.value = allTasks.filter((t) => t.archived && t.state === "Done");
    for (const ev of seenTracker.update(nextTasks)) pushToast(ev.task, projectName.value, { kind: ev.kind, label: ev.label });
    tasks.value = nextTasks;
    // One-shot deep link from the projects page (?task=<id>): select the ticket
    // once it is actually loaded, then clear the param. Unknown/archived ids are
    // absent from nextTasks, so they are ignored with no error.
    if (!deepLinkHandled && route.query.task && nextTasks.length) {
      const wanted = nextTasks.find((t) => t.id === String(route.query.task));
      if (wanted) {
        deepLinkHandled = true;
        selected.value = wanted;
        const query = { ...route.query };
        delete query.task;
        router.replace({ query });
      }
    }
    agents.value = b.agents || [];
    loadError.value = "";
  } catch (e) {
    loadError.value = String((e && e.message) || e).includes("abort") ? "Request timed out — server not responding" : String((e && e.message) || e);
  } finally { clearTimeout(deadline); loading.value = false; setStickyTop(); }
}
async function saveModel() {
  await fetch("/api/models" + pj(), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ selected: selectedModel.value }) });
}
async function saveFavoriteModels() {
  await fetchWithTimeout("/api/settings" + pj(), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ favoriteModels: favoriteModels.value }) });
}
function pj() { return "?project=" + encodeURIComponent(props.projectSlug); }
async function onRun(task, agent) {
  await fetch("/api/tasks/" + encodeURIComponent(task.id) + "/trigger" + pj(), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ agent }) });
  selected.value = null;
  await load();
}
async function onCancel(task) {
  await fetch("/api/tasks/" + encodeURIComponent(task.id) + "/trigger" + pj(), { method: "DELETE" });
  selected.value = null;
  await load();
}
async function onDelete(id) {
  selected.value = null;
  await load();
}
function openSync(t) {
  syncTask.value = t;
  syncError.value = "";
  syncProject.value = props.projectSlug;
  showSync.value = true;
}
function closeSync() { showSync.value = false; syncTask.value = null; syncError.value = ""; }

async function openSpecs() {
  showSpecs.value = true;
  specsLoading.value = true;
  specsError.value = "";
  specsContent.value = "";
  specsPath.value = "specs.md";
  try {
    const r = await fetchWithTimeout("/api/projects/" + encodeURIComponent(props.projectSlug) + "/specs", { cache: "no-store" });
    const b = await r.json().catch(() => null);
    if (!r.ok) throw new Error((b && b.error) || ("specs " + r.status));
    specsPath.value = b.path || "specs.md";
    specsContent.value = b.exists ? (b.content || "") : "";
  } catch (e) {
    specsError.value = e.message || "Could not load specs.";
  } finally {
    specsLoading.value = false;
  }
}
function closeSpecs() { showSpecs.value = false; specsLoading.value = false; specsError.value = ""; }
function openArchive(t) { archiveTarget.value = t; archiveError.value = ""; showArchive.value = true; }
function closeArchive() { showArchive.value = false; archiveTarget.value = null; archiveError.value = ""; archiving.value = false; }
function openRerun(t) { rerunTarget.value = t; rerunError.value = ""; showRerun.value = true; }
function closeRerun() { showRerun.value = false; rerunTarget.value = null; rerunError.value = ""; rerunning.value = false; }
function openDelete(t) { deleteTarget.value = t; deleteError.value = ""; showDelete.value = true; }
function closeDelete() { showDelete.value = false; deleteTarget.value = null; deleteError.value = ""; deleting.value = false; }
async function doDelete() {
  if (!deleteTarget.value) return;
  deleting.value = true; deleteError.value = "";
  try {
    const res = await fetch("/api/tasks/" + encodeURIComponent(deleteTarget.value.id) + pj(), { method: "DELETE" });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) { deleteError.value = body.error || "delete failed"; return; }
    closeDelete();
    selected.value = null;
    await load();
  } finally { deleting.value = false; }
}
async function doArchive() {
  if (!archiveTarget.value) return;
  archiving.value = true; archiveError.value = "";
  try {
    const res = await fetch("/api/tasks/" + encodeURIComponent(archiveTarget.value.id) + "/archive" + pj(), { method: "POST" });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) { archiveError.value = body.error || "archive failed"; return; }
    closeArchive();
    selected.value = null;
    await load();
  } finally { archiving.value = false; }
}
async function doRerun() {
  if (!rerunTarget.value) return;
  rerunning.value = true; rerunError.value = "";
  try {
    const res = await fetch("/api/tasks/" + encodeURIComponent(rerunTarget.value.id) + "/restart" + pj(), { method: "POST" });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) { rerunError.value = body.error || "re-run failed"; return; }
    closeRerun();
    selected.value = null;
    await load();
  } finally { rerunning.value = false; }
}
async function doSync() {
  if (!syncTask.value) return;
  syncing.value = true; syncError.value = "";
  try {
    const res = await fetch("/api/tasks/" + encodeURIComponent(syncTask.value.id) + "/sync" + pj(), {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ project: props.projectSlug })
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) { syncError.value = body.error || "sync failed"; return; }
    closeSync();
    selected.value = null;
    await load();
  } finally { syncing.value = false; }
}
async function createTask() {
  creating.value = true; addError.value = "";
  try {
    const res = await fetch("/api/tasks" + pj(), { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: newTitle.value.trim(), goal: newGoal.value.trim(), ac: newAc.value.split("\n").map((s) => s.trim()).filter(Boolean), blockedBy: blockedPicked.value.join(", ") }) });
    const body = await res.json();
    if (!res.ok) { addError.value = body.error || "create failed"; return; }
    showAdd.value = false; newTitle.value = ""; newGoal.value = ""; newAc.value = ""; newBlockedBy.value = ""; blockedPicked.value = []; blockedQuery.value = "";
    await load();
  } finally { creating.value = false; }
}
function tickClock() {
  nowMs.value = Date.now();
  clock.value = new Date().toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", second: "2-digit" });
}
function onKey(e) {
  if (e.key === "Escape") { selected.value = null; showAdd.value = false; showModels.value = false; showSearch.value = false; closeSearch(); closeSync(); closeArchive(); closeDelete(); closeSpecs(); showArchived.value = false; showLegend.value = false; showSettings.value = false; }
}
function setStickyTop() {
  const root = document.documentElement;
  const hdr = document.getElementById("site-header");
  const agents = document.getElementById("agents-bar");
  const h = hdr ? hdr.offsetHeight : 57;
  root.style.setProperty("--sticky-top", h + "px");
  root.style.setProperty("--cols-top", (h + (agents ? agents.offsetHeight : 61)) + "px");
}
onMounted(() => {
  const stored = readCookie();
  applyTheme(stored === "dark" || stored === "light" ? stored : "system");
  mq = window.matchMedia("(prefers-color-scheme: dark)");
  if (mq.addEventListener) mq.addEventListener("change", syncSystemTheme);
  setStickyTop(); window.addEventListener("resize", setStickyTop);
  if (window.ResizeObserver) {
    ro = new ResizeObserver(setStickyTop);
    const hdr = document.getElementById("site-header");
    const agents = document.getElementById("agents-bar");
    if (hdr) ro.observe(hdr);
    if (agents) ro.observe(agents);
  }
  cleanupNotifyUnlock = unlockNotifyOnGesture();
  load(); tickClock(); pollTimer = setInterval(load, 5000); clockTimer = setInterval(tickClock, 1000); window.addEventListener("keydown", onKey); document.addEventListener("visibilitychange", onVis);
});
onUnmounted(() => { clearInterval(pollTimer); clearInterval(clockTimer); window.removeEventListener("keydown", onKey); document.removeEventListener("visibilitychange", onVis); window.removeEventListener("resize", setStickyTop); if (hiddenRetry) clearTimeout(hiddenRetry); if (ro) ro.disconnect(); if (mq && mq.removeEventListener) mq.removeEventListener("change", syncSystemTheme); if (searchTimer) clearTimeout(searchTimer); if (cleanupNotifyUnlock) cleanupNotifyUnlock(); });
</script>
