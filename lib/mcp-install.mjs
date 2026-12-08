import { execFile } from 'node:child_process'
import { access } from 'node:fs/promises'
import { promisify } from 'node:util'

const run = promisify(execFile)

export async function ensureBlenderMcp(python) {
  const { stdout } = await run(python, ['-I', '-c', [
    'from blender_mcp.server import main',
    'from blender_mcp.addon_manager import get_bundled_addon_path',
    'print(get_bundled_addon_path())',
  ].join('\n')])
  const addon = stdout.trim()
  await access(addon)
  return { python, addon }
}
