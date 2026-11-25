#!/usr/bin/env node
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import { ensureBlender } from '../lib/blender.mjs'
import { ensureFFmpeg } from '../lib/ffmpeg.mjs'
import { ensureNatron } from '../lib/natron.mjs'
import { ensureMeasurement } from '../lib/measurement.mjs'
import { initializeProject, natronEnvironment } from '../lib/project.mjs'

try {
  const [natron, ffmpeg, blender, measurement] = await Promise.all([ensureNatron(), ensureFFmpeg(), ensureBlender(), ensureMeasurement()])
  const { skills, settings } = await initializeProject(process.cwd(), natron, ffmpeg, blender, measurement)
  const args = process.argv.slice(2)
  if (args.length) {
    const renderer = spawn(natron.NatronRenderer, args, { stdio: 'inherit', env: natronEnvironment(settings) })
    const forward = signal => {
      if (renderer.exitCode === null && renderer.signalCode === null) renderer.kill(signal)
    }
    const interrupt = () => forward('SIGINT')
    const terminate = () => forward('SIGTERM')
    process.on('SIGINT', interrupt)
    process.on('SIGTERM', terminate)
    const [code, signal] = await once(renderer, 'exit')
    process.off('SIGINT', interrupt)
    process.off('SIGTERM', terminate)
    if (signal) process.kill(process.pid, signal)
    else process.exitCode = code
  } else {
    console.log('Open Codex in this project directory and tell it what to do.')
    console.log('Checkpoints: progress/status.md')
    console.log('Executable paths: .cine3/tools.json')
    console.log('Project skills: ' + skills.join(', '))
  }
} catch (error) {
  console.error(error.message)
  process.exitCode = 1
}
