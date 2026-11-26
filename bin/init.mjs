#!/usr/bin/env node
import path from 'node:path'
import { ensureBlender } from '../lib/blender.mjs'
import { ensureFFmpeg } from '../lib/ffmpeg.mjs'
import { ensureMeasurement } from '../lib/measurement.mjs'
import { ensureProjectOCIO } from '../lib/ocio.mjs'
import { initializeProject, prepareProject } from '../lib/project.mjs'

try {
  if (process.argv.length > 2) throw new Error('Run cine3-init without arguments to initialize the project.')
  const scratch = await prepareProject(process.cwd())
  const tools = path.join(scratch, '.cine3', 'tools')
  const [blender, ffmpeg, measurement] = await Promise.all([
    ensureBlender(tools), ensureFFmpeg(tools), ensureMeasurement(tools),
  ])
  const ocio = await ensureProjectOCIO(scratch, blender.blender)
  const skills = await initializeProject(scratch, { ...blender, ...ffmpeg, ...measurement }, ocio)
  console.log('Open this project in Codex: ' + path.dirname(scratch))
  console.log('Place source footage in raws/. Final renders go in output/ as final_<number>.<format>.')
  console.log('Work in cinescratch/. Checkpoints: cinescratch/progress/status.md')
  console.log('Native executable paths: cinescratch/.cine3/tools.json')
  console.log('Codex skills in the project root under .agents/skills/: ' + skills.join(', '))
} catch (error) {
  console.error(error.message)
  process.exitCode = 1
}
