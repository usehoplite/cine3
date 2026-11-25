import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { constants, createReadStream } from 'node:fs'
import { access, mkdir, mkdtemp, rename, rm, stat } from 'node:fs/promises'
import { homedir, release } from 'node:os'
import { basename, delimiter, dirname, isAbsolute, join, resolve } from 'node:path'
import { promisify } from 'node:util'

const run = promisify(execFile)
const releaseBase = 'https://github.com/NatronGitHub/Natron/releases/download'
const stable = 'v2.5.0'
const windows = process.platform === 'win32'

function systemCommand(name) {
  if (!windows) return name
  return join(process.env.SystemRoot || process.env.WINDIR, 'System32', name + '.exe')
}

const builds = {
  'linux-x64': [stable, 'Natron-2.5.0-Linux-x86_64-no-installer.tar.xz', '1b423f983e89f6e3811fdabcf08caced3367ca24568dfdfe48a3a86c1ae95fa1'],
  'win32-x64': [stable, 'Natron-2.5.0-Windows-x86_64.zip', 'caed0b649ff2515b963f0b4fc009eb451a41d8ba3d6e5d4260253dd9e104c517'],
  'darwin-x64': [stable, 'Natron-2.5.0-macOS12-x86_64.dmg', 'aa31fb6963344c281b53ca6e93823885e09f7d115ed5cc311abb833de4647537'],
  'darwin-x64-legacy': [stable, 'Natron-2.5.0-macOS1015-x86_64.dmg', '1637d3391243350e1cd70effca10fde69f678fd81576f77ffaf6c3dc32542311'],
  'darwin-arm64': ['v2.6.0-alpha1', 'Natron-RB-2.6-202305220414-dc73d01-macOS12-arm64.dmg', '6ff85d4c0a0d92b0ca99845c085801827e4bfab4aa9f747d048d3b237c285026'],
}

async function executable(directory, name) {
  const file = join(directory, windows ? `${name}.exe` : name)
  try {
    await access(file, constants.X_OK)
    return (await stat(file)).isFile() ? file : undefined
  } catch (error) {
    if (['ENOENT', 'ENOTDIR', 'EACCES'].includes(error.code)) return undefined
    throw error
  }
}

async function findTools(directories) {
  for (const directory of new Set(directories)) {
    const [Natron, NatronRenderer] = await Promise.all([
      executable(directory, 'Natron'),
      executable(directory, 'NatronRenderer'),
    ])
    if (Natron && NatronRenderer) {
      const python = await executable(directory, 'natron-python') ?? await executable(join(directory, 'bin'), 'natron-python')
      return python ? { Natron, NatronRenderer, 'natron-python': python } : { Natron, NatronRenderer }
    }
  }
}

function installationDirectories(root) {
  const directories = [root, join(root, 'bin')]
  if (process.platform === 'darwin') {
    directories.push(join(root, 'Contents', 'MacOS'), join(root, 'Natron.app', 'Contents', 'MacOS'))
  }
  if (process.platform === 'linux' && basename(root) === 'bin') directories.unshift(dirname(root))
  return directories
}

function systemDirectories() {
  const roots = []
  if (process.platform === 'darwin') {
    roots.push(join(homedir(), 'Applications', 'Natron.app'), '/Applications/Natron.app')
  } else if (windows) {
    for (const prefix of [process.env.ProgramFiles, process.env.LOCALAPPDATA].filter(Boolean)) {
      roots.push(join(prefix, 'INRIA', 'Natron-2.5.0'), join(prefix, 'Natron'), join(prefix, 'Natron-2.5.0'))
    }
  } else {
    roots.push('/opt/Natron2', '/opt/Natron', '/opt/Natron-2.5.0')
  }
  const directories = roots.flatMap(installationDirectories)
  for (const entry of (process.env.PATH ?? '').split(delimiter).filter(isAbsolute)) {
    const directory = resolve(entry)
    if (basename(dirname(directory)).toLowerCase() === '.cine3' && basename(directory).toLowerCase() === 'bin') continue
    if (process.platform === 'linux' && basename(directory) === 'bin') directories.push(dirname(directory))
    directories.push(directory)
  }
  return directories
}

async function selectBuild() {
  let arch = process.arch
  if (process.platform === 'darwin' && arch === 'x64') {
    const result = await run('/usr/sbin/sysctl', ['-in', 'hw.optional.arm64'])
    if (result.stdout.trim() === '1') arch = 'arm64'
  }
  if (windows && arch === 'arm64' && Number(release().split('.')[2]) >= 22000) arch = 'x64'
  let key = `${process.platform}-${arch}`
  if (process.platform === 'darwin' && Number.parseInt(release(), 10) < 21) key += '-legacy'
  if (!builds[key]) {
    throw new Error(`No managed Natron build for ${key}. Set CINE3_NATRON_DIR to an existing installation with Natron and NatronRenderer.`)
  }
  return builds[key]
}

function dataDirectory() {
  if (windows) return process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local')
  if (process.platform === 'darwin') return join(homedir(), 'Library', 'Application Support')
  if (process.env.XDG_DATA_HOME && isAbsolute(process.env.XDG_DATA_HOME)) return process.env.XDG_DATA_HOME
  return join(homedir(), '.local', 'share')
}

async function expand(archive, stage, filename) {
  if (!filename.endsWith('.dmg')) {
    await run(systemCommand('tar'), ['-xf', archive, '-C', stage])
    return join(stage, filename.replace(/\.(tar\.xz|zip)$/, ''))
  }
  const mount = join(stage, 'mount')
  const payload = join(stage, 'payload')
  await mkdir(mount)
  await mkdir(payload)
  await run('/usr/bin/hdiutil', ['attach', '-readonly', '-nobrowse', '-mountpoint', mount, archive])
  try {
    await run('/usr/bin/ditto', [join(mount, 'Natron.app'), join(payload, 'Natron.app')])
  } finally {
    try {
      await run('/usr/bin/hdiutil', ['detach', mount])
    } catch {
      await run('/usr/bin/hdiutil', ['detach', '-force', mount])
    }
  }
  return payload
}

export async function ensureNatron() {
  if (process.env.CINE3_NATRON_DIR) {
    const root = resolve(process.env.CINE3_NATRON_DIR)
    const tools = await findTools(installationDirectories(root))
    if (tools) return tools
    throw new Error(`CINE3_NATRON_DIR has no executable Natron and NatronRenderer pair at ${root}`)
  }
  const existing = await findTools(systemDirectories())
  if (existing) return existing

  const [tag, filename, digest] = await selectBuild()
  const root = join(dataDirectory(), 'cine3', 'natron')
  const destination = join(root, digest)
  const installed = await findTools(installationDirectories(destination))
  if (installed) return installed

  await mkdir(root, { recursive: true })
  const stage = await mkdtemp(join(root, '.install-'))
  try {
    const archive = join(stage, filename)
    process.stderr.write(`Downloading ${filename}\n`)
    await run(systemCommand('curl'), [
      '--fail', '--silent', '--show-error', '--location', '--retry', '3',
      '--output', archive, `${releaseBase}/${tag}/${filename}`,
    ])
    const hash = createHash('sha256')
    for await (const bytes of createReadStream(archive)) hash.update(bytes)
    if (hash.digest('hex') !== digest) throw new Error(`SHA-256 mismatch for ${filename}`)
    const payload = await expand(archive, stage, filename)
    if (!await findTools(installationDirectories(payload))) throw new Error(`Missing native executables in ${filename}`)
    try {
      await rename(payload, destination)
    } catch (error) {
      const winner = await findTools(installationDirectories(destination))
      if (winner) return winner
      throw error
    }
    return await findTools(installationDirectories(destination))
  } finally {
    await rm(stage, { recursive: true, force: true, maxRetries: 3 })
  }
}
