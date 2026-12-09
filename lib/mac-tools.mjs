import { musicImports, youtubePackages } from './music.mjs'
import { execFile, spawn } from 'node:child_process'
import { access, mkdir } from 'node:fs/promises'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'
import { executable } from './distribution.mjs'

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
  const { stdout } = await capture('brew', ['--prefix'])
  const bin = join(stdout.trim(), 'bin')
  process.env.PATH = [dirname(process.execPath), bin, process.env.PATH].join(':')
  const gimp = await executable(bin, 'gimp')
  const info = await capture('brew', ['info', '--cask', '--json=v2', 'kdenlive', 'upscayl', 'usehoplite/cine3/video-wave', 'usehoplite/cine3/fotufilm'])
  const apps = new Map(JSON.parse(info.stdout).casks.map(cask => [cask.token, cask.artifacts.find(artifact => artifact.app)?.target]))
  const fotufilmApp = apps.get('fotufilm')
  const fotufilm = fotufilmApp && await executable(join(fotufilmApp, 'Contents/MacOS'), 'Fotufilm')
  if (!fotufilm) throw new Error('Could not locate the installed Fotufilm editor.')
  const waveApp = apps.get('video-wave')
  const wave = waveApp && await executable(join(waveApp, 'Contents/MacOS'), 'Wave')
  if (!wave) throw new Error('Could not locate the installed Wave video editor.')
  const kdenliveApp = apps.get('kdenlive')
  const kdenlive = kdenliveApp && await executable(join(kdenliveApp, 'Contents/MacOS'), 'kdenlive')
  const upscaylApp = apps.get('upscayl')
  const resources = upscaylApp && join(upscaylApp, 'Contents/resources')
  const upscayl = resources && await executable(join(resources, 'bin'), 'upscayl-bin')
  if (!upscayl) throw new Error('Could not locate the installed Upscayl CLI.')
  for (const extension of ['param', 'bin']) await access(join(resources, 'models', 'upscayl-standard-4x.' + extension))
  if (!gimp || !kdenlive) throw new Error('Could not locate the installed GIMP and Kdenlive executables.')
  await Promise.all([gimp, kdenlive].map(tool => capture(tool, ['--version'], { timeout: 30000 })))
  const blender = await executable(bin, 'blender')
  if (!blender) throw new Error('Could not locate the Homebrew Blender LTS executable.')
  await capture(blender, ['--version'], { timeout: 30000 })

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
  await install(uv, ['pip', 'install', '--python', python, '--upgrade', 'numpy', 'OpenImageIO', 'opentimelineio', 'scipy', 'soundfile', 'bagit', 'mcp-for-blender>=2.5,<3', 'librosa', ...youtubePackages])
  await capture(python, ['-I', '-c', 'import numpy, OpenImageIO, opentimelineio, scipy.signal, soundfile, bagit; ' + musicImports])
  const rotoTools = join(tools, 'openroto')
  await install('/bin/sh', [fileURLToPath(new URL('./openroto/install.sh', import.meta.url)), rotoTools])
  const openroto = join(rotoTools, 'bin', 'cine3-openroto')
  const colorTools = join(tools, 'colordx')
  await install('npm', ['install', '--global', '--prefix', colorTools, '--ignore-scripts', '--no-audit', '--no-fund', '@colordx/cli@0.1.0'])
  const colordx = join(colorTools, 'bin', 'colordx')
  await capture(colordx, ['--help'])
  const fontTools = join(tools, 'fontpool')
  await install('npm', ['install', '--global', '--prefix', fontTools, '--ignore-scripts', '--no-audit', '--no-fund', 'fontpool@1.4.1'])
  const fontpool = join(fontTools, 'bin', 'fontpool')
  return { blender: { blender }, desktop: { gimp, kdenlive, wave, fotufilm, fontpool, woff2_decompress: join(bin, 'woff2_decompress'), 'cine3-openroto': openroto, 'upscayl-bin': upscayl, node: process.execPath, colordx, whisper: join(bin, 'whisper') }, measurement: { python, dot: join(bin, 'dot'), oiiotool: join(bin, 'oiiotool') }, post: { postPython: python } }
}
