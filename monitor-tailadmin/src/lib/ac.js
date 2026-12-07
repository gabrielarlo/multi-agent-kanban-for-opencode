// Acceptance-criteria items may arrive as plain strings, { text, done }
// objects, or JSON-encoded objects/arrays on older boards. Always render a
// readable label and a boolean done flag so raw JSON never reaches the UI.
function textFrom(value) {
  if (value == null) return "";
  if (typeof value === "string") return value;
  if (Array.isArray(value)) {
    return value.map((v) => (v && typeof v === "object" ? v.text : v)).filter(Boolean).join(" ");
  }
  if (typeof value === "object") return value.text != null ? String(value.text) : "";
  return String(value);
}

export function acText(a) {
  if (typeof a === "string") {
    const s = a.trim();
    if (s.startsWith("{") || s.startsWith("[")) {
      try {
        const parsed = JSON.parse(s);
        const text = textFrom(parsed);
        if (text) return text;
      } catch {
        // not JSON, fall through and show the string as-is
      }
    }
    return a;
  }
  const text = textFrom(a);
  return text || String(a ?? "");
}

export function acDone(a) {
  if (typeof a === "string") {
    const s = a.trim();
    if (s.startsWith("{")) {
      try {
        const parsed = JSON.parse(s);
        if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) return !!parsed.done;
      } catch {
        // not JSON
      }
    }
    return false;
  }
  if (a && typeof a === "object" && !Array.isArray(a)) return !!a.done;
  return false;
}
