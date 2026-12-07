import { ref } from "vue";

export const SETTINGS_KEY = "kanban-settings";
export const TOAST_DISMISS_OPTIONS = [5000, 10000, 20000, 30000, 60000];
export const DEFAULT_TOAST_DISMISS_MS = 20000;
export const TOAST_MAX = 4;

export function loadSettings() {
  try {
    const raw = localStorage.getItem(SETTINGS_KEY);
    if (!raw) return { toastDismissMs: DEFAULT_TOAST_DISMISS_MS };
    const parsed = JSON.parse(raw);
    const ms = Number(parsed && parsed.toastDismissMs);
    if (TOAST_DISMISS_OPTIONS.includes(ms)) return { toastDismissMs: ms };
  } catch { /* private mode or corrupt */ }
  return { toastDismissMs: DEFAULT_TOAST_DISMISS_MS };
}

export function saveSettings(settings) {
  try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings)); } catch { /* private mode */ }
}

let notifyCtx;

function ensureNotifyAudio() {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return null;
    if (!notifyCtx) notifyCtx = new Ctx();
    if (notifyCtx.state === "suspended") notifyCtx.resume().catch(() => {});
    return notifyCtx;
  } catch (_) { return null; }
}

function playNotify() {
  try {
    const ctx = ensureNotifyAudio();
    if (!ctx) return;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.value = 880;
    const t = ctx.currentTime;
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(0.08, t + 0.01);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.15);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + 0.16);
  } catch (_) { /* blocked or unavailable */ }
}

// One tracker per board/project: the first snapshot seeds without emitting,
// later snapshots emit Done transitions and unseen unanswered questions.
function isNeedsHuman(t) {
  return t.state !== "Done" && (Number(t.autoRounds) >= 12 || Boolean(t.hold));
}

export function createSeenTracker() {
  const states = {};
  const questionIds = {};
  const human = {};
  let ready = false;
  return {
    update(tasks) {
      const events = [];
      const list = (tasks || []).filter((t) => !t.archived);
      if (!ready) {
        for (const t of list) {
          states[t.id] = t.state;
          questionIds[t.id] = new Set((t.questions || []).map((q) => q.id));
          human[t.id] = isNeedsHuman(t);
        }
        ready = true;
        return events;
      }
      for (const t of list) {
        const prev = states[t.id];
        if (prev && prev !== "Done" && t.state === "Done") events.push({ task: t, kind: "done", label: "Done" });
        const seenQs = questionIds[t.id];
        const newQs = (t.questions || []).filter((q) => !q.answered && !(seenQs && seenQs.has(q.id)));
        if (newQs.length) events.push({ task: t, kind: "question", label: "New question" });
        const nowHuman = isNeedsHuman(t);
        if (nowHuman && !human[t.id]) events.push({ task: t, kind: "human", label: "Needs human" });
        questionIds[t.id] = new Set((t.questions || []).map((q) => q.id));
        states[t.id] = t.state;
        human[t.id] = nowHuman;
      }
      return events;
    },
  };
}

export function useToasts() {
  const toasts = ref([]);
  const toastDismissMs = ref(loadSettings().toastDismissMs);
  let notifyUnlock;

  function dismissToast(id) { toasts.value = toasts.value.filter((t) => t.id !== id); }

  function pushToast(task, project, opts = {}) {
    const kind = opts.kind || "done";
    const label = opts.label || "Done";
    const duration = toastDismissMs.value;
    const toast = { id: task.id + "-" + Date.now() + "-" + Math.random().toString(16).slice(2), taskId: task.id, title: task.title || task.id, project, projectId: opts.projectId || "", kind, label, duration };
    toasts.value = [...toasts.value, toast].slice(-TOAST_MAX);
    playNotify();
    setTimeout(() => { dismissToast(toast.id); }, duration);
  }

  // Browsers block audio until a gesture: unlock once, return the cleanup.
  function unlockNotifyOnGesture() {
    notifyUnlock = () => {
      ensureNotifyAudio();
      ["pointerdown", "keydown", "touchstart"].forEach((e) => window.removeEventListener(e, notifyUnlock));
      notifyUnlock = null;
    };
    ["pointerdown", "keydown", "touchstart"].forEach((e) => window.addEventListener(e, notifyUnlock, { passive: true, once: true }));
    return () => {
      if (!notifyUnlock) return;
      ["pointerdown", "keydown", "touchstart"].forEach((e) => window.removeEventListener(e, notifyUnlock));
      notifyUnlock = null;
    };
  }

  return { toasts, toastDismissMs, pushToast, dismissToast, unlockNotifyOnGesture };
}
