- Archived: yes
- Done at: 2026-12-03T08:23:19.859342+00:00
- First challenged by: kanban-challenger
- First challenged at: 2026-12-03T07:51:00.343233+00:00
- Picked up by: kanban-planner
- Picked up at: 2026-12-03T07:42:41.884005+00:00
# T-007 - Ticket Preview

- State: Done
- Type:
- Trigger:
- Hold: 
- Owner chain: Planner
- Planner runs: 3
- Challenger runs: 2
- Auto rounds: 6
- Last: reviewer
- Goal: Add icon button to preview the ticket on modal
- Acceptance criteria:
  - [ ] icon button for preview
  - [ ] show modal
  - [ ] show complete details
  - [ ] only the modal body is scrollable
- Questions:
  - [Q1] Should the preview modal fetch the full task .md file for plan/notes, or should sync-board.py be extended to include Plan and Implementation notes in board.json?
- Plan: (filled by Planner)
  1. Reuse existing <dialog id="taskDlg"> markup pattern in board.html; add a separate preview dialog (or reuse with a `previewTask` ref) — no new component files, no JS focus-trap library (challenger must-fix).
  2. Add an eye/preview icon button in the ticket card action area; on click set `previewTask` to the clicked task and open the dialog (`showModal()`), mirroring openTask/closeTask.
  3. Modal renders only task-ticket details already in board.json: id, title, state, goal, owner chain, ACs, verdict/review summaries if present. No fetch of the .md file and no sync-board.py changes (per Q1 answer: task-ticket specific details only).
  4. Modal layout: fixed header + footer, body `overflow-y-auto` with `max-h-[70vh]` (or viewport) so only the body scrolls; lock page scroll while open; close via X and backdrop click; rely on native focus/tabindex (no focus-trap library).
  5. Reset `previewTask` on close.
  Files to touch: board.html (card icon button, preview dialog markup, `previewTask` state + open/close handlers, body scroll lock).
  Risks: modal scroll leaking to page; missing details if partial data. Mitigate with body scroll lock and rendering whatever fields exist (guarded v-if).
  Out of scope: editing ticket from modal, attachments, print, fetching full .md, changing sync-board.py.
- Challenger verdict: approve (auto-sweep): Verdict: approve
- Implementation notes: Added eye icon button on each card, preview dialog with task details, body scrollable (max-h 70vh), body scroll lock, backdrop close. Check: python3 -m py_compile not applicable; node syntax check via node --check not applicable (HTML). Verified file parses as HTML via python html.parser.
- Review findings: approve (auto-sweep): oard.html`: eye-icon preview button on each card, `previewDlg` modal with task details (id, title, state, goal, owner chain, ACs, verdict/review), body-only scroll (`overflow-y-auto` + `max-height:70vh` with fixed header/footer), and page scroll lock on open. HTML structure intact. Verdict: approve
- Done: 2026-12-03 auto-approved by kanban-reviewer
- Answers:

  - [Q1] the preview modal is task ticket specific, just show only the ticket details
- Updated at: 2026-12-04T15:10:53.444796+00:00
