<template>
  <div class="min-h-screen bg-slate-100 text-slate-900 antialiased dark:bg-slate-950 dark:text-slate-100">
    <header id="site-header" class="sticky top-0 z-40 border-b border-slate-200/80 bg-white/80 backdrop-blur-md dark:border-slate-800 dark:bg-slate-900/80">
      <div class="px-4 py-2 flex items-center gap-3 flex-wrap">
        <div class="flex items-center gap-2 min-w-0">
          <span class="w-8 h-8 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white font-bold flex items-center justify-center shadow-sm">K</span>
          <div class="min-w-0">
            <h1 class="font-bold leading-tight truncate">Multi-Agent Kanban Monitor</h1>
            <router-link to="/" class="text-xs text-slate-500 dark:text-slate-400 truncate hover:underline focus-visible:outline-2 focus-visible:outline-indigo-500">← Projects · {{ projectName }}</router-link>
          </div>
        </div>
        <div class="ml-auto flex items-center gap-2 text-sm flex-wrap">
          <span class="text-slate-500 tabular-nums dark:text-slate-400">{{ clock }}</span>
          <span class="flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400"><span class="w-2 h-2 rounded-full bg-emerald-500 inline-block motion-safe:animate-pulse"></span>live</span>
          <button @click="openModels" class="border border-slate-300 rounded-lg px-2 py-1 text-xs min-h-[44px] max-w-[220px] truncate bg-white hover:bg-slate-100 dark:bg-slate-900 dark:border-slate-700 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500" :title="selectedModel || 'Choose model'">Model: {{ shortModel(selectedModel) || '…' }}</button>
          <button @click="cycleTheme" :aria-label="'Theme: ' + theme + ' (click to change)'" :title="'Theme: ' + theme" class="border border-slate-300 rounded-lg min-h-[44px] min-w-[44px] inline-flex items-center justify-center text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg v-if="theme === 'dark'" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" class="w-4 h-4"><path stroke-linecap="round" d="M10 2v1.5M10 16.5V18M2 10h1.5M16.5 10H18M4.3 4.3l1 1M14.7 14.7l1 1M4.3 15.7l1-1M14.7 5.3l1-1"/><circle cx="10" cy="10" r="3.2"/></svg>
            <svg v-else-if="theme === 'light'" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" class="w-4 h-4"><path stroke-linejoin="round" d="M15.5 13.5A6.5 6.5 0 0 1 6.5 4.5a6.5 6.5 0 1 0 9 9Z"/></svg>
            <svg v-else viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" class="w-4 h-4"><rect x="2.5" y="4" width="15" height="10" rx="1.5"/><path stroke-linecap="round" d="M7.5 17h5"/></svg>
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
      </div>
      <p class="text-xs text-slate-400 mt-0.5 dark:text-slate-500" title="Sweeper ticks every 5s (LaunchAgent)">Next pickup sweep in <span role="timer" aria-label="Next pickup sweep countdown" class="font-semibold tabular-nums text-slate-600 dark:text-slate-300">{{ pickupIn }}s</span> · every 5s.</p>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2 mt-2">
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
      <div v-if="loading" class="text-slate-500 text-sm dark:text-slate-400">Loading...</div>
      <div v-else-if="!unknown" class="grid grid-cols-1 md:grid-cols-3 xl:grid-cols-6 gap-2 items-start">
        <section v-for="col in columns" :key="col.name" class="rounded-xl border border-slate-200 bg-white min-w-0 shadow-sm dark:bg-slate-900 dark:border-slate-800">
          <header class="sticky top-[var(--cols-top,118px)] z-20 rounded-t-[10px] shadow-[0_1px_2px_rgba(0,0,0,0.08)] px-3 py-2 min-h-[42px] font-semibold text-sm flex items-center border-b-2" :class="col.header">
            {{ col.name }}
            <span v-if="hasPending(col.name)" title="Waiting for user answers" aria-label="Waiting for user answers" class="ml-1 inline-flex items-center justify-center w-4 h-4 rounded-full bg-amber-400 text-white text-[11px] font-bold leading-none">?</span>
            <button v-if="col.name === 'Done'" @click="showArchived = true" class="ml-auto mr-1 border border-slate-300 rounded-lg px-1.5 py-0 min-h-[24px] min-w-[32px] inline-flex items-center justify-center gap-1 text-slate-500 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500" title="Show archived tickets" aria-label="Show archived tickets">
              <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" class="w-4 h-4" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M3 5.5h14v2H3zM5 7.5V16h10V7.5M8 10h4"/></svg>
              <span v-if="archivedTasks.length" class="text-[11px] font-semibold tabular-nums">{{ archivedTasks.length }}</span>
            </button>
            <span :class="col.name === 'Done' ? '' : 'ml-auto'" class="text-xs bg-slate-100 rounded-full px-2 dark:bg-slate-800 dark:text-slate-300">{{ tasksByState(col.name).length }}</span>
          </header>
          <div class="p-2 space-y-2">
            <p v-if="!tasksByState(col.name).length" class="text-xs text-slate-400 text-center py-4 dark:text-slate-500">empty</p>
            <article v-for="t in tasksByState(col.name)" :key="t.id" class="border border-slate-200 rounded-xl p-2 text-sm bg-white shadow-sm min-w-0 transition-shadow hover:shadow-md dark:bg-slate-900 dark:border-slate-700" :class="[isProcessing(t) ? 'ring-2 ring-indigo-400 border-indigo-400 dark:ring-indigo-500 dark:border-indigo-500' : '', t.pending ? 'ring-2 ring-amber-400 border-amber-400 dark:ring-amber-500 dark:border-amber-500' : '']">
              <div v-if="isProcessing(t)" aria-hidden="true" class="h-1 -mx-2 -mt-2 mb-2 rounded-t-xl overflow-hidden bg-indigo-100 dark:bg-indigo-950"><div class="h-full w-1/4 rounded-full bg-indigo-500 motion-safe:animate-sweep dark:bg-indigo-400"></div></div>
              <div class="text-xs text-slate-500 dark:text-slate-400">{{ t.id }}</div>
              <h3 class="font-bold leading-snug break-words">{{ t.title }}</h3>
              <p v-if="t.goal" class="text-xs text-slate-600 mt-0.5 break-words dark:text-slate-300">{{ t.goal }}</p>
              <div v-if="t.model" class="mt-1.5 text-[11px] font-mono bg-slate-100 border border-slate-200 rounded-md px-1.5 py-0.5 truncate dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300" :title="t.model">{{ t.model }}</div>
              <div v-if="t.ownerChain" class="mt-1 text-[11px] text-slate-400 truncate dark:text-slate-500">{{ t.ownerChain }}</div>
              <ul v-if="t.ac && t.ac.length" class="mt-1 text-xs text-slate-600 space-y-0.5 dark:text-slate-300">
                <li v-for="(a, i) in visibleAcs(t)" :key="i" class="truncate">· {{ a }}</li>
                <li v-if="t.ac.length > 2 && !expanded[t.id]"><button @click="expanded[t.id] = true" class="text-indigo-600 text-[11px] min-h-[44px] min-w-[32px] px-1.5 py-0 -ml-2 rounded hover:underline dark:text-indigo-400">+ {{ t.ac.length - 2 }} more</button></li>
              </ul>
              <details v-if="t.verdict" class="mt-1 text-[11px] rounded-lg px-1.5 py-0.5 border" :class="t.verdict.startsWith('block') ? 'bg-red-50 border-red-200 text-red-800 dark:bg-red-950/50 dark:border-red-800 dark:text-red-200' : 'bg-amber-50 border-amber-200 text-amber-800 dark:bg-amber-950/50 dark:border-amber-800 dark:text-amber-200'"><summary class="cursor-pointer truncate">Challenge: {{ truncate(t.verdict, 40) }}</summary><p class="break-words mt-0.5">{{ t.verdict }}</p></details>
              <details v-if="t.implNotes" class="mt-1 text-[11px] rounded-lg px-1.5 py-0.5 border bg-slate-50 border-slate-200 text-slate-700 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300"><summary class="cursor-pointer truncate">Implementation: {{ truncate(t.implNotes, 40) }}</summary><p class="break-words mt-0.5 whitespace-pre-wrap">{{ t.implNotes }}</p></details>
              <details v-if="t.review" :open="t.state === 'Review' || t.state === 'Done' || t.review.toLowerCase().startsWith('approve') || t.review.toLowerCase().startsWith('send-back')" class="mt-1 text-[11px] rounded-lg px-1.5 py-0.5 border" :class="t.review.toLowerCase().startsWith('send-back') ? 'bg-red-50 border-red-200 text-red-800 dark:bg-red-950/50 dark:border-red-800 dark:text-red-200' : 'bg-emerald-50 border-emerald-200 text-emerald-800 dark:bg-emerald-950/50 dark:border-emerald-800 dark:text-emerald-200'"><summary class="cursor-pointer truncate font-medium">{{ t.review.toLowerCase().startsWith('send-back') ? 'Review: send-back' : t.review.toLowerCase().startsWith('approve') ? 'Review: approve' : 'Review' }} · {{ truncate(t.review, 40) }}</summary><p class="break-words mt-1 whitespace-pre-wrap">{{ t.review }}</p></details>
              <div v-if="t.done" class="mt-1 text-[11px] rounded bg-green-50 border border-green-200 text-green-800 px-1.5 py-0.5 dark:bg-green-950/50 dark:border-green-800 dark:text-green-200">Done: {{ t.done }}</div>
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
              <div class="mt-2 flex gap-1.5">
                <button @click="selected = t" class="border border-slate-300 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center text-slate-500 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500" title="Preview" :aria-label="'Preview ' + t.id">
                  <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" class="w-4 h-4"><path d="M2 10s3-5.5 8-5.5S18 10 18 10s-3 5.5-8 5.5S2 10 2 10Z"/><circle cx="10" cy="10" r="2.2"/></svg>
                </button>
                <button v-if="local && t.state === 'Done'" @click="openSync(t)" class="border border-emerald-300 text-emerald-700 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center hover:bg-emerald-50 dark:border-emerald-700 dark:text-emerald-300 dark:hover:bg-emerald-950 transition-colors focus-visible:outline-2 focus-visible:outline-emerald-500" title="Sync specs & archive" :aria-label="'Sync specs and archive ' + t.id">
                  <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" class="w-4 h-4"><path stroke-linecap="round" stroke-linejoin="round" d="M4 4v4h4M16 16v-4h-4"/><path stroke-linecap="round" d="M16 8a6 6 0 0 0-10.2-2.2L4 8m0 4a6 6 0 0 0 10.2 2.2L16 12"/></svg>
                </button>
                <button v-if="local && t.state === 'Done'" @click="openArchive(t)" class="border border-amber-300 text-amber-700 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center hover:bg-amber-50 dark:border-amber-700 dark:text-amber-300 dark:hover:bg-amber-950 transition-colors focus-visible:outline-2 focus-visible:outline-amber-500" title="Archive ticket" :aria-label="'Archive ' + t.id">
                  <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" class="w-4 h-4" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M3 5.5h14v2H3zM5 7.5V16h10V7.5M8 10h4"/></svg>
                </button>
                <button v-if="local && t.state !== 'Done'" @click="openDelete(t)" class="border border-red-300 text-red-600 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center hover:bg-red-50 active:bg-red-100 transition-colors dark:border-red-700 dark:text-red-400 dark:hover:bg-red-950 focus-visible:outline-2 focus-visible:outline-red-500" title="Delete ticket" :aria-label="'Delete ' + t.id">
                  <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-3.5 h-3.5"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
                </button>
                <button v-if="local && !t.trigger && nextAgent(t)" @click="onRun(t, nextAgent(t))" class="flex-1 border border-indigo-300 text-indigo-700 rounded-lg px-2 min-h-[32px] text-xs font-medium hover:bg-indigo-50 active:bg-indigo-100 transition-colors dark:border-indigo-700 dark:text-indigo-300 dark:hover:bg-indigo-950 dark:active:bg-indigo-900 focus-visible:outline-2 focus-visible:outline-indigo-500">Queue to {{ shortAgent(nextAgent(t)) }}</button>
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

    <TaskModal v-if="selected" :task="selected" :project="props.projectSlug" :readonly="!local" @close="selected = null" @run="onRun" @cancel="onCancel" @delete="onDelete" />

    <div v-if="showModels" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md p-4 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Choose model">
        <div class="flex justify-between items-center mb-3 gap-2">
          <h2 class="text-lg font-semibold">Choose model</h2>
          <button @click="showModels = false" aria-label="Close model picker" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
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
          <li v-for="m in filteredModels" :key="m">
            <button @click="pickModel(m)" role="option" :aria-selected="m === selectedModel" class="w-full text-left px-3 py-2 rounded-lg text-sm min-h-[44px] truncate transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500" :class="m === selectedModel ? 'bg-indigo-50 text-indigo-700 font-medium dark:bg-indigo-950 dark:text-indigo-300' : 'hover:bg-slate-100 dark:hover:bg-slate-800'">{{ m }}</button>
          </li>
        </ul>
        <p v-if="!filteredModels.length" class="text-xs text-slate-500 text-center py-4 dark:text-slate-400">No models match.</p>
      </div>
    </div>

    <div v-if="showSearch" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" @click.self="closeSearch">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-4xl p-4 sm:p-6 dark:bg-slate-900 dark:border dark:border-slate-700 flex flex-col max-h-[90vh]" role="dialog" aria-modal="true" aria-label="Search tickets">
        <div class="flex justify-between items-center mb-3 gap-2 shrink-0">
          <h2 class="text-lg font-semibold">Search tickets</h2>
          <button @click="closeSearch" aria-label="Close search" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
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
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Archive ticket">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Archive ticket</h2>
          <button @click="closeArchive" aria-label="Close archive dialog" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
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

    <div v-if="showDelete && deleteTarget" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" @click.self="closeDelete">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Delete ticket">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Delete ticket</h2>
          <button @click="closeDelete" aria-label="Close delete dialog" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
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
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-lg p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Archived tickets">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Archived tickets</h2>
          <button @click="showArchived = false" aria-label="Close archived tickets" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <p class="text-xs text-slate-500 mb-3 dark:text-slate-400">Done tickets hidden from the board. Read-only.</p>
        <div class="max-h-[70vh] overflow-y-auto space-y-2">
          <p v-if="!archivedTasks.length" class="text-sm text-slate-500 dark:text-slate-400">No archived tickets.</p>
          <article v-for="t in archivedTasks" :key="t.id" class="border border-slate-200 rounded-xl p-3 bg-slate-50 dark:bg-slate-800 dark:border-slate-700">
            <div class="text-xs text-slate-500 dark:text-slate-400">{{ t.id }}</div>
            <h3 class="font-semibold text-sm break-words">{{ t.title }}</h3>
            <p v-if="t.goal" class="text-xs text-slate-600 mt-1 break-words dark:text-slate-300">{{ t.goal }}</p>
            <div class="mt-1 flex flex-wrap items-center gap-1.5">
              <span class="text-[11px] text-amber-700 dark:text-amber-300">Archived</span>
              <span v-if="t.synced" title="This ticket is also synchronized to specs.md" class="inline-flex items-center gap-1 rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[11px] font-medium text-emerald-700 dark:bg-emerald-950/50 dark:border-emerald-800 dark:text-emerald-300">
                <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" class="w-3 h-3" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M4 10.5l4 4 8-9"/></svg>
                Synced to specs.md
              </span>
            </div>
          </article>
        </div>
      </div>
    </div>

    <div v-if="showSync && syncTask" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Sync specs and archive">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Sync specs & archive</h2>
          <button @click="closeSync" aria-label="Close sync dialog" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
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

    <div v-if="showAdd" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md p-6 dark:bg-slate-900 dark:border dark:border-slate-700">
        <div class="flex justify-between items-center mb-4">
          <h2 class="text-lg font-semibold">Add task</h2>
          <button @click="showAdd = false" aria-label="Close add dialog" class="text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <label class="block text-xs font-medium mb-1" for="add-title">Title (optional)</label>
        <input id="add-title" v-model="newTitle" placeholder="Title (auto-filled by planner if empty)" class="w-full border border-slate-300 rounded-lg p-2 text-sm mb-2 bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500" />
        <label class="block text-xs font-medium mb-1" for="add-goal">Goal</label>
        <textarea id="add-goal" v-model="newGoal" rows="2" placeholder="Goal (one sentence)" class="w-full border border-slate-300 rounded-lg p-2 text-sm mb-2 bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500"></textarea>
        <label class="block text-xs font-medium mb-1" for="add-ac">Acceptance criteria</label>
        <textarea id="add-ac" v-model="newAc" rows="3" placeholder="Acceptance criteria (one per line)" class="w-full border border-slate-300 rounded-lg p-2 text-sm mb-3 bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500"></textarea>
        <button @click="createTask" :disabled="(!newTitle.trim() && !newGoal.trim()) || creating" class="w-full bg-indigo-600 text-white px-3 py-2 rounded-lg text-sm font-medium min-h-[44px] shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">Create in Backlog</button>
        <p v-if="addError" class="text-xs text-red-600 mt-2 dark:text-red-400">{{ addError }}</p>
      </div>
    </div>

    <div class="fixed inset-x-0 bottom-0 z-50 p-2 sm:inset-x-auto sm:right-3 sm:bottom-3 sm:w-96 max-w-[calc(100vw-1rem)] mx-auto sm:mx-0 pointer-events-none" aria-live="polite" aria-relevant="additions text">
      <div class="space-y-2">
        <div v-for="toast in toasts" :key="toast.id" role="status" class="pointer-events-auto w-full bg-white border border-emerald-200 rounded-xl shadow-lg p-3 text-sm text-slate-800 dark:bg-slate-900 dark:border-emerald-800 dark:text-slate-100">
          <div class="flex items-start gap-2 min-w-0">
            <div class="min-w-0 flex-1">
              <p class="text-[11px] font-semibold uppercase tracking-wide text-emerald-700 dark:text-emerald-300">Done</p>
              <p class="text-xs text-slate-500 dark:text-slate-400 truncate" :title="toast.project">{{ toast.project }}</p>
              <p class="mt-0.5 break-words font-medium">{{ toast.taskId }} — {{ toast.title }}</p>
            </div>
            <button @click="dismissToast(toast.id)" aria-label="Dismiss notification" title="Dismiss" class="shrink-0 border border-slate-300 rounded-lg min-h-[44px] min-w-[44px] inline-flex items-center justify-center text-slate-500 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-indigo-500">
              <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4" aria-hidden="true"><path stroke-linecap="round" d="M5 5l10 10M15 5 5 15"/></svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted, onUnmounted } from "vue";
import TaskModal from "../components/TaskModal.vue";

const props = defineProps({ projectSlug: { type: String, default: "" } });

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
const loading = ref(true);
const selected = ref(null);
const expanded = ref({});
const projectName = ref(props.projectSlug || "multi-agent-kanban-style-test");
const local = ref(true);
const unknown = ref(false);
const models = ref([]);
const selectedModel = ref("");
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
const showSync = ref(false);
const syncTask = ref(null);
const syncProject = ref("");
const projects = ref([]);
const syncing = ref(false);
const syncError = ref("");
const showArchive = ref(false);
const archiveTarget = ref(null);
const archiving = ref(false);
const archiveError = ref("");
const showDelete = ref(false);
const deleteTarget = ref(null);
const deleting = ref(false);
const deleteError = ref("");
const showArchived = ref(false);
const archivedTasks = ref([]);
const newTitle = ref(""), newGoal = ref(""), newAc = ref("");
const creating = ref(false), addError = ref("");
const loadError = ref("");
const toasts = ref([]);
const seenStates = {};
let seenReady = false;
const TOAST_MS = 5000;
const TOAST_MAX = 4;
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
function isProcessing(t) { return agents.value.some((a) => a.task === t.id); }
function visibleAcs(t) { return expanded.value[t.id] ? t.ac : (t.ac || []).slice(0, 2); }
const filteredModels = computed(() => { const q = modelQuery.value.trim().toLowerCase(); return q ? models.value.filter((m) => m.toLowerCase().includes(q)) : models.value; });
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
function dismissToast(id) { toasts.value = toasts.value.filter((t) => t.id !== id); }
let notifyAudio;
function playNotify() {
  try {
    if (!notifyAudio) notifyAudio = new Audio("/notify.wav");
    notifyAudio.currentTime = 0;
    notifyAudio.play().catch(() => {});
  } catch (_) { /* blocked or unavailable */ }
}
function pushToast(task, project) {
  const toast = { id: task.id + "-" + Date.now() + "-" + Math.random().toString(16).slice(2), taskId: task.id, title: task.title || task.id, project };
  toasts.value = [...toasts.value, toast].slice(-TOAST_MAX);
  playNotify();
  setTimeout(() => { dismissToast(toast.id); }, TOAST_MS);
}
function taskState(id) { return (tasks.value.find((t) => t.id === id) || {}).state || ""; }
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
    const [m, p, s] = await Promise.all([
      fetchWithTimeout("/api/models").then((r) => r.json()).catch(() => null),
      fetchWithTimeout("/projects.json", { cache: "no-store" }).then((r) => r.json()).catch(() => null),
      fetchWithTimeout("/api/sweep-status", { cache: "no-store" }).then((r) => r.json()).catch(() => null),
    ]);
    if (m) { models.value = m.defaults || []; selectedModel.value = m.selected || ""; }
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
    if (!seenReady) {
      for (const t of nextTasks) seenStates[t.id] = t.state;
      seenReady = true;
    } else {
      for (const t of nextTasks) {
        const prev = seenStates[t.id];
        if (prev && prev !== "Done" && t.state === "Done") pushToast(t, projectName.value);
        seenStates[t.id] = t.state;
      }
    }
    tasks.value = nextTasks;
    agents.value = b.agents || [];
    loadError.value = "";
  } catch (e) {
    loadError.value = String((e && e.message) || e).includes("abort") ? "Request timed out — server not responding" : String((e && e.message) || e);
  } finally { clearTimeout(deadline); loading.value = false; setStickyTop(); }
}
async function saveModel() {
  await fetch("/api/models", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ selected: selectedModel.value }) });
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
function openArchive(t) { archiveTarget.value = t; archiveError.value = ""; showArchive.value = true; }
function closeArchive() { showArchive.value = false; archiveTarget.value = null; archiveError.value = ""; archiving.value = false; }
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
      body: JSON.stringify({ title: newTitle.value.trim(), goal: newGoal.value.trim(), ac: newAc.value.split("\n").map((s) => s.trim()).filter(Boolean) }) });
    const body = await res.json();
    if (!res.ok) { addError.value = body.error || "create failed"; return; }
    showAdd.value = false; newTitle.value = ""; newGoal.value = ""; newAc.value = "";
    await load();
  } finally { creating.value = false; }
}
function tickClock() {
  nowMs.value = Date.now();
  clock.value = new Date().toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", second: "2-digit" });
}
function onKey(e) {
  if (e.key === "Escape") { selected.value = null; showAdd.value = false; showModels.value = false; showSearch.value = false; closeSearch(); closeSync(); closeArchive(); closeDelete(); showArchived.value = false; }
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
  load(); tickClock(); pollTimer = setInterval(load, 5000); clockTimer = setInterval(tickClock, 1000); window.addEventListener("keydown", onKey); document.addEventListener("visibilitychange", onVis);
});
onUnmounted(() => { clearInterval(pollTimer); clearInterval(clockTimer); window.removeEventListener("keydown", onKey); document.removeEventListener("visibilitychange", onVis); window.removeEventListener("resize", setStickyTop); if (hiddenRetry) clearTimeout(hiddenRetry); if (ro) ro.disconnect(); if (mq && mq.removeEventListener) mq.removeEventListener("change", syncSystemTheme); if (searchTimer) clearTimeout(searchTimer); });
</script>
