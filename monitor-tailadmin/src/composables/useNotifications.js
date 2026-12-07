import { ref, computed } from "vue";

export const NOTIFICATIONS_PREFIX = "kanban-notifications:";
export const MAX_ENTRIES = 200;
export const KINDS = { done: "Done", question: "New question", human: "Needs human" };

// Local calendar day, so "today" matches the user's clock, not UTC.
export function dayKey(date = new Date()) {
  const pad = (n) => String(n).padStart(2, "0");
  return date.getFullYear() + "-" + pad(date.getMonth() + 1) + "-" + pad(date.getDate());
}

export function ticketUrl(projectId, taskId) {
  return "/" + encodeURIComponent(projectId) + "?task=" + encodeURIComponent(taskId);
}

function storageKey(day) {
  return NOTIFICATIONS_PREFIX + day;
}

function getStorage() {
  try {
    if (typeof window !== "undefined" && window.localStorage) return window.localStorage;
  } catch {
    /* access itself can throw in private mode */
  }
  try {
    if (typeof localStorage !== "undefined" && localStorage) return localStorage;
  } catch {
    /* unavailable */
  }
  return null;
}

function readDay(day) {
  const storage = getStorage();
  if (!storage) return [];
  try {
    const raw = storage.getItem(storageKey(day));
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeDay(day, entries) {
  const storage = getStorage();
  if (!storage) return;
  try {
    storage.setItem(storageKey(day), JSON.stringify(entries));
  } catch {
    /* private mode or quota: history is simply not persisted */
  }
}

export function pruneToToday(day = dayKey()) {
  const storage = getStorage();
  if (!storage) return;
  try {
    const keep = storageKey(day);
    const keys = [];
    for (let i = 0; i < storage.length; i++) {
      const k = storage.key(i);
      if (k && k.startsWith(NOTIFICATIONS_PREFIX)) keys.push(k);
    }
    for (const k of keys) if (k !== keep) storage.removeItem(k);
  } catch {
    /* storage unavailable */
  }
}

// One instance per page: records toast-worthy events into today's bucket and
// exposes them newest-first for the projects page panel.
export function createNotifications() {
  const entries = ref([]);

  function refresh() {
    entries.value = readDay(dayKey()).slice().reverse();
  }

  function prune() {
    const day = dayKey();
    pruneToToday(day);
    const list = readDay(day);
    if (list.length > MAX_ENTRIES) writeDay(day, list.slice(-MAX_ENTRIES));
    refresh();
  }

  function record(payload = {}) {
    const { task, projectId, projectName, kind, label } = payload;
    if (!task || !task.id) return;
    const day = dayKey();
    const entry = {
      id: task.id + "-" + Date.now() + "-" + Math.random().toString(16).slice(2),
      taskId: task.id,
      title: task.title || task.id,
      projectId: projectId || "",
      projectName: projectName || projectId || "",
      kind: kind || "done",
      label: label || KINDS.done,
      at: Date.now(),
    };
    const list = readDay(day);
    list.push(entry);
    writeDay(day, list.slice(-MAX_ENTRIES));
    refresh();
  }

  prune();
  return { items: computed(() => entries.value), record, prune };
}
