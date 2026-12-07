<template>
  <div class="h-full flex flex-col overflow-hidden bg-slate-100 text-slate-900 antialiased dark:bg-slate-950 dark:text-slate-100">
    <header class="shrink-0 border-b border-slate-200/80 bg-white/80 backdrop-blur-md dark:border-slate-800 dark:bg-slate-900/80">
      <div class="px-4 py-2 flex items-center gap-3 flex-wrap">
        <div class="flex items-center gap-2 min-w-0">
          <span class="w-8 h-8 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white font-bold flex items-center justify-center shadow-sm">K</span>
          <h1 class="font-bold leading-tight truncate">Projects</h1>
        </div>
        <div class="w-full sm:w-auto sm:ml-auto flex items-center gap-2">
          <button @click="showAdd = true" class="w-full sm:w-auto bg-indigo-600 text-white rounded-lg px-3 min-h-[44px] text-sm font-medium shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">Add project</button>
        </div>
      </div>
    </header>
    <div class="p-4 flex-1 min-h-0 flex flex-col gap-4 lg:grid lg:grid-cols-[minmax(0,1fr)_20rem] lg:items-stretch">
    <main class="min-w-0 flex flex-col min-h-0 flex-1">
      <p v-if="loadError" class="mb-3 shrink-0 bg-red-50 border border-red-200 text-red-800 rounded-xl px-3 py-2 text-sm dark:bg-red-950/60 dark:border-red-800 dark:text-red-200">{{ loadError }}</p>
      <p v-if="loading" class="shrink-0 text-slate-500 text-sm dark:text-slate-400">Loading...</p>
      <section v-if="!loading && projects.length" class="grid grid-cols-2 sm:grid-cols-4 gap-2 mb-3 shrink-0" aria-label="Overview">
        <div class="bg-white border border-slate-200 rounded-xl px-3 py-2 dark:bg-slate-900 dark:border-slate-700"><p class="text-[11px] text-slate-500 dark:text-slate-400">Projects</p><p class="text-lg font-bold leading-tight">{{ projects.length }}</p></div>
        <div class="bg-white border border-slate-200 rounded-xl px-3 py-2 dark:bg-slate-900 dark:border-slate-700"><p class="text-[11px] text-slate-500 dark:text-slate-400">Active tasks</p><p class="text-lg font-bold leading-tight">{{ totals.active }}</p></div>
        <div class="bg-white border border-slate-200 rounded-xl px-3 py-2 dark:bg-slate-900 dark:border-slate-700"><p class="text-[11px] text-slate-500 dark:text-slate-400">Done</p><p class="text-lg font-bold leading-tight">{{ totals.done }}</p></div>
        <div class="bg-white border border-slate-200 rounded-xl px-3 py-2 dark:bg-slate-900 dark:border-slate-700"><p class="text-[11px] text-slate-500 dark:text-slate-400">Agents busy</p><p class="text-lg font-bold leading-tight">{{ totals.busy }}</p></div>
      </section>
      <ul v-if="!loading && projects.length" class="space-y-2 overflow-y-auto min-h-0 flex-1">
        <li v-for="p in projects" :key="p.id" class="bg-white border border-slate-200 rounded-xl p-3 shadow-sm flex items-start gap-3 min-w-0 dark:bg-slate-900 dark:border-slate-700">
          <router-link :to="'/' + p.id" class="min-w-0 flex-1 rounded focus-visible:outline-2 focus-visible:outline-indigo-500">
            <span class="font-bold leading-snug break-words hover:underline">{{ p.name || p.id }}</span>
            <span class="block text-xs text-slate-500 break-words dark:text-slate-400">{{ p.description || summaries[p.id].line }}</span>
            <span class="block text-[11px] text-slate-400 font-mono truncate dark:text-slate-500">{{ p.directory }}</span>
            <span class="mt-2 flex flex-wrap items-center gap-1.5 text-[11px]">
              <span class="bg-slate-100 rounded-full px-2 py-0.5 dark:bg-slate-800 dark:text-slate-300">Active {{ summaries[p.id].active }}</span>
              <span class="bg-emerald-100 text-emerald-800 rounded-full px-2 py-0.5 dark:bg-emerald-950 dark:text-emerald-200">Done {{ summaries[p.id].done }}</span>
              <span v-if="summaries[p.id].busy" class="bg-indigo-100 text-indigo-800 rounded-full px-2 py-0.5 dark:bg-indigo-950 dark:text-indigo-200">{{ summaries[p.id].busy }} working: {{ summaries[p.id].who }}</span>
              <span v-else class="text-slate-400 dark:text-slate-500">idle</span>
              <span v-if="summaries[p.id].updated" class="text-slate-400 dark:text-slate-500">updated {{ summaries[p.id].updated }}</span>
            </span>
            <span v-if="summaries[p.id].bar.length" class="mt-2 flex h-1.5 rounded-full overflow-hidden bg-slate-100 dark:bg-slate-800" aria-hidden="true">
              <span v-for="(s, i) in summaries[p.id].bar" :key="i" :style="{ width: s.pct + '%', background: s.color }" :title="s.label + ': ' + s.n"></span>
            </span>
          </router-link>
          <span class="flex flex-col gap-1.5 shrink-0">
            <router-link :to="'/' + p.id" class="border border-indigo-300 text-indigo-700 rounded-lg px-2 min-h-[44px] text-xs font-medium inline-flex items-center justify-center hover:bg-indigo-50 dark:border-indigo-700 dark:text-indigo-300 dark:hover:bg-indigo-950">Open</router-link>
          <button @click="openEdit(p)" class="shrink-0 border border-slate-300 text-slate-600 rounded-lg px-1.5 py-0 min-h-[44px] min-w-[44px] inline-flex items-center justify-center hover:bg-slate-100 active:bg-slate-200 transition-colors dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-slate-500" title="Edit project" :aria-label="'Edit ' + p.id">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-3.5 h-3.5"><path stroke-linecap="round" stroke-linejoin="round" d="M13.5 3.5l3 3L7 16H4v-3z"/></svg>
          </button>
          <button @click="askRemove(p)" class="shrink-0 border border-red-300 text-red-600 rounded-lg px-1.5 py-0 min-h-[44px] min-w-[44px] inline-flex items-center justify-center hover:bg-red-50 active:bg-red-100 transition-colors dark:border-red-700 dark:text-red-400 dark:hover:bg-red-950 focus-visible:outline-2 focus-visible:outline-red-500" title="Remove project" :aria-label="'Remove ' + p.id">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-3.5 h-3.5"><path stroke-linecap="round" d="M6 6l8 8M14 6l-8 8"/></svg>
          </button>
          </span>
        </li>
      </ul>
      <p v-else class="text-sm text-slate-500 text-center py-8 shrink-0 dark:text-slate-400">No projects registered yet. Add one to get started.</p>
    </main>
    <aside class="bg-white border border-slate-200 rounded-xl p-3 shadow-sm min-w-0 flex flex-col min-h-0 flex-1 dark:bg-slate-900 dark:border-slate-700" aria-labelledby="today-notifications-title">
      <h2 id="today-notifications-title" class="text-sm font-semibold mb-2 shrink-0">Today's notifications</h2>
      <p v-if="!todayNotifications.length" class="text-sm text-slate-500 text-center py-6 shrink-0 dark:text-slate-400">No notifications yet today. Project activity will show up here.</p>
      <ul v-else class="space-y-1.5 overflow-y-auto min-h-0 flex-1">
        <li v-for="n in todayNotifications" :key="n.id">
          <button type="button" @click="openNotification(n)" class="w-full min-h-[44px] text-left rounded-lg border border-slate-200 px-2 py-1.5 hover:bg-slate-50 active:bg-slate-100 transition-colors dark:border-slate-700 dark:hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">
            <span class="flex items-center gap-1.5 text-[11px] text-slate-500 min-w-0 dark:text-slate-400">
              <span class="font-mono shrink-0">{{ n.taskId }}</span>
              <span class="rounded-full px-1.5 shrink-0" :class="kindClass(n.kind)">{{ n.label }}</span>
              <span class="ml-auto truncate">{{ n.projectName }}</span>
            </span>
            <span class="block text-sm font-medium truncate">{{ n.title }}</span>
            <span class="block text-[11px] text-slate-400 dark:text-slate-500">{{ timeOf(n.at) }}</span>
          </button>
        </li>
      </ul>
    </aside>
    </div>

    <div v-if="confirmRemove" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Remove project">
        <p class="text-sm mb-4">Remove <span class="font-bold">{{ confirmRemove }}</span> from the registry? The directory on disk is untouched.</p>
        <div class="flex flex-col gap-2 sm:flex-row">
          <button @click="doRemove" :disabled="removing" class="bg-red-600 text-white px-3 rounded-lg text-[13px] min-h-[36px] hover:bg-red-500 disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-500">{{ removing ? "Removing..." : "Confirm remove" }}</button>
          <button @click="confirmRemove = ''" class="border border-slate-300 text-slate-600 rounded-lg px-3 min-h-[36px] text-[13px] dark:border-slate-700 dark:text-slate-300">Cancel</button>
        </div>
        <p v-if="removeError" class="text-xs text-red-600 mt-2 dark:text-red-400">{{ removeError }}</p>
      </div>
    </div>

    <div v-if="showEdit" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Edit project">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Edit project</h2>
          <button @click="closeEdit" aria-label="Close edit dialog" title="Close edit dialog" class="text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <p class="text-[11px] font-mono text-slate-500 break-all mb-1 dark:text-slate-400">{{ editDirectory || "—" }}</p>
        <p class="text-xs text-slate-500 mb-2 dark:text-slate-400">Id (read-only): <span class="font-bold">{{ editId }}</span></p>
        <label class="block text-xs font-medium mb-1" for="edit-name">Name</label>
        <input id="edit-name" v-model="editName" class="w-full border border-slate-300 rounded-lg p-2 text-sm mb-1 bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500" />
        <p v-if="!editName.trim()" class="text-xs text-amber-600 mb-2 dark:text-amber-400">Name is required.</p>
        <label class="block text-xs font-medium mb-1 mt-2" for="edit-desc">Description (optional)</label>
        <input id="edit-desc" v-model="editDesc" placeholder="What is this project?" class="w-full border border-slate-300 rounded-lg p-2 text-sm mb-3 bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500" />
        <button @click="saveEdit" :disabled="!editName.trim() || editing" class="w-full bg-indigo-600 text-white px-3 py-2 rounded-lg text-sm font-medium min-h-[44px] shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">{{ editing ? "Saving..." : "Save changes" }}</button>
        <p v-if="editError" class="text-xs text-red-600 mt-2 dark:text-red-400">{{ editError }}</p>
      </div>
    </div>

    <div v-if="showAdd" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div class="bg-white rounded-2xl shadow-xl w-full max-w-md max-h-[90vh] overflow-y-auto p-6 dark:bg-slate-900 dark:border dark:border-slate-700" role="dialog" aria-modal="true" aria-label="Add project">
        <div class="flex justify-between items-center mb-4 gap-2">
          <h2 class="text-lg font-semibold">Add project</h2>
          <button @click="showAdd = false" aria-label="Close add dialog" title="Close add dialog" class="text-slate-500 hover:text-slate-800 min-h-[44px] min-w-[32px] px-1.5 py-0 rounded inline-flex items-center justify-center dark:text-slate-400 dark:hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-indigo-500">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" class="w-4 h-4"><path stroke-linecap="round" d="M5 5l10 10M15 5L5 15"/></svg>
          </button>
        </div>
        <label class="block text-xs font-medium mb-1" for="add-folder">Project folder</label>
        <div class="flex gap-2 mb-2">
          <input id="add-folder" v-model="folderName" @input="syncDir" placeholder="my-project" class="flex-1 min-w-0 border border-slate-300 rounded-lg p-2 text-sm bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500" />
          <button type="button" @click="browseFolder" class="shrink-0 border border-slate-300 rounded-lg px-3 min-h-[44px] text-sm inline-flex items-center cursor-pointer hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800 transition-colors focus-visible:outline-2 focus-visible:outline-indigo-500">Browse...</button>
          <input ref="folderInput" type="file" webkitdirectory class="hidden" @change="pickFolder" />
        </div>
        <p class="text-[11px] font-mono text-slate-500 break-all mb-1 dark:text-slate-400">{{ directory || "—" }}</p>
        <p class="text-xs text-slate-500 mb-2 dark:text-slate-400">Slug (auto): <span class="font-bold">{{ slug || "—" }}</span></p>
        <label class="block text-xs font-medium mb-1" for="add-desc">Description (optional)</label>
        <input id="add-desc" v-model="description" placeholder="What is this project?" class="w-full border border-slate-300 rounded-lg p-2 text-sm mb-3 bg-white dark:bg-slate-800 dark:border-slate-700 focus-visible:outline-2 focus-visible:outline-indigo-500" />
        <button @click="createProject" :disabled="!slug || creating" class="w-full bg-indigo-600 text-white px-3 py-2 rounded-lg text-sm font-medium min-h-[44px] shadow-sm hover:bg-indigo-500 active:bg-indigo-700 transition-colors disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-500">{{ creating ? "Adding..." : "Add project" }}</button>
        <p v-if="addError" class="text-xs text-red-600 mt-2 dark:text-red-400">{{ addError }}</p>
      </div>
    </div>
    <ToastStack :toasts="toasts" @activate="onToastActivate" @dismiss="dismissToast" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from "vue";
import { useRouter } from "vue-router";
import ToastStack from "../components/ToastStack.vue";
import { useToasts, createSeenTracker } from "../composables/useToasts";
import { createNotifications, ticketUrl } from "../composables/useNotifications";

const HOST_PREFIX = "/Volumes/PANDORA/PROJECTS";
const router = useRouter();
const { toasts, pushToast, dismissToast, unlockNotifyOnGesture } = useToasts();
const { items: todayNotifications, record: recordNotification, prune: pruneNotifications } = createNotifications();
const trackers = {};
let cleanupNotifyUnlock;
const projects = ref([]);
const loading = ref(true);
const loadError = ref("");
const showAdd = ref(false);
const folderName = ref("");
const directory = ref("");
const slug = ref("");
const folderInput = ref(null);
const description = ref("");
const creating = ref(false);
const addError = ref("");
const confirmRemove = ref("");
const removing = ref(false);
const removeError = ref("");
const showEdit = ref(false);
const editId = ref("");
const editName = ref("");
const editDesc = ref("");
const editDirectory = ref("");
const editing = ref(false);
const editError = ref("");
const boards = reactive({});
let pollTimer = null;
const COLORS = { Backlog: "#94a3b8", Planned: "#818cf8", Challenged: "#f59e0b", "In Progress": "#38bdf8", Review: "#c084fc", Done: "#34d399" };

function relTime(iso) {
  if (!iso) return "";
  const ms = Date.now() - new Date(iso).getTime();
  if (Number.isNaN(ms)) return "";
  const m = Math.floor(ms / 60000);
  if (m < 1) return "just now";
  if (m < 60) return m + "m ago";
  const h = Math.floor(m / 60);
  if (h < 24) return h + "h ago";
  return Math.floor(h / 24) + "d ago";
}

function computeSummary(p) {
  const b = boards[p.id];
  if (!b) return { active: "—", done: "—", busy: 0, who: "", updated: "", line: "loading board…", bar: [] };
  const tasks = b.tasks || [];
  const done = tasks.filter((t) => t.state === "Done").length;
  const active = tasks.length - done;
  const busyAgents = (b.agents || []).filter((a) => a.task);
  const counts = {};
  for (const t of tasks) counts[t.state] = (counts[t.state] || 0) + 1;
  const bar = Object.entries(counts).filter(([, n]) => n > 0).map(([label, n]) => ({ label, n, pct: tasks.length ? (n / tasks.length) * 100 : 0, color: COLORS[label] || "#64748b" }));
  const open = tasks.filter((t) => t.state !== "Done").slice(0, 2).map((t) => t.id + " " + (t.title || "")).join(" · ");
  return { active, done, busy: busyAgents.length, who: busyAgents.map((a) => a.id + ":" + a.task).join(", "), updated: relTime(b.updated), line: open || (tasks.length ? "all tasks done" : "empty board"), bar };
}

const summaries = computed(() => {
  const out = {};
  for (const p of projects.value) out[p.id] = computeSummary(p);
  return out;
});
const totals = computed(() => {
  let active = 0, done = 0, busy = 0;
  for (const p of projects.value) {
    const s = summaries.value[p.id] || {};
    if (typeof s.active === "number") active += s.active;
    if (typeof s.done === "number") done += s.done;
    busy += s.busy || 0;
  }
  return { active, done, busy };
});

function fetchWithTimeout(url, opts = {}, ms = 8000) {
  const c = new AbortController();
  const t = setTimeout(() => c.abort(), ms);
  return fetch(url, { ...opts, signal: c.signal }).finally(() => clearTimeout(t));
}
async function loadBoards(list) {
  await Promise.allSettled((list || []).map(async (p) => {
    try {
      const r = await fetchWithTimeout("/api/projects/" + encodeURIComponent(p.id) + "/board", { cache: "no-store" });
      if (!r.ok) return;
      const body = await r.json();
      if (!body || !body.board) return;
      boards[p.id] = body.board;
      // Per-project seed: this project's first successful snapshot emits nothing.
      const tracker = trackers[p.id] || (trackers[p.id] = createSeenTracker());
      for (const ev of tracker.update(body.board.tasks || [])) {
        pushToast(ev.task, p.name || p.id, { kind: ev.kind, label: ev.label, projectId: p.id });
        recordNotification({ task: ev.task, projectId: p.id, projectName: p.name || p.id, kind: ev.kind, label: ev.label });
      }
    } catch { /* per-card stays in loading state */ }
  }));
}

function onToastActivate(toast) {
  if (toast.projectId) router.push("/" + toast.projectId);
}

function openNotification(n) {
  window.open(ticketUrl(n.projectId, n.taskId), "_blank", "noopener");
}

function kindClass(kind) {
  if (kind === "question") return "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-200";
  if (kind === "human") return "bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-200";
  return "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200";
}

function timeOf(ms) {
  if (!ms) return "";
  return new Date(ms).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });
}

function syncDir() {
  const name = folderName.value.trim().replace(/\/+$/, "");
  const base = name.split("/").pop() || "";
  directory.value = base ? HOST_PREFIX + "/" + base : "";
  slug.value = base;
}

async function browseFolder() {
  if (window.showDirectoryPicker) {
    try {
      const handle = await window.showDirectoryPicker();
      if (handle && handle.name) { folderName.value = handle.name; syncDir(); }
    } catch (err) { if (err && err.name !== "AbortError") addError.value = String(err.message || err); }
    return;
  }
  folderInput.value && folderInput.value.click();
}
function pickFolder(e) {
  const files = e.target.files;
  if (files && files.length) {
    const top = (files[0].webkitRelativePath || "").split("/")[0];
    if (top) { folderName.value = top; syncDir(); }
  }
  if (e && e.target) e.target.value = "";
}

async function load() {
  pruneNotifications();
  const deadline = setTimeout(() => { if (loading.value) { loadError.value = loadError.value || "Request timed out"; loading.value = false; } }, 10000);
  try {
    const r = await fetchWithTimeout("/projects.json", { cache: "no-store" });
    if (!r.ok) throw new Error("projects " + r.status);
    const body = await r.json();
    projects.value = body.projects || [];
    loadError.value = "";
    loadBoards(projects.value);
  } catch (e) {
    loadError.value = String((e && e.message) || e).includes("abort") ? "Request timed out — server not responding" : String((e && e.message) || e);
  } finally { clearTimeout(deadline); loading.value = false; }
}

async function createProject() {
  if (!slug.value) return;
  creating.value = true; addError.value = "";
  try {
    const res = await fetch("/api/projects", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ directory: directory.value, description: description.value.trim() }) });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) { addError.value = body.error || "add failed"; return; }
    showAdd.value = false; folderName.value = ""; directory.value = ""; slug.value = ""; description.value = "";
    await load();
    router.push("/" + body.id);
  } finally { creating.value = false; }
}

function askRemove(p) { confirmRemove.value = p.id; removeError.value = ""; }

function openEdit(p) {
  editId.value = p.id;
  editName.value = p.name || "";
  editDesc.value = p.description || "";
  editDirectory.value = p.directory || "";
  editError.value = "";
  showEdit.value = true;
}

function closeEdit() {
  showEdit.value = false;
  editId.value = ""; editName.value = ""; editDesc.value = ""; editDirectory.value = ""; editError.value = "";
}

async function saveEdit() {
  if (!editName.value.trim()) return;
  editing.value = true; editError.value = "";
  try {
    const res = await fetch("/api/projects/" + encodeURIComponent(editId.value), { method: "PATCH", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: editName.value.trim(), description: editDesc.value.trim() }) });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) { editError.value = body.error || "save failed"; return; }
    closeEdit();
    await load();
  } catch (e) {
    editError.value = String((e && e.message) || e);
  } finally { editing.value = false; }
}

async function doRemove() {
  removing.value = true; removeError.value = "";
  try {
    const res = await fetch("/api/projects/" + encodeURIComponent(confirmRemove.value), { method: "DELETE" });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) { removeError.value = body.error || "remove failed"; return; }
    confirmRemove.value = "";
    await load();
  } finally { removing.value = false; }
}

function onVis() { if (!document.hidden) load() }
onMounted(() => {
  document.title = "Projects — Kanban Monitor";
  cleanupNotifyUnlock = unlockNotifyOnGesture();
  load();
  pollTimer = setInterval(load, 5000);
  document.addEventListener("visibilitychange", onVis);
});

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = null;
  if (cleanupNotifyUnlock) cleanupNotifyUnlock();
  document.removeEventListener("visibilitychange", onVis);
});
</script>
