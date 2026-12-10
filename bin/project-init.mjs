#!/usr/bin/env node
import path from 'node:path'
import { printInstallMessage } from '../lib/install-message.mjs'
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
  let kinema
  if (process.env.CINE3_KINEMA === '1') {
    const server = URL.parse(process.env.KINEMA_SERVER ?? '')
    if (!['http:', 'https:'].includes(server?.protocol)) throw new Error('CINE3_KINEMA=1 needs KINEMA_SERVER set to your Kinema server URL.')
    kinema = server.origin
  }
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
  await initializeProject(scratch, { ...blender, ...ffmpeg, ...measurement, ...mediaInfo, ...display, ...post, ...mac.desktop }, ocio, mcp, kinema)
  printInstallMessage()
} catch (error) {
  console.error(error.message)
  process.exitCode = 1
}
