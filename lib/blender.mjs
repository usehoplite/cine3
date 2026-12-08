import { execFile } from 'node:child_process'
import { readdir } from 'node:fs/promises'
import { homedir } from 'node:os'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'
import { executable, installDistribution, nativeArch, pathDirectories } from './distribution.mjs'

const run = promisify(execFile)
const builds = {
  'darwin-arm64': ['macos-arm64.dmg', '3703b832f5cb04c404a96bcb3da192b20e26a78d619abc46a6ac4578e76fbdf4'],
  'darwin-x64': ['macos-x64.dmg', '52aacbe2adcde47d49634e48ae8097eab740a5522fb2c5ab76721753cb92cbba'],
  'linux-x64': ['linux-x64.tar.xz', '6a93f1316ea794dec3027129fbc05f48b368184be25a8f993dd0301a6020a204'],
  'win32-arm64': ['windows-arm64.zip', '5d6fcd78410f181857651118222a2bd2e6950c641310a199b720efbcee7d1794'],
  'win32-x64': ['windows-x64.zip', '1fad54a676c3bb08fdcb5a2ae1eaaf02f8c492af02bd5ca292bcdbb28b6bb29a'],
}

export async function verifyEevee(blender) {
  const script = fileURLToPath(new URL('./mcp/eevee.py', import.meta.url))
  try {
    await run(blender, ['--background', '--factory-startup', '--python-exit-code', '1', '--python', script], { timeout: 30000 })
  } catch (cause) {
    throw new Error('Could not select EEVEE in ' + blender + '\n' + (cause.stderr || cause.stdout || cause.message), { cause })
  }
}

async function discover(root, versionPattern) {
  const directories = process.platform === 'darwin'
    ? [root, join(root, 'Contents/MacOS'), join(root, 'Blender.app/Contents/MacOS')]
    : [root]
  for (const directory of directories) {
    const blender = await executable(directory, 'blender') ?? (process.platform === 'darwin' && await executable(directory, 'Blender'))
    if (!blender) continue
    try {
      const { stdout } = await run(blender, ['--version'], { timeout: 20000, windowsHide: true })
      if (versionPattern.test(stdout)) return { blender }
    } catch {
      continue
    }
  }
}

async function systemRoots() {
  const roots = pathDirectories()
  if (process.platform === 'darwin') {
    roots.push(join(homedir(), 'Applications'), '/Applications')
  } else if (process.platform === 'linux') {
    roots.push('/opt/blender')
  } else if (process.platform === 'win32') {
    for (const prefix of [process.env.ProgramW6432, process.env.ProgramFiles, process.env.LOCALAPPDATA].filter(Boolean)) {
      const base = join(prefix, 'Blender Foundation')
      let entries
      try {
        entries = await readdir(base, { withFileTypes: true })
      } catch (error) {
        if (['ENOENT', 'EACCES', 'ENOTDIR'].includes(error.code)) continue
        throw error
      }
      const installs = entries.filter(entry => entry.isDirectory() && /^Blender \d/i.test(entry.name))
      installs.sort((a, b) => b.name.localeCompare(a.name, 'en', { numeric: true }))
      roots.push(...installs.map(entry => join(base, entry.name)))
    }
  }
  return new Set(roots)
}

export async function ensureBlender(toolsDirectory) {
  if (process.env.CINE3_BLENDER_DIR) {
    const root = resolve(process.env.CINE3_BLENDER_DIR)
    const tools = await discover(root, /^Blender \d+\.\d+\b/m)
    if (!tools) throw new Error('No runnable Blender executable in ' + root + '. Check CINE3_BLENDER_DIR.')
    return tools
  }
  const key = process.platform + '-' + await nativeArch()
  const intelMac = key === 'darwin-x64'
  const version = intelMac ? '4.5.17' : '5.2.5'
  const pattern = intelMac ? /^Blender 4\.5\.\d+\b/m : /^Blender 5\.2\.\d+\b/m
  const discoverLTS = root => discover(root, pattern)
  for (const root of await systemRoots()) {
    const tools = await discoverLTS(root)
    if (tools) return tools
  }
  const build = builds[key]
  if (!build) throw new Error('No managed Blender build for ' + key + '. Set CINE3_BLENDER_DIR to an existing Blender installation.')
  const [suffix, sha256] = build
  const name = 'blender-' + version + '-' + suffix
  const release = '/release/Blender' + version.split('.').slice(0, 2).join('.') + '/' + name
  return installDistribution(toolsDirectory, {
    tool: 'blender',
    name,
    url: ['https://download.blender.org' + release, 'https://mirror.clarkson.edu/blender' + release],
    sha256,
    folder: name.replace(/\.(tar\.xz|zip)$/, ''),
    app: suffix.endsWith('.dmg') ? 'Blender.app' : undefined,
  }, discoverLTS)
}
