<template>
  <div v-if="task" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" @click.self="$emit('close')">
    <div class="bg-white rounded-2xl shadow-xl w-full max-w-lg dark:bg-slate-900 dark:border dark:border-slate-700 flex flex-col max-h-[90vh]" role="dialog" aria-modal="true" :aria-label="'Preview ' + task.id">
      <div class="flex justify-between items-center gap-2 px-6 pt-6 pb-4 shrink-0">
        <h2 class="text-lg font-semibold truncate min-w-0">{{ task.id }} - {{ task.title }}</h2>
        <button @click="$emit('close')" aria-label="Close preview" title="Close preview" class="shrink-0 text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
        </button>
      </div>
      <div class="overflow-y-auto px-6 pb-4 grow" style="max-height:70vh">
        <div class="text-sm text-slate-600 mb-3 dark:text-slate-300">{{ task.state }} · {{ task.type || "no type" }}</div>
        <p class="text-sm mb-3 break-words"><span class="font-medium">Goal: </span><span v-if="task.goal">{{ task.goal }}</span><span v-else class="text-slate-400 italic dark:text-slate-500">missing (old card, needs backfill)</span></p>
        <div v-if="task.ownerChain" class="text-xs text-slate-500 mb-3 truncate dark:text-slate-400">Owner chain: {{ task.ownerChain }}</div>
        <div v-if="task.blockedBy && task.blockedBy.length" class="mb-3 min-w-0">
          <span v-if="blocked" class="inline-flex items-center rounded-full bg-rose-50 border border-rose-200 px-2 py-0.5 text-[11px] font-medium text-rose-700 dark:bg-rose-950/50 dark:border-rose-800 dark:text-rose-300">Blocked</span>
          <span v-else class="inline-flex items-center rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[11px] font-medium text-emerald-700 dark:bg-emerald-950/50 dark:border-emerald-800 dark:text-emerald-300">Unblocked</span>
          <div class="text-xs text-slate-500 mt-1 break-words dark:text-slate-400"><span class="font-medium text-slate-700 dark:text-slate-200">Blocked by:</span> {{ (task.blockedBy || []).join(', ') }}</div>
        </div>
        <div v-if="task.ac && task.ac.length && task.ac.length <= 4" class="mb-3">
          <h3 class="text-sm font-medium mb-1">Acceptance criteria ({{ acDone }}/{{ task.ac.length }})</h3>
          <ul class="text-sm space-y-0.5 break-words">
            <li v-for="(a, i) in task.ac" :key="i" class="flex items-start gap-1.5">
              <input type="checkbox" :checked="acIsDone(a)" disabled class="shrink-0 mt-0.5 h-3.5 w-3.5 rounded border-slate-300 dark:border-slate-600" />
              <span :class="acIsDone(a) ? 'line-through text-slate-400 dark:text-slate-500' : ''">{{ acText(a) }}</span>
            </li>
          </ul>
        </div>
        <details v-if="task.ac && task.ac.length > 4" class="mb-3 text-sm rounded-lg px-2 py-1 border border-slate-200 dark:border-slate-700">
          <summary class="cursor-pointer truncate font-medium">Acceptance criteria ({{ acDone }}/{{ task.ac.length }}) · {{ truncate(acText(task.ac[0]), 40) }}</summary>
          <ul class="space-y-0.5 break-words mt-1">
            <li v-for="(a, i) in task.ac" :key="i" class="flex items-start gap-1.5">
              <input type="checkbox" :checked="acIsDone(a)" disabled class="shrink-0 mt-0.5 h-3.5 w-3.5 rounded border-slate-300 dark:border-slate-600" />
              <span :class="acIsDone(a) ? 'line-through text-slate-400 dark:text-slate-500' : ''">{{ acText(a) }}</span>
            </li>
          </ul>
        </details>
        <details v-if="task.plan" open class="mb-3 text-sm rounded-lg px-2 py-1 border border-slate-200 dark:border-slate-700">
          <summary class="cursor-pointer font-medium break-words whitespace-normal">Plan: {{ preview(task.plan, 80) }}</summary>
          <p class="whitespace-pre-wrap break-words mt-1 text-slate-700 dark:text-slate-300">{{ task.plan }}</p>
        </details>
        <details v-if="task.verdict" open class="mb-3 text-sm rounded-lg px-2 py-1 border bg-amber-50 border-amber-200 text-amber-800 dark:bg-amber-950/50 dark:border-amber-800 dark:text-amber-200">
          <summary class="cursor-pointer font-medium break-words whitespace-normal">Challenger verdict: {{ preview(task.verdict, 70) }}</summary>
          <p class="break-words mt-1 whitespace-pre-wrap">{{ task.verdict }}</p>
        </details>
        <details v-if="task.implNotes" open class="mb-3 text-sm rounded-lg px-2 py-1 border border-slate-200 dark:border-slate-700">
          <summary class="cursor-pointer font-medium break-words whitespace-normal">Implementation notes: {{ preview(task.implNotes, 70) }}</summary>
          <p class="whitespace-pre-wrap break-words mt-1 text-slate-700 dark:text-slate-300">{{ task.implNotes }}</p>
        </details>
        <details v-if="task.review" open class="mb-3 text-sm rounded-lg px-2 py-1 bg-violet-50 border border-violet-200 text-violet-900 dark:bg-violet-950/50 dark:border-violet-800 dark:text-violet-200">
          <summary class="cursor-pointer font-medium break-words whitespace-normal">Review findings: {{ preview(task.review, 70) }}</summary>
          <p class="break-words mt-1 whitespace-pre-wrap">{{ task.review }}</p>
        </details>
        <div v-if="task.done" class="mb-3 text-sm text-green-700 dark:text-green-300">Done: {{ task.done }}</div>
        <dl class="text-xs text-slate-500 space-y-0.5 mb-3 dark:text-slate-400">
          <div v-if="task.model" class="flex gap-1"><dt class="shrink-0">Model:</dt><dd class="truncate font-mono">{{ task.model }}</dd></div>
          <div v-if="task.last" class="flex gap-1"><dt class="shrink-0">Last:</dt><dd>{{ task.last }} · {{ task.autoRounds }}/12</dd></div>
          <div v-if="task.pickedUpAt" class="flex gap-1"><dt class="shrink-0">Picked up:</dt><dd>{{ task.pickedUpAt }}<span v-if="task.pickedUpBy"> by {{ task.pickedUpBy }}</span></dd></div>
          <div v-if="task.doneAt" class="flex gap-1"><dt class="shrink-0">Done at:</dt><dd>{{ task.doneAt }}</dd></div>
          <div v-if="task.updatedAt" class="flex gap-1"><dt class="shrink-0">Updated:</dt><dd>{{ task.updatedAt }}</dd></div>
          <div v-if="task.trigger" class="flex gap-1"><dt class="shrink-0">Trigger:</dt><dd>{{ task.trigger }}</dd></div>
        </dl>
        <details v-if="task.questions && task.questions.length" :open="openQs.length > 0" class="mb-3 text-sm rounded-xl px-3 py-2 border bg-amber-50 border-amber-300 text-amber-900 dark:bg-amber-950/40 dark:border-amber-700 dark:text-amber-200">
          <summary class="cursor-pointer font-medium">Questions: {{ openQs.length }} open{{ openQs.length === 1 ? '' : 's' }}</summary>
          <ul class="mt-2 space-y-3">
            <li v-for="q in task.questions" :key="q.id" class="break-words">
              <p><span class="font-medium">{{ q.id }}:</span> {{ q.text }}</p>
              <p v-if="q.options && q.options.length" class="text-xs opacity-80 mt-0.5">Options: {{ q.options.join(' / ') }}</p>
              <p v-if="q.answered" class="text-xs mt-0.5 text-green-700 dark:text-green-300">Answered: {{ q.answer }}</p>
              <template v-else-if="!readonly">
                <div v-if="q.type === 'radio' && q.options && q.options.length" class="mt-1 flex flex-wrap gap-1.5" role="radiogroup" :aria-label="q.id + ' options'">
                  <button v-for="o in q.options" :key="o" @click="drafts[q.id] = o" :aria-pressed="drafts[q.id] === o ? 'true' : 'false'" class="border rounded-lg px-2 py-1 text-xs min-h-[44px] transition-colors focus-visible:outline-2 focus-visible:outline-amber-500" :class="drafts[q.id] === o ? 'bg-amber-500 text-white border-amber-500' : 'border-amber-300 hover:bg-amber-100 dark:border-amber-700 dark:hover:bg-amber-900'">{{ o }}</button>
                </div>
                <label class="block text-xs font-medium mt-1.5 mb-1" :for="'ans-' + task.id + '-' + q.id">{{ (q.options && q.options.length) ? 'Or type your own answer' : 'Your answer' }}</label>
                <input :id="'ans-' + task.id + '-' + q.id" v-model="drafts[q.id]" type="text" maxlength="500" class="w-full border border-amber-300 rounded-lg p-2 text-sm bg-white text-slate-900 dark:bg-slate-800 dark:border-amber-700 dark:text-slate-100 focus-visible:outline-2 focus-visible:outline-amber-500" placeholder="Type answer..." />
              </template>
            </li>
          </ul>
          <div v-if="openQs.length && !readonly" class="mt-3 flex flex-col gap-2 sm:flex-row sm:items-center">
            <button @click="sendAnswers" :disabled="sendingAns || !hasDrafts" class="bg-amber-500 text-white px-3 rounded-lg text-[13px] leading-none font-medium min-h-[44px] w-full sm:w-auto hover:bg-amber-400 active:bg-amber-600 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-500">{{ sendingAns ? 'Sending...' : 'Send answers' }}</button>
            <span v-if="ansLabel" role="status" aria-live="polite" class="text-xs">{{ ansLabel }}</span>
          </div>
        </details>
        <details v-if="canSteer && !readonly" class="mb-3 text-sm rounded-xl px-3 py-2 border border-indigo-200 bg-indigo-50/50 text-slate-800 dark:bg-indigo-950/30 dark:border-indigo-800 dark:text-slate-200">
          <summary class="cursor-pointer font-medium"><span>Steer input</span><span v-if="steerCount" class="text-[11px] bg-indigo-100 text-indigo-700 border border-indigo-200 rounded-full px-2 dark:bg-indigo-950 dark:text-indigo-300 dark:border-indigo-800">{{ steerCount }} prior</span></summary>
          <div class="mt-2">
            <ul v-if="steerCount" class="mb-2 space-y-1 max-h-[20vh] overflow-y-auto">
              <li v-for="(s, i) in steerList" :key="i" class="text-xs text-slate-600 bg-white border border-slate-200 rounded-lg px-2 py-1 break-words dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300">· {{ s }}</li>
            </ul>
            <label class="block text-xs font-medium mb-1" :for="'steer-' + task.id">Steer prompt</label>
            <textarea :id="'steer-' + task.id" v-model="steerText" rows="3" class="w-full border border-slate-300 rounded-lg p-2 text-sm bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500" placeholder="e.g. focus on AC2, keep the change minimal..."></textarea>
            <div class="mt-2 flex flex-col gap-2 sm:flex-row sm:items-center">
              <button @click="sendSteer" :disabled="sending || !steerText.trim()" class="bg-slate-800 text-white px-3 rounded-lg text-[13px] leading-none min-h-[44px] w-full sm:w-auto hover:bg-slate-700 active:bg-slate-900 transition-colors disabled:opacity-60 dark:bg-slate-100 dark:text-slate-900 dark:hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">{{ sending ? 'Sending...' : 'Send steer' }}</button>
              <span v-if="label" role="status" aria-live="polite" class="text-xs text-slate-500 dark:text-slate-400">{{ label }}</span>
            </div>
          </div>
        </details>
        <div v-if="!readonly && confirmDelete" class="border border-red-300 rounded-xl p-3 mb-3 bg-red-50 dark:bg-red-950/30 dark:border-red-800">
          <p class="text-sm font-medium text-red-700 dark:text-red-300 mb-2">Delete {{ task.id }}? This cannot be undone.</p>
          <div class="flex gap-2">
            <button @click="onDelete" :disabled="deleting" class="bg-red-600 text-white px-3 rounded-lg text-[13px] min-h-[36px] hover:bg-red-500 disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-500">{{ deleting ? 'Deleting...' : 'Confirm delete' }}</button>
            <button @click="confirmDelete = false" class="border border-slate-300 text-slate-600 rounded-lg px-3 min-h-[36px] text-[13px] dark:border-slate-700 dark:text-slate-300">Cancel</button>
          </div>
        </div>
      </div>
      <div v-if="!readonly" class="flex flex-wrap gap-2 px-6 py-4 shrink-0 border-t border-slate-100 dark:border-slate-800">
        <button v-if="task.state === 'Done'" @click="$emit('rerun', task)" class="border border-indigo-300 text-indigo-700 rounded-lg px-3 text-[13px] leading-none font-medium min-h-[36px] hover:bg-indigo-50 active:bg-indigo-100 transition-colors dark:border-indigo-700 dark:text-indigo-300 dark:hover:bg-indigo-950 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500" title="Re-run from Planned" :aria-label="'Re-run ' + task.id + ' from Planned'">Re-run</button>
        <button v-if="task.state === 'Done'" @click="$emit('sync', task)" class="border border-emerald-300 text-emerald-700 rounded-lg px-3 text-[13px] leading-none font-medium min-h-[36px] hover:bg-emerald-50 active:bg-emerald-100 transition-colors dark:border-emerald-700 dark:text-emerald-300 dark:hover:bg-emerald-950 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-500" title="Sync specs & archive" :aria-label="'Sync specs and archive ' + task.id">Sync specs &amp; archive</button>
        <button v-if="task.state === 'Done'" @click="$emit('archive', task)" class="border border-amber-300 text-amber-700 rounded-lg px-3 text-[13px] leading-none font-medium min-h-[36px] hover:bg-amber-50 active:bg-amber-100 transition-colors dark:border-amber-700 dark:text-amber-300 dark:hover:bg-amber-950 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-500" title="Archive ticket" :aria-label="'Archive ' + task.id">Archive</button>
        <button v-if="task.state !== 'Done'" @click="confirmDelete = true" class="border border-red-300 text-red-600 rounded-lg px-1.5 py-0 min-h-[32px] min-w-[32px] inline-flex items-center justify-center hover:bg-red-50 active:bg-red-100 transition-colors dark:border-red-700 dark:text-red-400 dark:hover:bg-red-950 focus-visible:outline-2 focus-visible:outline-red-500" title="Delete" :aria-label="'Delete ' + task.id">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-3.5 h-3.5"><path stroke-linecap="round" d="M6 6l8 8M14 6l-8 8"/></svg>
        </button>
        <button v-if="nextAgent" @click="$emit('run', task, nextAgent)" class="bg-indigo-600 text-white px-3 rounded-lg text-[13px] leading-none font-medium min-h-[36px] shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">Queue to {{ nextAgent }}</button>
        <button v-if="isQueued" @click="$emit('cancel', task)" class="bg-amber-500 text-white px-3 rounded-lg text-[13px] leading-none font-medium min-h-[36px] shadow-sm hover:bg-amber-400 active:bg-amber-600 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-500">Cancel</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from "vue";
import { acText, acDone as acIsDone } from "../lib/ac";
const props = defineProps({ task: Object, project: { type: String, default: "" }, readonly: { type: Boolean, default: false }, blocked: { type: Boolean, default: false } });
const emit = defineEmits(["close", "run", "cancel", "steer", "delete", "rerun", "sync", "archive"]);
const steerText = ref("");
const sending = ref(false);
const label = ref("");
const confirmDelete = ref(false);
const deleting = ref(false);
async function onDelete() {
  if (deleting.value) return;
  deleting.value = true;
  try {
    const res = await fetch("/api/tasks/" + encodeURIComponent(props.task.id) + "?project=" + encodeURIComponent(props.project || ""), { method: "DELETE" });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(body.error || ("delete failed (" + res.status + ")"));
    emit("delete", props.task.id);
    emit("close");
  } catch (e) {
    label.value = String(e.message || e);
    setTimeout(() => (label.value = ""), 3000);
    confirmDelete.value = false;
  } finally {
    deleting.value = false;
  }
}
const openQs = computed(() => (props.task?.questions || []).filter((q) => !q.answered));
const drafts = ref({});
const sendingAns = ref(false);
const ansLabel = ref("");
const hasDrafts = computed(() => openQs.value.some((q) => (drafts.value[q.id] || "").trim()));
async function sendAnswers() {
  const answers = {};
  for (const q of openQs.value) {
    const v = (drafts.value[q.id] || "").trim().replace(/\n/g, " ").slice(0, 500);
    if (v) answers[q.id] = v;
  }
  if (!Object.keys(answers).length) { ansLabel.value = "Type at least one answer"; setTimeout(() => (ansLabel.value = ""), 2500); return; }
  sendingAns.value = true;
  try {
    const res = await fetch("/api/tasks/" + encodeURIComponent(props.task.id) + "/answers?project=" + encodeURIComponent(props.project || ""), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ answers }) });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(body.error || ("answers failed (" + res.status + ")"));
    for (const qid of body.answered || []) {
      const q = (props.task.questions || []).find((x) => x.id === qid);
      if (q) { q.answered = true; q.answer = answers[qid]; }
      delete drafts.value[qid];
    }
    props.task.pending = (props.task.questions || []).some((q) => !q.answered);
    ansLabel.value = "Answers sent, planner re-queued";
    setTimeout(() => (ansLabel.value = ""), 3000);
  } catch (e) {
    ansLabel.value = String(e.message || e);
    setTimeout(() => (ansLabel.value = ""), 3000);
  } finally {
    sendingAns.value = false;
  }
}
const steerList = computed(() => {
  const h = props.task?.steerHistory;
  if (Array.isArray(h) && h.length) return h.filter(Boolean);
  return props.task?.steer ? [props.task.steer] : [];
});
const steerCount = computed(() => steerList.value.length);
const canSteer = computed(() => props.task?.state !== "Done");
const NEXT_AGENT = { Backlog: "kanban-planner", Planned: "kanban-challenger", Challenged: "kanban-editor", "In Progress": "kanban-editor", Review: "kanban-reviewer" };
const nextAgent = computed(() => (props.task?.trigger ? "" : NEXT_AGENT[props.task?.state] || ""));
const isQueued = computed(() => !!props.task?.trigger);
const acDone = computed(() => (props.task?.ac || []).filter(acIsDone).length);
function truncate(s, n) { return s && s.length > n ? s.slice(0, n) + "…" : s || ""; }
function preview(s, n) { return truncate((s || "").replace(/\s+/g, " ").trim(), n); }
async function sendSteer() {
  const prompt = steerText.value.trim();
  if (!prompt) { label.value = "Enter a steer prompt"; setTimeout(() => (label.value = ""), 2500); return; }
  sending.value = true;
  try {
    const res = await fetch("/api/tasks/" + encodeURIComponent(props.task.id) + "/steer?project=" + encodeURIComponent(props.project || ""), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ prompt }) });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(body.error || ("steer failed (" + res.status + ")"));
    const saved = (body.steer || prompt).toString();
    if (Array.isArray(props.task.steerHistory)) props.task.steerHistory.push(saved);
    else if (props.task.steer) props.task.steerHistory = [props.task.steer, saved];
    else props.task.steerHistory = [saved];
    props.task.steer = saved;
    props.task.autoRounds = 0;
    props.task.hold = "";
    props.task.trigger = body.agent || body.trigger || (body.state ? NEXT_AGENT[body.state] || "" : NEXT_AGENT[props.task.state] || "");
    if (props.task.trigger) props.task.queuedAt = new Date().toISOString();
    emit("steer", { id: props.task.id, steer: saved });
    steerText.value = "";
    label.value = body.reset ? "Reset to 0/12 and steered" : "Steer saved, queued";
    setTimeout(() => (label.value = ""), 2500);
  } catch (e) {
    label.value = String(e.message || e);
    setTimeout(() => (label.value = ""), 3000);
  } finally {
    sending.value = false;
  }
}
</script>
