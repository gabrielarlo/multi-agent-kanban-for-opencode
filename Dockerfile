FROM python:3.12-alpine

WORKDIR /app
COPY index.html manifest.webmanifest sw.js projects.json sessions.json models.json VERSION AGENTS.md server.py tickets.py notify.wav terms.html ./
COPY assets ./assets
COPY icons ./icons
COPY kanban ./kanban
COPY scripts ./scripts

ENV PORT=8080 PROJECTS_ROOT=/projects
EXPOSE 8080
CMD ["python", "server.py"]