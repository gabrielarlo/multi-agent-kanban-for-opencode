- Archived: yes
# T-000115 - Fix the Terms of Use page

- State: Done
- Type: BUG
- Trigger:
- Hold: 
- Model: opencode-go/iceman-contributor-free
- Owner chain: Planner -> Challenger -> Editor -> Reviewer
- Planner runs: 1
- Challenger runs: 1
- Auto rounds: 4
- Last: reviewer
- Picked up at: 2026-12-04T16:20:24.633300+00:00
- First challenged at: 2026-12-04T16:23:45.037048+00:00
- Done at: 2026-12-04T16:39:34.558544+00:00
- Picked up by: kanban-planner
- First challenged by: kanban-challenger
- Updated at: 2026-12-04T16:49:31.581302+00:00
- Goal: Fix the Terms of Use page: ensure the Terms link is reachable from the app and replace placeholder content with usable Terms of Use content (or a clearly structured draft) per requester decision.
- Acceptance criteria:
  - [ ] terms.html contains real/approved Terms of Use content (no "Placeholder terms of use..." left) OR a clearly labeled draft with agreed sections; back link to app remains.
  - [ ] "Terms of use" navigation link is present and working from app entry points that exist today (footer in index.html and monitor-tailadmin/index.html) and navigates to /terms.html.
  - [ ] Verification evidence recorded (commands + observed output) for link presence and terms.html content checks.
- Plan:
  - Triage: Type set to BUG (title "Fix the Terms of Use page"; ACs: add content + nav link working). Classification evidence: planner decision from card context (goal/title/ACs); no Laya/Jev tool call available in this edit step recorded beyond reasoning.
  - Current facts (observed):
    - `terms.html` exists as placeholder ("Placeholder terms of use for Kanban Monitor. Replace with legal review before production.") with link back to `/index.html`.
    - Root `index.html` footer has `<a href="/terms.html">Terms of use</a>`; head includes manifest/apple-touch-icon.
    - `monitor-tailadmin/index.html` (source) has same footer link and head tags.
    - `sw.js` CACHE `kanban-v103`, SHELL includes manifest/icons; terms.html is a navigable doc (fetch logic serves docs). `Dockerfile` copies `terms.html`; `docker-compose.yml` mounts `terms.html:ro`.
    - No "Terms" references in `monitor-tailadmin/src` found.
  - Steps (concrete):
    1. Resolve content (material unknown): obtain final/approved Terms text OR agree on a clearly labeled structured draft (Intro, Acceptance, Use, Responsibilities, IP, Disclaimers, Liability, Changes, Contact). Record decision in Implementation notes.
    2. Verify/fix navigation link (AC): confirm footer links in `index.html` and `monitor-tailadmin/index.html` point to `/terms.html` and load. Do not add other nav links unless confirmed in scope (Questions Q2).
    3. Update `terms.html` with agreed content; keep static HTML, readable layout, retain back link to `/index.html`.
    4. If content changes meaningfully, bump `sw.js` CACHE (e.g. `kanban-v103` -> `kanban-v104`) and note in Implementation notes. Only touch `Dockerfile`/`docker-compose.yml` if files added/moved (not expected).
    5. Verification (scope-matched): (a) load `/terms.html`: title/content present, placeholder removed or replaced per decision. (b) click footer "Terms of use" from app entry pages: navigates to terms.html. (c) quick mobile sanity: no horizontal scroll on terms.html at ~390px. Provide commands+observed output.
  - Risks:
    - Legal accuracy: replacing placeholder without approved text is risky; assume draft/TODOs allowed only if requester confirms.
    - Scope creep: adding links elsewhere not requested.
    - Stale cache: old terms served if CACHE not bumped after content change.
  - Out of scope:
    - Legal review/approval, i18n, PDF/versioning, adding Terms links beyond existing footer unless explicitly approved.
- Questions:
  - [Q1] What Terms of Use content should be used? | Options: paste final legal text now / use structured draft with TODOs for legal review / other (specify) | Type: radio
  - [Q2] Should the "Terms of use" link appear anywhere besides the existing footer (index.html and monitor-tailadmin/index.html)? | Options: footer only (current) / also add to header/nav in Vue app / other (specify) | Type: radio
- Challenger verdict: approve (auto-sweep): - **Verdict:** approve - **Must fix:** none - **Cheaper alternative:** none (static HTML edit + existing footer links; no new components) - **Questions to ask user:** none (Q1/Q2 already captured on card) Verdict: approve
- Implementation notes: (filled by Editor)
  - Decision (Q1 "you fill it"): replaced placeholder with a clearly labeled structured draft (Acceptance, Use, Responsibilities, IP, Disclaimers, Liability, Changes, Contact) with effective date 2026-12-04 and "Draft for review" notice. No "Placeholder terms of use..." remains.
  - Decision (Q2 "footer only, then going back should land on root"): kept Terms link only in existing footers (`index.html`, `monitor-tailadmin/index.html` -> `/terms.html`); terms page back link points to `/` (root). No other nav links added.
  - Changes: rewrote `terms.html` (static HTML, readable/mobile-safe layout, viewport meta, max-width only). Bumped `sw.js` CACHE `kanban-v104` -> `kanban-v105`. No Dockerfile/docker-compose changes (terms.html already copied/mounted).
  - Check (content/link, 2026-12-04): `grep` confirmed NO_PLACEHOLDER; back links `href="/"` at terms.html:21,55; footer links present in index.html:25 and monitor-tailadmin/index.html:23; sw.js CACHE=kanban-v105.
  - Check (served, container running via bind mounts; `docker compose up --build` failed in this shell: missing docker-credential-osxkeychain, `docker compose up -d` reported "Container kanban-monitor Running"): `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/` => `200`; `curl -s http://localhost:8080/terms.html | grep ...` showed "Back to app" (href=/), "Draft for review", "Acceptance of Terms" and no placeholder; `curl -s http://localhost:8080/sw.js | grep kanban-v105` => `const CACHE = "kanban-v105";`; `curl -s http://localhost:8080/index.html | grep "Terms of use"` => footer link present.
  - Mobile sanity (static): viewport meta present; only `max-width: 720px` (no fixed widths/min-width/overflow traps). Not browser-MCP verified (no interactive UI behavior; static doc).
- Review findings: approve (auto-sweep): on notes (content/link checks and served checks summarized with commands/observed outputs). `sw.js` shows `CACHE = "kanban-v105"` (noted). **Missing tests:** n/a (non-testable change: static HTML/content and footer links; no unit-testable logic introduced). **Delegated to:** none Verdict: approve
- Done: 2026-12-05 auto-approved by kanban-reviewer
- Answers:

  - [Q1] you fill it
  - [Q2] footer only, then going back should land on root