#!/usr/bin/env node
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

if (process.platform !== 'darwin') {
  console.error('Cine3 requires an Apple silicon Mac')
  process.exitCode = 1
} else {
  const script = fileURLToPath(new URL('./setup.sh', import.meta.url))
  const result = spawnSync('/bin/sh', [script, ...process.argv.slice(2)], { stdio: 'inherit' })
  if (result.error) console.error(result.error.message)
  process.exitCode = result.status ?? 1
}
