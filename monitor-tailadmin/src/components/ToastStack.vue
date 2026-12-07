<template>
  <div class="fixed inset-x-0 bottom-0 z-50 p-2 sm:inset-x-auto sm:right-3 sm:bottom-3 sm:w-96 max-w-[calc(100vw-1rem)] mx-auto sm:mx-0 pointer-events-none" aria-live="polite" aria-relevant="additions text">
    <div class="space-y-2 max-h-[70vh] overflow-y-auto pointer-events-auto">
      <div v-for="toast in toasts" :key="toast.id" role="status" class="pointer-events-auto relative overflow-hidden w-full bg-white border rounded-xl shadow-lg p-3 text-sm text-slate-800 dark:bg-slate-900 dark:text-slate-100" :class="kindStyle(toast.kind).border">
        <div class="flex items-start gap-2 min-w-0">
          <button type="button" @click="$emit('activate', toast)" class="min-w-0 flex-1 text-left rounded focus-visible:outline-2 focus-visible:outline-indigo-500" :aria-label="'Open ticket ' + toast.taskId" :title="'Open ticket ' + toast.taskId">
            <p class="text-[11px] font-semibold uppercase tracking-wide" :class="kindStyle(toast.kind).label">{{ toast.label }}</p>
            <p class="text-xs text-slate-500 dark:text-slate-400 truncate" :title="toast.project">{{ toast.project }}</p>
            <p class="mt-0.5 break-words font-medium">{{ toast.taskId }} - {{ toast.title }}</p>
          </button>
          <button @click="$emit('dismiss', toast.id)" aria-label="Dismiss notification" title="Dismiss" class="shrink-0 border border-slate-300 rounded-lg min-h-[44px] min-w-[44px] inline-flex items-center justify-center text-slate-500 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-indigo-500 focus-visible:outline-offset-[-2px]">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4" aria-hidden="true"><path stroke-linecap="round" d="M5 5l10 10M15 5 5 15"/></svg>
          </button>
        </div>
        <div aria-hidden="true" class="toast-countdown pointer-events-none absolute inset-x-0 bottom-0 h-1 origin-left" :class="kindStyle(toast.kind).bar" :style="{ animationDuration: toast.duration + 'ms' }"></div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({ toasts: { type: Array, default: () => [] } });
defineEmits(["activate", "dismiss"]);

const KIND_STYLES = {
  done: { border: "border-emerald-200 dark:border-emerald-800", label: "text-emerald-700 dark:text-emerald-300", bar: "bg-emerald-500/70 dark:bg-emerald-400/70" },
  question: { border: "border-amber-200 dark:border-amber-800", label: "text-amber-700 dark:text-amber-300", bar: "bg-amber-500/70 dark:bg-amber-400/70" },
  human: { border: "border-rose-200 dark:border-rose-800", label: "text-rose-700 dark:text-rose-300", bar: "bg-rose-500/70 dark:bg-rose-400/70" },
};

function kindStyle(kind) {
  return KIND_STYLES[kind] || KIND_STYLES.done;
}
</script>

<style scoped>
.toast-countdown {
  animation-name: toast-countdown;
  animation-timing-function: linear;
  animation-fill-mode: forwards;
  transform-origin: left;
}
@keyframes toast-countdown {
  from { transform: scaleX(1); }
  to { transform: scaleX(0); }
}
@media (prefers-reduced-motion: reduce) {
  .toast-countdown {
    animation: none;
    transform: scaleX(1);
  }
}
</style>
