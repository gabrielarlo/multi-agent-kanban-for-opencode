- Archived: yes
# T-000113 - Sound for Notification

- State: Done
- Type: FEAT
- Trigger:
- Hold: 
- Model: opencode-go/iceman-contributor-free
- Owner chain: Planner -> Challenger -> Editor -> Reviewer
- Planner runs: 3
- Challenger runs: 2
- Auto rounds: 6
- Last: reviewer
- Picked up at: 2026-12-04T15:12:36.288937+00:00
- First challenged at: 2026-12-04T15:16:20.693491+00:00
- Done at: 2026-12-04T15:38:28.835516+00:00
- Picked up by: kanban-planner
- First challenged by: kanban-challenger
- Updated at: 2026-12-04T16:34:48.347686+00:00
- Goal: Add sound for notifications
- Acceptance criteria:
  - [ ] A short notification sound plays when a Done-transition toast is shown (best-effort; no crash if blocked by browser autoplay policy)
  - [ ] Sound asset added (small audio file) and served with no new dependencies
  - [ ] sw.js CACHE bumped; Vue app rebuilt, assets synced to root, docker rebuilt and served
  - [ ] No horizontal scroll at 390x844 and 1200x900; toast UI/behavior unchanged except sound playback
  - [ ] Verification evidence recorded (commands + observed results)
- Plan:
  - Specs read: specs.md present (contains T-000110 toaster notes referencing sound out-of-scope), openspec present|absent not checked in this pass (no openspec/ dir visible in repo root listing from earlier context), skill none.
  - Classification (evidence): Jev jev_decide (choice FEAT/BUG/SPIKE) => FEAT, confidence 1.0 (2026-12-04). Laya triage preset gave low-confidence unrelated result; Jev fallback used.
  - Context (from repo): Monitor UI is Vue 3 app in `monitor-tailadmin/src/views/Board.vue`. Toasts fire in `pushToast(task, project)` when a task transitions to Done (see `load()` seeding + transition logic). T-000110 explicitly listed "sound" as out of scope; this task implements it minimally.
  - Steer (binding): "unblock it and process. this is not critical" (latest) — proceed with minimal plan.
  - Approach (smallest complete change):
    1. Add a short, royalty-free/neutral notification sound file to `monitor-tailadmin/public/notify.mp3` (or `.wav`), tiny size.
    2. In `monitor-tailadmin/src/views/Board.vue`, inside `pushToast()` attempt to play audio: create/reuse an `Audio('/notify.mp3')` instance and call `.play().catch(() => {})` (promise rejection handled, not synchronous try/catch) so a blocked autoplay policy never surfaces as an unhandled rejection. No mute UI in scope.
    3. Rebuild frontend: build in `monitor-tailadmin` (e.g. `npm run build` or Vite build), sync `dist/index.html` and `dist/assets/*` to repo root.
    4. Bump `sw.js` CACHE version per ship checklist.
    5. `docker compose up --build -d`; verify `/` 200, `sw.js` new cache, bundle contains sound reference via curl/grep.
    6. Browser checks (browser MCP first, Playwright fallback): 390x844 and 1200x900 assert `scrollWidth === clientWidth`. Functional sanity: toast on Done transition should trigger play attempt (best-effort); no JS errors expected.
  - Files to touch (expected): `monitor-tailadmin/src/views/Board.vue`, new `monitor-tailadmin/public/notify.mp3`, `sw.js`, synced `index.html`/`assets/*`.
  - Risks: autoplay may block (mitigated by try/catch). Small asset size increase. Must bump SW cache.
  - Out of scope: mute toggle, different sounds per event, OS/browser Notification API sound changes, server-side changes, new dependencies.
- Challenger verdict: approve (auto-sweep): The plan's previous must-fix (use `.play().catch(() => {})` instead of synchronous try/catch) is now incorporated in step 2. All five ACs map to concrete plan steps, scope matches the Goal, and the steer ("unblock it and process, not critical") is honored with a minimal approach. Verdict: approve
- Implementation notes: (kanban-editor)
  - Added `monitor-tailadmin/public/notify.wav` (7.8KB, 22050Hz sine beep with decay, generated via python wave stdlib; no deps).
  - `monitor-tailadmin/src/views/Board.vue`: added `playNotify()` (reuses single `Audio('/notify.wav')`, resets `currentTime`, calls `.play().catch(() => {})` inside try/catch) and called it from `pushToast()` so Done-transition toasts attempt sound; no UI/behavior change otherwise.
  - Bumped `sw.js` CACHE `kanban-v96` -> `kanban-v97`. Updated `Dockerfile` COPY to include `notify.wav`.
  - Built with `npm run build-only` (vite) and synced `dist/index.html`, `dist/assets/*`, `dist/notify.wav` to repo root.
  - Deployed with `docker compose up --build -d` (kanban-monitor rebuilt/started).
  - Checks (evidence):
    - `npm run build-only` (monitor-tailadmin, PATH includes /opt/homebrew/bin) -> exit 0, "✓ built in 160ms", bundle `assets/index-UpWmPBa2.js`.
    - `docker compose up --build -d` -> exit 0, "Container kanban-monitor Started".
    - `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/` -> `200`.
    - `curl -s http://localhost:8080/sw.js | grep -o 'kanban-v[0-9]*'` -> `kanban-v97`.
    - `curl -s -o /dev/null -w '%{http_code} size=%{size_download}' http://localhost:8080/notify.wav` -> `200 size=7982`.
    - `curl -s http://localhost:8080/ | grep -o 'index-[^"]*\.js'` -> `index-UpWmPBa2.js`; bundle grep confirms `notify.wav` present.
    - Playwright (browser MCP fallback): 1200x900 `scrollWidth=1200 clientWidth=1200`; 390x844 `scrollWidth=390 clientWidth=390` (no horizontal scroll). Audio play attempt on `/notify.wav` -> `played` (best-effort; code uses `.play().catch(()=>{})` for autoplay-blocked cases). Console errors: 0.
  - Note: autoplay may be blocked by browser policy; handled by `.catch(() => {})` (no crash/unhandled rejection). No mute toggle (out of scope).
- Review findings: approve (auto-sweep): Verdict: approve
- Done: 2026-12-04 auto-approved by kanban-reviewer