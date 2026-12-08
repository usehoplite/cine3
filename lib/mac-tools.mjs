import { musicImports, youtubePackages } from './music.mjs'
import { execFile, spawn } from 'node:child_process'
import { access, mkdir } from 'node:fs/promises'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'
import { executable, nativeArch } from './distribution.mjs'

const capture = promisify(execFile)

function install(command, args) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, { stdio: 'inherit', env: {
      ...process.env, HOMEBREW_NO_INSTALL_CLEANUP: '1', HOMEBREW_NO_INSTALLED_DEPENDENTS_CHECK: '1',
    } })
    child.once('error', reject)
    child.once('close', code => code === 0 ? resolve() : reject(new Error(command + ' failed with status ' + code)))
  })
}

export async function ensureMacTools(tools) {
  const manifest = fileURLToPath(new URL('./Brewfile', import.meta.url))
  await install('brew', ['update'])
  await install('brew', ['bundle', 'install', '--file', manifest])
  const { stdout } = await capture('brew', ['--prefix'])
  const bin = join(stdout.trim(), 'bin')
  process.env.PATH = [bin, process.env.PATH].join(':')
  const gimp = await executable(bin, 'gimp')
  const info = await capture('brew', ['info', '--cask', '--json=v2', 'kdenlive'])
  const app = JSON.parse(info.stdout).casks[0].artifacts.find(artifact => artifact.app)?.target
  const kdenlive = app && await executable(join(app, 'Contents/MacOS'), 'kdenlive')
  const audacityInfo = await capture('brew', ['info', '--cask', '--json=v2', 'audacity'])
  const audacityApp = JSON.parse(audacityInfo.stdout).casks[0].artifacts.find(artifact => artifact.app)?.target
  if (!audacityApp) throw new Error('Could not locate the installed Audacity application.')
  const { stdout: binaryName } = await capture('/usr/bin/plutil', ['-extract', 'CFBundleExecutable', 'raw', '-o', '-', join(audacityApp, 'Contents/Info.plist')])
  const audacity = await executable(join(audacityApp, 'Contents/MacOS'), binaryName.trim())
  if (!audacity) throw new Error('Could not locate the installed Audacity executable.')
  if (!gimp || !kdenlive) throw new Error('Could not locate the installed GIMP and Kdenlive executables.')
  await Promise.all([gimp, kdenlive].map(tool => capture(tool, ['--version'], { timeout: 30000 })))
  if (await nativeArch() !== 'arm64') return { desktop: { gimp, kdenlive, audacity } }

  const uv = join(bin, 'uv')
  const environment = join(tools, 'mac-python')
  const python = join(environment, 'bin/python')
  await install(uv, ['python', 'install', '3.13', '--upgrade'])
  await mkdir(tools, { recursive: true })
  try {
    await access(python)
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
    await install(uv, ['venv', '--managed-python', '--python', '3.13', environment])
  }
  await install(uv, ['pip', 'install', '--python', python, '--upgrade', 'numpy', 'OpenImageIO', 'opentimelineio', 'scipy', 'soundfile', 'bagit', 'librosa', ...youtubePackages])
  await capture(python, ['-I', '-c', 'import numpy, OpenImageIO, opentimelineio, scipy.signal, soundfile, bagit; ' + musicImports])
  return { desktop: { gimp, kdenlive, audacity }, measurement: { python, dot: join(bin, 'dot'), oiiotool: join(bin, 'oiiotool') }, post: { postPython: python } }
}
