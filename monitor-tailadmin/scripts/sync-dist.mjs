#!/usr/bin/env node
import { cpSync, mkdirSync, readFileSync, readdirSync, existsSync, writeFileSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const dist = join(root, 'dist');
const projRoot = join(root, '..');
const assetsDst = join(projRoot, 'assets');
if (!existsSync(join(dist, 'index.html'))) { console.error('dist/index.html missing'); process.exit(1); }
const idx = readFileSync(join(dist, 'index.html'), 'utf8');
const m = idx.match(/\/assets\/index-[^"]+\.js/);
if (m && !existsSync(join(dist, m[0].replace(/^\//, '')))) { console.error('hashed asset missing', m[0]); process.exit(1); }
mkdirSync(assetsDst, { recursive: true });
mkdirSync(join(assetsDst, 'assets'), { recursive: true });
cpSync(join(dist, 'index.html'), join(projRoot, 'index.html'));
cpSync(join(dist, 'index.html'), join(assetsDst, 'index.html'));
for (const name of readdirSync(join(dist, 'assets'))) {
  cpSync(join(dist, 'assets', name), join(assetsDst, name));
  try { cpSync(join(dist, 'assets', name), join(assetsDst, 'assets', name)); } catch {}
}
// auto-bump SW cache so stale shells are evicted on next load
try {
  const swPath = join(projRoot, 'sw.js');
  let sw = readFileSync(swPath, 'utf8');
  const cur = sw.match(/kanban-v(\d+)/);
  if (cur) {
    const next = `kanban-v${parseInt(cur[1], 10) + 1}`;
    sw = sw.replace(/kanban-v\d+/, next);
    writeFileSync(swPath, sw);
    console.log('sync-dist: bumped sw to', next);
  }
} catch (e) { console.warn('sw bump failed', e.message); }
console.log('sync-dist: copied', m?.[0] || 'assets');
