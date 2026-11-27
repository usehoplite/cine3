import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { access, mkdir, mkdtemp, readFile, rename, rm, stat, writeFile } from 'node:fs/promises'
import { basename, join } from 'node:path'
import { promisify } from 'node:util'
import { installDistribution } from './distribution.mjs'

const run = promisify(execFile)
const version = '2.3.3'
const wheel = 'https://files.pythonhosted.org/packages/a8/8f/308d91fa759536a300b63861521927b5505703f581e078f2860106c856d5/mcp_for_blender-2.3.3-py3-none-any.whl'
const wheelHash = 'ca06b6be4534859648970986b49f53d8a506355d8771adb9efba7eccfb9fa869'
const pip = {
  tool: 'pip',
  name: 'pip-26.1.2.zip',
  url: 'https://files.pythonhosted.org/packages/5d/95/6b5cb3461ea5673ba0995989746db58eb18b91b54dbf331e72f569540946/pip-26.1.2-py3-none-any.whl',
  sha256: '382ff9f685ee3bc25864f820aa50505825f10f5458ffff07e30a6d96e5715cab',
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
