#!/usr/bin/env node
const { spawnSync } = require('node:child_process');
const { join } = require('node:path');
const result = spawnSync('python3', [
  '-I', '-S', '-B', join(__dirname, '..', 'product', 'cli.py'), ...process.argv.slice(2)
], { stdio: 'inherit' });
if (result.error) {
  console.error('wellcut requires python3 (3.11 or newer) on PATH.');
  process.exitCode = 1;
} else {
  process.exitCode = result.status ?? 1;
}
