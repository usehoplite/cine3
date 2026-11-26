import { execFile } from 'node:child_process'
import { readdir } from 'node:fs/promises'
import { homedir } from 'node:os'
import { join, resolve } from 'node:path'
import { promisify } from 'node:util'
import { executable, installDistribution, nativeArch, pathDirectories } from './distribution.mjs'

const run = promisify(execFile)
const version = '4.5.17'
const downloads = 'https://download.blender.org/release/Blender4.5'
const mirror = 'https://mirror.clarkson.edu/blender/release/Blender4.5'
const builds = {
  'darwin-arm64': ['macos-arm64.dmg', '42e93c32d8c7a2eff057139de332fbab029ba21d08163b14269e7c342163e406'],
  'darwin-x64': ['macos-x64.dmg', '52aacbe2adcde47d49634e48ae8097eab740a5522fb2c5ab76721753cb92cbba'],
  'linux-x64': ['linux-x64.tar.xz', 'b7d09d1aa7c346fed1e56390e815dbf1589d47324734fbad9e2007fe75ca0b8d'],
  'win32-arm64': ['windows-arm64.zip', '300c2e1e4fb5c2bb8eefcc843169690e2787bd9495b38589d780bc37b5de7b72'],
  'win32-x64': ['windows-x64.zip', '282b9bfc14065d6341c0d70d83992f80bde09d99e0099bff260c94bbec93803d'],
}

async function discover(root, versionPattern = /^Blender 4\.5\.\d+\b/m) {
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
  for (const root of await systemRoots()) {
    const tools = await discover(root)
    if (tools) return tools
  }
  const key = process.platform + '-' + await nativeArch()
  const build = builds[key]
  if (!build) throw new Error('No managed Blender build for ' + key + '. Set CINE3_BLENDER_DIR to an existing Blender installation.')
  const [suffix, sha256] = build
  const name = 'blender-' + version + '-' + suffix
  return installDistribution(toolsDirectory, {
    tool: 'blender',
    name,
    url: [downloads + '/' + name, mirror + '/' + name],
    sha256,
    folder: name.replace(/\.(tar\.xz|zip)$/, ''),
    app: suffix.endsWith('.dmg') ? 'Blender.app' : undefined,
  }, discover)
}
