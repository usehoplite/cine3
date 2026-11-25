import { homedir, release } from 'node:os'
import { basename, dirname, join, resolve } from 'node:path'
import { executable, installDistribution, nativeArch, pathDirectories } from './distribution.mjs'

const releaseBase = 'https://github.com/NatronGitHub/Natron/releases/download'
const stable = 'v2.5.0'
const windows = process.platform === 'win32'

const builds = {
  'linux-x64': [stable, 'Natron-2.5.0-Linux-x86_64-no-installer.tar.xz', '1b423f983e89f6e3811fdabcf08caced3367ca24568dfdfe48a3a86c1ae95fa1'],
  'win32-x64': [stable, 'Natron-2.5.0-Windows-x86_64.zip', 'caed0b649ff2515b963f0b4fc009eb451a41d8ba3d6e5d4260253dd9e104c517'],
  'darwin-x64': [stable, 'Natron-2.5.0-macOS12-x86_64.dmg', 'aa31fb6963344c281b53ca6e93823885e09f7d115ed5cc311abb833de4647537'],
  'darwin-x64-legacy': [stable, 'Natron-2.5.0-macOS1015-x86_64.dmg', '1637d3391243350e1cd70effca10fde69f678fd81576f77ffaf6c3dc32542311'],
  'darwin-arm64': ['v2.6.0-alpha1', 'Natron-RB-2.6-202305220414-dc73d01-macOS12-arm64.dmg', '6ff85d4c0a0d92b0ca99845c085801827e4bfab4aa9f747d048d3b237c285026'],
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
  for (const directory of pathDirectories()) {
    if (process.platform === 'linux' && basename(directory) === 'bin') directories.push(dirname(directory))
    directories.push(directory)
  }
  return directories
}

async function selectBuild() {
  let arch = await nativeArch()
  if (windows && arch === 'arm64' && Number(release().split('.')[2]) >= 22000) arch = 'x64'
  let key = `${process.platform}-${arch}`
  if (process.platform === 'darwin' && Number.parseInt(release(), 10) < 21) key += '-legacy'
  if (!builds[key]) {
    throw new Error(`No managed Natron build for ${key}. Set CINE3_NATRON_DIR to an existing installation with Natron and NatronRenderer.`)
  }
  return builds[key]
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
  return installDistribution({
    tool: 'natron',
    name: filename,
    url: `${releaseBase}/${tag}/${filename}`,
    sha256: digest,
    folder: filename.replace(/\.(tar\.xz|zip)$/, ''),
    app: filename.endsWith('.dmg') ? 'Natron.app' : undefined,
  }, root => findTools(installationDirectories(root)))
}
