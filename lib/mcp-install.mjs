import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { access, mkdir, mkdtemp, readFile, rename, rm, stat, writeFile } from 'node:fs/promises'
import { basename, join } from 'node:path'
import { promisify } from 'node:util'
import { installDistribution } from './distribution.mjs'

const run = promisify(execFile)
const version = '2.5.0'
const wheel = 'https://files.pythonhosted.org/packages/d5/1d/10f2dd57a7a64aef614d882a55990aa23f461ad015ae43f7cb5da95cbd44/mcp_for_blender-2.5.0-py3-none-any.whl'
const wheelHash = '920a31d3b734cd33bfe61c2c69a1b9e608e7722099af7840ad4c6d3de25dd757'
const pip = {
  tool: 'pip',
  name: 'pip-26.3.zip',
  url: 'https://files.pythonhosted.org/packages/07/25/ee8c38ae72d66b844ce8eb9711ba905dba21ca1a8a0c960057c41cd23337/pip-26.3-py3-none-any.whl',
  sha256: 'f3b60b20ffaadd4415ed7957212a38ac63fa4c5fa375bd0f4a797777940fad13',
}
const options = { windowsHide: true, maxBuffer: 8 * 1024 * 1024 }

async function pipRunner(directory) {
  const runner = join(directory, 'pip', '__pip-runner__.py')
  try {
    await access(runner)
    return runner
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
  }
}

function venvPython(directory) {
  return process.platform === 'win32' ? join(directory, 'Scripts', 'python.exe') : join(directory, 'bin', 'python')
}

async function inspectEnvironment(directory) {
  const python = venvPython(directory)
  const { stdout } = await run(python, ['-I', '-X', 'utf8', '-c', [
    'from importlib.resources import files',
    'from importlib.metadata import version',
    'from blender_mcp.server import main',
    'import sys',
    'if version("mcp-for-blender") != sys.argv[1]: raise SystemExit("Unexpected MCP for Blender version")',
    'print(files("blender_mcp").joinpath("bundled", "addon.py"))',
  ].join('\n'), version], options)
  const addon = stdout.trim()
  await access(addon)
  return { python, addon }
}

export async function ensureBlenderMcp(toolsDirectory, nativePython) {
  const binary = await stat(nativePython)
  const revision = createHash('sha256').update(wheelHash).update(nativePython)
    .update(String(binary.mtimeMs)).update(String(binary.size)).digest('hex').slice(0, 16)
  const root = join(toolsDirectory, 'mcp-for-blender', revision)
  const pointer = join(root, 'current')
  try {
    const name = await readFile(pointer, 'utf8')
    if (/^env-[a-zA-Z0-9]+$/.test(name)) return await inspectEnvironment(join(root, name))
  } catch (error) {
    if (error.code !== 'ENOENT') process.stderr.write('Rebuilding the project MCP for Blender environment\n')
  }

  const runner = await installDistribution(toolsDirectory, pip, pipRunner)
  await mkdir(root, { recursive: true })
  const environment = await mkdtemp(join(root, 'env-'))
  try {
    process.stderr.write('Installing MCP for Blender ' + version + '\n')
    await run(nativePython, ['-I', '-m', 'venv', '--without-pip', environment], options)
    await run(venvPython(environment), ['-I', runner, '--isolated', '--disable-pip-version-check', '--no-input',
      'install', wheel + '#sha256=' + wheelHash], options)
    const installed = await inspectEnvironment(environment)
    const next = join(environment, 'current')
    await writeFile(next, basename(environment))
    await rename(next, pointer)
    return installed
  } catch (error) {
    await rm(environment, { recursive: true, force: true, maxRetries: 3 })
    throw new Error('Could not provision MCP for Blender with ' + nativePython + '\n' +
      (error.stderr || error.message), { cause: error })
  }
}
