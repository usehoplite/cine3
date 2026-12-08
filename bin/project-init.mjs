#!/usr/bin/env node
import path from 'node:path'
import { styleText } from 'node:util'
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
  await initializeProject(scratch, { ...blender, ...ffmpeg, ...measurement, ...mediaInfo, ...display, ...post, ...mac.desktop }, ocio, mcp)
  console.log(`      ++++++++++++    +++++++    ++++++++++++      +++++++++++++++   ++++++++++++
     ++++++++++++++   +++++++   ++++++++++++++    ++++++++++++++++  ++++++++++++++
    ++++++++++++++++ ++++++++ +++++++++++++++++  ++++++++++++++++  +++++++++++++++
   +++++++++++++++++ +++++++  +++++++++++++++++ +++++++++++++++++ ++++++++++++++++
   +++++++++++++++++ +++++++  +++++++++++++++++ +++++++++++++++++ ++++++++++++++++
   +++++++++++++++++ +++++++  ++++++++++++++++  +++++++++++++++++ ++++++++++++++++
   ++++++++++++++++ ++++++++ +++++++++++++++++  ++++++++++++++++ +++++++++++++++++
  ++++++++  +++++++ +++++++  +++++++   +++++++  +++++++          ++++++++  +++++++
  ++++++++  +++++++ +++++++  +++++++  ++++++++ ++++++++                    +++++++
  +++++++   +++++++ +++++++  +++++++  +++++++  +++++++++++++++++          ++++++++
  +++++++           +++++++ ++++++++  +++++++  +++++++++++++++++    ++++++++++++
  +++++++          ++++++++ +++++++   +++++++  ++++++++++++++++     +++++++++++
 ++++++++          +++++++  +++++++  ++++++++ +++++++++++++++++    +++++++++++
 +++++++           +++++++  +++++++  +++++++  +++++++++++++++++    ++++++++++++
 +++++++           +++++++  +++++++  +++++++  +++++++++++++++++    ++++++++++++
 +++++++  +++++++ ++++++++ ++++++++  +++++++  +++++++++++++++++          +++++++
++++++++  +++++++ +++++++  +++++++   +++++++  +++++++                    +++++++
+++++++   +++++++ +++++++  +++++++  ++++++++ ++++++++          +++++++  ++++++++
+++++++++++++++++ +++++++  +++++++  +++++++  +++++++++++++++++ +++++++++++++++++
+++++++++++++++++ +++++++ ++++++++  +++++++  ++++++++++++++++++++++++++++++++++
++++++++++++++++ +++++++  +++++++   +++++++  ++++++++++++++++ +++++++++++++++++
++++++++++++++++ +++++++  +++++++  ++++++++ +++++++++++++++++ +++++++++++++++++
++++++++++++++++ +++++++  +++++++  +++++++   ++++++++++++++++ ++++++++++++++++
++++++++++++++   +++++++  +++++++  +++++++   ++++++++++++++++  ++++++++++++++
 ++++++++++++   ++++++++ ++++++++  +++++++    ++++++++++++++    ++++++++++++
`)
  console.log(styleText('bold', [
    'Done!',
    'Drop raw files into ./raws/',
    'Then run Codex, Claude, Hoplite or another local harness inside this directory (yes, the one you installed cine3 into)',
    'And away you go!',
  ].join('\n\n')))
} catch (error) {
  console.error(error.message)
  process.exitCode = 1
}
