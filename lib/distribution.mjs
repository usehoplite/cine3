import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { constants, createReadStream } from 'node:fs'
import { access, mkdir, mkdtemp, rename, rm, stat } from 'node:fs/promises'
import { homedir } from 'node:os'
import { delimiter, isAbsolute, join, resolve, sep } from 'node:path'
import { promisify } from 'node:util'

const run = promisify(execFile)
const windows = process.platform === 'win32'

function systemCommand(name) {
  if (!windows) return name
  return join(process.env.SystemRoot || process.env.WINDIR, 'System32', name + '.exe')
}

export async function executable(directory, name) {
  const file = join(directory, windows ? name + '.exe' : name)
  try {
    await access(file, constants.X_OK)
    return (await stat(file)).isFile() ? file : undefined
  } catch (error) {
    if (['ENOENT', 'ENOTDIR', 'EACCES'].includes(error.code)) return undefined
    throw error
  }
}

export function pathDirectories() {
  const projectTools = sep + join('.cine3', 'tools') + sep
  const oldLaunchers = sep + join('.cine3', 'bin') + sep
  const oldTools = join(dataDirectory(), 'cine3').toLowerCase() + sep
  return (process.env.PATH ?? '').split(delimiter).filter(isAbsolute).map(entry => resolve(entry))
    .filter(dir => {
      const path = dir.toLowerCase() + sep
      return !path.includes(projectTools) && !path.endsWith(oldLaunchers) && !path.startsWith(oldTools)
    })
}

export async function nativeArch() {
  if (windows) {
    const arch = (process.env.PROCESSOR_ARCHITEW6432 || process.env.PROCESSOR_ARCHITECTURE || '').toUpperCase()
    if (arch === 'ARM64') return 'arm64'
    if (arch === 'AMD64') return 'x64'
  }
  if (process.platform === 'darwin' && process.arch === 'x64') {
    const result = await run('/usr/sbin/sysctl', ['-in', 'hw.optional.arm64'])
    if (result.stdout.trim() === '1') return 'arm64'
  }
  return process.arch
}

function dataDirectory() {
  if (windows) return process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local')
  if (process.platform === 'darwin') return join(homedir(), 'Library', 'Application Support')
  if (process.env.XDG_DATA_HOME && isAbsolute(process.env.XDG_DATA_HOME)) return process.env.XDG_DATA_HOME
  return join(homedir(), '.local', 'share')
}

async function expand(archive, stage, { folder, app }) {
  const payload = join(stage, 'payload')
  await mkdir(payload)
  if (!app) {
    if (process.platform === 'linux' && archive.endsWith('.zip')) {
      await run('unzip', ['-oq', archive, '-d', payload])
    } else {
      await run(systemCommand('tar'), ['-xf', archive, '-C', payload])
    }
    return folder ? join(payload, folder) : payload
  }
  const mount = join(stage, 'mount')
  await mkdir(mount)
  await run('/usr/bin/hdiutil', ['attach', '-readonly', '-nobrowse', '-mountpoint', mount, archive])
  try {
    await run('/usr/bin/ditto', [join(mount, app), join(payload, app)])
  } finally {
    try {
      await run('/usr/bin/hdiutil', ['detach', mount])
    } catch {
      await run('/usr/bin/hdiutil', ['detach', '-force', mount])
    }
  }
  return payload
}

async function download(build, archive) {
  const urls = Array.isArray(build.url) ? build.url : [build.url]
  const errors = []
  for (const url of urls) {
    try {
      await run(systemCommand('curl'), [
        '--fail', '--silent', '--show-error', '--location', '--retry', '3',
        '--output', archive, url,
      ])
      const hash = createHash('sha256')
      for await (const bytes of createReadStream(archive)) hash.update(bytes)
      if (hash.digest('hex') !== build.sha256) throw new Error('SHA-256 mismatch for ' + url)
      return
    } catch (error) {
      errors.push(error.message)
    }
  }
  throw new Error(errors.join('\n'))
}

export async function installDistribution(toolsDirectory, build, discover) {
  const root = join(toolsDirectory, build.tool)
  const destination = join(root, build.sha256)
  const installed = await discover(destination)
  if (installed) return installed
  await mkdir(root, { recursive: true })
  const stage = await mkdtemp(join(root, '.install-'))
  try {
    const archive = join(stage, build.name)
    process.stderr.write('Downloading ' + build.name + '\n')
    await download(build, archive)
    const payload = await expand(archive, stage, build)
    if (!await discover(payload)) throw new Error('Missing native executables in ' + build.name)
    try {
      await rename(payload, destination)
    } catch (error) {
      const winner = await discover(destination)
      if (winner) return winner
      throw error
    }
    return await discover(destination)
  } finally {
    await rm(stage, { recursive: true, force: true, maxRetries: 3 })
  }
}
