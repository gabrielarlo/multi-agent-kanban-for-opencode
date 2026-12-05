FROM python:3.12-alpine

WORKDIR /app
COPY index.html manifest.webmanifest sw.js projects.json sessions.json models.json VERSION AGENTS.md server.py tickets.py notify.wav terms.html ./
COPY assets ./assets
COPY icons ./icons
COPY kanban ./kanban
COPY scripts ./scripts
COPY docs ./docs

# fail fast if the shell references a missing hashed asset (prevents stale deploy)
RUN python3 -c "import re, pathlib, sys; idx=pathlib.Path('index.html').read_text(); m=re.search(r'/assets/(index-[^\"]+\.js)', idx); assert m, 'no hashed js in index.html'; assert (pathlib.Path('assets')/m.group(1)).exists(), f\"missing {m.group(1)}\"; print('assets ok:', m.group(1))"

ENV PORT=8080 PROJECTS_ROOT=/projects
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --retries=3 CMD wget -qO- http://127.0.0.1:8080/api/sweep-status || exit 1
CMD ["python", "server.py"]