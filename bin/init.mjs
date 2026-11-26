#!/usr/bin/env node
import { ensureBlender } from '../lib/blender.mjs'
import { ensureFFmpeg } from '../lib/ffmpeg.mjs'
import { ensureMeasurement } from '../lib/measurement.mjs'
import { ensureProjectOCIO } from '../lib/ocio.mjs'
import { initializeProject } from '../lib/project.mjs'

try {
  if (process.argv.length > 2) throw new Error('Run cine3-init without arguments to initialize the project. Launch Blender directly using the path in .cine3/tools.json.')
  const [blender, ffmpeg, measurement] = await Promise.all([ensureBlender(), ensureFFmpeg(), ensureMeasurement()])
  const project = process.cwd()
  const ocio = await ensureProjectOCIO(project, blender.blender)
  const skills = await initializeProject(project, { ...blender, ...ffmpeg, ...measurement }, ocio)
  console.log('Open Codex in this project directory and tell it what to do.')
  console.log('Checkpoints: progress/status.md')
  console.log('Native executable paths: .cine3/tools.json')
  console.log('Project skills: ' + skills.join(', '))
} catch (error) {
  console.error(error.message)
  process.exitCode = 1
}
