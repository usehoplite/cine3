import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { access, readFile, stat } from 'node:fs/promises'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'

const run = promisify(execFile)
const mergeScript = fileURLToPath(new URL('../.agents/skills/blender-grading/scripts/merge_ocio.py', import.meta.url))

export async function ensureProjectOCIO(project, blender) {
  const binary = await stat(blender)
  const revision = createHash('sha256').update(blender).update(String(binary.mtimeMs))
    .update(String(binary.size)).update(await readFile(mergeScript)).digest('hex').slice(0, 16)
  const directory = join(project, '.cine3', 'ocio', revision)
  const config = join(directory, 'config.ocio')
  try {
    await access(config)
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
    const env = { ...process.env, PWD: project }
    delete env.OCIO
    try {
      await run(blender, ['-b', '--factory-startup', '--python-exit-code', '1', '-P', mergeScript, '--', directory],
        { cwd: project, env, timeout: 120000, windowsHide: true })
    } catch (cause) {
      throw new Error('Could not generate the Blender camera config\n' + (cause.stderr || cause.stdout || cause.message), { cause })
    }
    await access(config)
  }
  return config
}

export function blenderEnvironment(project, ocio) {
  const env = { ...process.env, PWD: project }
  if (!env.OCIO || env.OCIO === env.CINE3_PROJECT_OCIO) env.OCIO = ocio
  env.CINE3_PROJECT_OCIO = ocio
  return env
}
