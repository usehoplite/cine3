#!/usr/bin/env node
import path from 'node:path'
import { ensureMacTools } from '../lib/mac-tools.mjs'
import { ensureArgyll } from '../lib/argyll.mjs'
import { ensureBlender, verifyEevee } from '../lib/blender.mjs'
import { ensureFFmpeg } from '../lib/ffmpeg.mjs'
import { ensureMeasurement, ensureMediaInfo, ensurePost } from '../lib/measurement.mjs'
import { ensureBlenderMcp } from '../lib/mcp-install.mjs'
import { ensureProjectOCIO } from '../lib/ocio.mjs'
import { initializeProject, prepareProject } from '../lib/project.mjs'

try {
  if (process.platform !== 'darwin' || process.arch !== 'arm64') throw new Error('Cine3 requires an Apple silicon Mac.')
  if (process.argv.length > 2) throw new Error('Run cine3-init without arguments to initialize the project.')
  const scratch = await prepareProject(process.cwd())
  const tools = path.join(scratch, '.cine3', 'tools')
  const mac = await ensureMacTools(tools)
  const [blender, ffmpeg, measurement, display] = await Promise.all([
    process.env.CINE3_BLENDER_DIR ? ensureBlender(tools) : mac.blender,
    ensureFFmpeg(tools),
    process.env.CINE3_MEASUREMENT_DIR ? ensureMeasurement(tools) : mac.measurement,
    ensureArgyll(tools),
  ])
  await verifyEevee(blender.blender)
  const [ocio, mcp, mediaInfo] = await Promise.all([
    ensureProjectOCIO(scratch, blender.blender), ensureBlenderMcp(mac.measurement.python), ensureMediaInfo(tools),
  ])
  const post = process.env.CINE3_POST_DIR ? await ensurePost(tools) : mac.post
  const skills = await initializeProject(scratch, { ...blender, ...ffmpeg, ...measurement, ...mediaInfo, ...display, ...post, ...mac.desktop }, ocio, mcp)
  console.log('Open this project in Codex: ' + path.dirname(scratch))
  console.log('Place picture and sound originals in raws/. Deliverables go in output/ as final_<number>.<format>.')
  console.log('Work in cinescratch/. Checkpoints: cinescratch/progress/status.md')
  console.log('Native executable paths: cinescratch/.cine3/tools.json')
  console.log('Activate the project shell in cinescratch/, then run cine3-mcp start or cine3-mcp start progress/shot.blend.')
  console.log('Codex skills in the project root under .agents/skills/: ' + skills.join(', '))
} catch (error) {
  console.error(error.message)
  process.exitCode = 1
}
