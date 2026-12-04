- Archived: yes
- Done at: 2026-12-04T13:48:36.880626+00:00
- First challenged by: kanban-challenger
- First challenged at: 2026-12-04T13:34:20.632554+00:00
- Model: opencode-go/iceman-contributor-free
- Picked up by: kanban-planner
- Picked up at: 2026-12-04T13:30:43.855193+00:00
# T-011 - Dark Mode

- State: Done
- Type: FEAT
- Trigger:
- Hold: 
- Owner chain:
- Planner runs: 2
- Challenger runs: 2
- Auto rounds: 6
- Last: reviewer
- Goal: Add Dark mode toglle
- Acceptance criteria:
  - [ ] icon button
  - [ ] persist on cookies
  - [ ] use the system defaults by default
- Plan:
  - Triage: Type=FEAT (Laya `laya:en`, confidence 0.7972, choice FEAT; BUG 0.0892, SPIKE 0.046; needs_plan noul 0.7903). OpenSpec: not needed (card-level UI plan, no `openspec/` change requested; no contract delta).
  - Current state (observed): dark mode is mostly implemented in `monitor-tailadmin/src/views/Board.vue` (icon button `cycleTheme`, `applyTheme`, system default, `prefers-color-scheme` listener, dark classes across UI) and boot scripts in `monitor-tailadmin/index.html` + root `index.html`. Gap vs AC: persistence uses `localStorage` (`color-scheme`), but AC requires cookies.
  - Revision (R2, addresses challenger must-fix): specify explicit cookie delete semantics for "return to system" so stale cookie is actually removed; write and delete use identical cookie attributes (`Path=/; SameSite=Lax`) and name (`color-scheme`).
  1. **Theme persistence (source):** in `monitor-tailadmin/src/views/Board.vue`, replace localStorage read/write with small inline cookie helpers (no dep). Read cookie `color-scheme` on mount (`document.cookie` parse; treat only `light`/`dark` as explicit, else system). Write on user pick: `document.cookie = "color-scheme=light; Path=/; Max-Age=31536000; SameSite=Lax"` (or `dark`). Delete on "return to system" with exact matching path/attributes: `document.cookie = "color-scheme=; Path=/; Max-Age=0; SameSite=Lax"` (Max-Age=0 removes immediately; path matches write so no stale cookie remains). After delete, apply system theme. Keep `applyTheme` behavior (system default when cookie absent/invalid), keep system `matchMedia` sync, keep `aria-label`/title icon button.
  2. **Boot script (no flash):** update boot inline script in `monitor-tailadmin/index.html` to read `color-scheme` cookie (not localStorage) and apply `.dark`/meta before first paint. Use system default when cookie absent or value not light/dark. Mirror the same cookie name/parsing in deployed root `index.html` (served/bind-mounted).
  3. **Cross-tab/system behavior:** cookie changes do not fire `storage` events; keep existing `storage` listener harmless or remove only if dead code. Primary requirement is cookie persistence + system default; no new cross-tab mechanism.
  4. **Build + deploy artifacts:** rebuild `monitor-tailadmin` (`npm run build` in `monitor-tailadmin/`) and sync built output to deployed root (`index.html` + `assets/*`) so Docker serves the change (Dockerfile copies `index.html`/`assets`; compose bind-mounts them). Bump `sw.js` `CACHE` version (shell/assets change rule) and keep Dockerfile COPY list valid if files change.
  5. **Scope-matched check (editor):** (a) icon button visible/clickable and cycles theme; (b) choosing dark/light sets cookie `color-scheme` with `Path=/` and persists after reload; (c) choosing system removes cookie using `Max-Age=0; Path=/; SameSite=Lax` (verify cookie absent) and resolves to current `prefers-color-scheme`; (d) boot applies theme before paint (no wrong flash) on reload for cookie and system-default cases; (e) mobile 390x844 and desktop 1200x900: no horizontal scroll, toggle reachable. Run `npm run build` (or smallest passing check) + browser verification (browser MCP first, else Playwright) and record command + observed result.
  - Files to touch: `monitor-tailadmin/src/views/Board.vue`, `monitor-tailadmin/index.html`, `index.html` (root built), `assets/*` (rebuilt), `sw.js` (cache bump). Maybe `monitor-tailadmin/dist/*` as build output.
  - Risks: root `index.html`/`assets` are deployed artifacts, easy to update source but forget rebuild/sync; boot script and runtime must use same cookie name/semantics or flash/regression appears; cookie parsing must ignore malformed values and fall back to system; delete must use same `Path=/` as write or stale cookie persists (addressed by explicit delete semantics).
  - Out of scope: redesigning board colors, adding new theme tokens beyond existing dark classes, backend cookie API, theme setting beyond system/light/dark, changing non-board pages.
  - Assumption: AC "persist on cookies" means browser cookie (not HttpOnly server cookie) named `color-scheme`, Path `/`, SameSite `Lax`, 1-year expiry; system default remains when cookie absent.
- Challenger verdict: approve (auto-sweep): rifies. **Must fix:** none. **Cheaper alternative:** none (inline cookie helpers, reuses existing toggle/boot/build flow). Skipped: no code/command verification (read-only challenge); did not confirm current Board.vue cycle includes an explicit "system" state beyond observed note. Verdict: approve
- Implementation notes: (kanban-editor)
  - Changes: `monitor-tailadmin/src/views/Board.vue` replaced localStorage theme persistence with cookie helpers (`readCookie`/`writeCookie`/`clearCookie`, name `color-scheme`, `Path=/; SameSite=Lax; Max-Age=31536000` on write, `Max-Age=0` on system/clear with identical attributes). Removed dead storage listener. Boot scripts in `monitor-tailadmin/index.html` and root `index.html` now read cookie (not localStorage) and apply dark/meta before paint; system default when cookie absent/invalid. Rebuilt monitor (`npm run build`) and synced `dist/index.html` + `dist/assets/*` to root; bumped `sw.js` CACHE `kanban-v75` -> `kanban-v76`; rebuilt Docker image.
  - Check (build): `cd monitor-tailadmin && PATH="/opt/homebrew/bin:$PATH" npm run build` -> exit 0 ("✓ 29 modules transformed", "✓ built in 190ms", `dist/assets/index-DSHJ5jKn.js`).
  - Check (deploy): `docker compose up --build -d` -> exit 0 (Container kanban-monitor Started). `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/` -> `200`. Served confirms: `sw.js` contains `kanban-v76`; `index.html` contains cookie boot regex and `index-DSHJ5jKn.js`.
  - Check (browser, Playwright MCP, http://localhost:8080/): initial load (no cookie) -> `{theme:"light", cookie:"", meta:"light dark", prefersDark:false, scrollW==clientW==1200}`. Click toggle (system->light) -> `{theme:"light", cookie:"color-scheme=light", meta:"light", btn:"Theme: light..."}`. Click (light->dark) -> `{theme:"dark", cookie:"color-scheme=dark", meta:"dark"}`. Reload persisted dark -> `{theme:"dark", cookie:"color-scheme=dark", meta:"dark"}`. Click (dark->system) -> `{theme:"light", cookie:"", meta:"light dark", prefersDark:false, btn:"Theme: system..."}` (cookie removed). Reload system default -> `{theme:"light", cookie:"", meta:"light dark", prefersDark:false}`.
  - Mobile/desktop: 390x844 -> `scrollW==clientW==390`, toggle visible 44x44. 1200x900 -> `scrollW==clientW==1200`, toggle visible 44x44. No horizontal scroll.
- Review findings: approve (auto-sweep): is `kanban-v77`. **Missing tests:** None blocking. Risky paths (cookie absent/invalid fallback, clear-on-system semantics, reload persistence, mobile/desktop no horizontal scroll) were evidenced by editor Playwright run; no auth/data-mutation scope applies. **Delegated to:** none Verdict: approve
- Done: 2026-12-04 auto-approved by kanban-reviewer
- Updated at: 2026-12-04T15:11:04.219334+00:00
