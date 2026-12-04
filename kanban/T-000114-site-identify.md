- Archived: yes
# T-000114 - Site Identify

- State: Done
- Type: FEAT
- Trigger:
- Hold: 
- Model: opencode-go/iceman-contributor-free
- Owner chain:
- Planner runs: 3
- Challenger runs: 3
- Auto rounds: 10
- Last: reviewer
- Picked up at: 2026-12-04T15:25:39.754629+00:00
- First challenged at: 2026-12-04T15:27:19.650501+00:00
- Done at: 2026-12-04T15:57:02.363940+00:00
- Picked up by: kanban-planner
- First challenged by: kanban-challenger
- Updated at: 2026-12-04T16:34:51.200162+00:00
- Goal: add site identification
- Acceptance criteria:
  - [ ] - terms of use
  - [ ] - favicon
  - [ ] - pwa manifest file
- Plan (revised, addresses challenger must-fix + review findings):
  - Triage: Type=FEAT (Laya `laya:en` conf 0.2499 <0.60 -> fallback Jev `jev_classify` conf 1.0, choice FEAT). No re-triage.
  - Specs read: specs.md present, openspec present (config only), skill none. OpenSpec change not needed (Laya conf 0.49 <0.60 -> Jev decide no, conf 1.0).
  - Steer: none on card.
  - Challenger must-fix items (each addressed):
    1. **MF-1 (verdict): terms link placed only in App.vue is not verifiable by grepping static root HTML / verification ambiguous.** Resolution: put the "Terms of use" link as a static footer in served `index.html` (root) AND in source `monitor-tailadmin/index.html` (same snippet), so it is present in the deployed artifact and survives rebuild without a Vue rebuild. Do NOT add the link in `App.vue` (keeps App.vue unchanged as `<router-view />`, avoids Vue rebuild). Duplication accepted (two HTML files) per challenger's cheaper alternative. Verification becomes a deterministic grep on root `index.html`.
    2. **MF-2 (verdict, implied by cheaper-alternative): avoid Vue rebuild / keep change verifiable in static artifacts.** Resolution: all wiring changes are static-file edits (root index.html, monitor-tailadmin/index.html, Dockerfile, docker-compose.yml, sw.js) plus existing terms.html/manifest.webmanifest verification; no `npm run build` required. This makes the check reproducible against the served artifact.
  - Review findings incorporated (send-back): manifest link missing from served `index.html` (discoverability broken); terms.html not served in container; no deterministic wiring test.
  - Steps (smallest complete change):
    1. **Served head** (`index.html`, root): add `<link rel="manifest" href="/manifest.webmanifest">` and `<link rel="apple-touch-icon" href="/icons/icon-180.png">` after favicon. Keep existing favicon (satisfies favicon AC).
    2. **Source head** (`monitor-tailadmin/index.html`): add the same manifest + apple-touch-icon links so rebuild does not regress.
    3. **Terms link, static + grep-verifiable** (`index.html` root AND `monitor-tailadmin/index.html`): insert a small footer before `</body>` with `<a href="/terms.html">Terms of use</a>` (minimal inline/plain markup, no layout change, no Vue rebuild). This satisfies "terms of use" AC and is verifiable by grepping root index.html. `terms.html` already exists (placeholder) - verify content only.
    4. **Serve terms.html in container**: add `terms.html` to Dockerfile `COPY` line and add bind-mount `- ./terms.html:/app/terms.html:ro` in `docker-compose.yml` so `/terms.html` returns 200 in dev/prod.
    5. **PWA manifest** (AC already met by content): `manifest.webmanifest` exists with name/short_name/icons/start_url/display/theme_color. No content change; step 1/2 links it for discoverability.
    6. **sw.js cache bump** (shell changed): bump `CACHE` version (current `kanban-v100` -> next, e.g. `kanban-v101`) so clients fetch updated shell. Keep `/manifest.webmanifest` in SHELL (already present). No other SW logic change.
    7. **Deterministic verification (scope-matched, proves all ACs):**
       - (a) `grep -q 'rel="manifest"' index.html && grep -q 'favicon.ico' index.html && grep -q 'apple-touch-icon' index.html` (favicon + manifest discoverability in served artifact).
       - (b) `grep -q 'href="/terms.html"' index.html && grep -q 'Terms of use' index.html` (terms link reachable from served artifact; deterministic static grep, fixes MF-1).
       - (c) `test -f terms.html && grep -q 'Terms of Use' terms.html` (terms page exists).
       - (d) `grep -q '"name"' manifest.webmanifest && grep -q '"icons"' manifest.webmanifest` (manifest content).
       - (e) `grep -q 'terms.html' Dockerfile && grep -q 'terms.html' docker-compose.yml` (terms served in container).
       - (f) `grep -q 'manifest.webmanifest' sw.js && grep -q 'kanban-v101' sw.js` (SHELL + cache bumped).
       - (g) Rebuild/restart: `docker compose up --build -d` then `curl -s http://localhost:8080/ | grep manifest` and `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/terms.html` (expect 200) and `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/manifest.webmanifest` (expect 200). Cite command + observed output.
       - (h) Mobile check per AGENTS: browser MCP at 390x844 and 1200x900 confirming footer link visible and no horizontal scroll (`scrollWidth === clientWidth`); if browser MCP unavailable note as UNVERIFIED with exact command.
  - Files to touch: `index.html` (root served), `monitor-tailadmin/index.html` (source), `Dockerfile`, `docker-compose.yml`, `sw.js`. Verify only: `terms.html`, `manifest.webmanifest`. No `App.vue` change, no Vue rebuild.
  - Risks: root `index.html` is a built artifact - editing source+root keeps them in sync; no rebuild means no drift. Footer snippet duplicated in 2 HTML files (accepted, small). Cache bump required or clients keep stale shell.
  - Out of scope: legal review of terms text, auth, analytics, multi-language, redesign, Vue component refactor.
- Challenger verdict: approve (auto-sweep): + compose bind-mount (step 4, 7e), deterministic wiring + curl + mobile checks defined (step 7a-h). **Cheaper alternative:** none (plan already takes the challenger's cheaper alternative: static footer in root `index.html`, duplicated in source). **Questions to ask user:** - none Verdict: approve
- Implementation notes:
  - (prior) Added manifest link + apple-touch-icon to index.html head; added footer terms link; created terms.html placeholder; bumped sw.js CACHE kanban-v95->v96. Check: grep manifest in index.html.
  - (this run, continued per revised plan; no Steer lines) Applied MF-1/MF-2 + review findings with static-file-only changes (no App.vue, no Vue rebuild):
    1. `index.html` (served root): added `<link rel="manifest" href="/manifest.webmanifest">` + `<link rel="apple-touch-icon" href="/icons/icon-180.png">` in head; added static footer `<a href="/terms.html">Terms of use</a>` before `</body>`.
    2. `monitor-tailadmin/index.html` (source): same manifest/apple-touch-icon links + same terms footer (keeps rebuild in sync).
    3. `terms.html` verified present (placeholder, "Terms of Use" content). No content change.
    4. `Dockerfile`: added `terms.html` to COPY line. `docker-compose.yml`: added `./terms.html:/app/terms.html:ro` bind-mount.
    5. `sw.js`: bumped CACHE `kanban-v100` -> `kanban-v101` (SHELL already includes `/manifest.webmanifest`).
  - Check evidence (commands + observed):
    - (a) `grep -q 'rel="manifest"' index.html && grep -q 'favicon.ico' index.html && grep -q 'apple-touch-icon' index.html && echo PASS` -> PASS
    - (b) `grep -q 'href="/terms.html"' index.html && grep -q 'Terms of use' index.html && echo PASS` -> PASS
    - (c) `test -f terms.html && grep -q 'Terms of Use' terms.html && echo PASS` -> PASS
    - (d) `grep -q '"name"' manifest.webmanifest && grep -q '"icons"' manifest.webmanifest && echo PASS` -> PASS
    - (e) `grep -q 'terms.html' Dockerfile && grep -q 'terms.html' docker-compose.yml && echo PASS` -> PASS
    - (f) `grep -q 'manifest.webmanifest' sw.js && grep -q 'kanban-v101' sw.js && echo PASS` -> PASS
    - (g) `export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH" && docker compose up --build -d` -> exit 0 (Image kanban-monitor:latest Built, Container kanban-monitor Started). Then: `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/` -> 200; served index contains `rel="manifest" href="/manifest.webmanifest">` and `href="/terms.html">Terms of use<`; `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/terms.html` -> 200; `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/manifest.webmanifest` -> 200; `curl -s http://localhost:8080/sw.js | grep -o 'kanban-v[0-9]*'` -> `kanban-v101`.
    - (h) Browser MCP unavailable (browse status: connected=false, paired-offline) -> fallback Playwright MCP. Playwright eval at 390x844: `scrollWidth=390 clientWidth=390 noHorizontalScroll=true termsFound=true termsHref=/terms.html` (footer below fold, visible after scrollIntoView: rect top=819 bottom=834 w=73.03125 h=15). At 1200x900: `scrollWidth=1200 clientWidth=1200 noHorizontalScroll=true termsFound=true termsHref=/terms.html` (visible after scrollIntoView: rect top=875 bottom=890). No horizontal scroll on either viewport.
- Review findings: approve (auto-sweep): heme-color` (`#0f172a`). Cosmetic, not in AC. **Missing tests:** None beyond the wiring/curl checks recorded in implementation notes. Browser-dependent PWA install prompt not asserted, but discoverability wiring (manifest link + valid manifest) is verified. **Delegated to:** none Verdict: approve
- Done: 2026-12-04 auto-approved by kanban-reviewer
