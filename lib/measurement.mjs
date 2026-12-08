import { musicImports, youtubePackages } from './music.mjs'
import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { mkdir, mkdtemp, readFile, rename, rm, writeFile } from 'node:fs/promises'
import { release } from 'node:os'
import { basename, join, resolve } from 'node:path'
import { promisify } from 'node:util'
import { executable, installDistribution, nativeArch, pathDirectories } from './distribution.mjs'

const run = promisify(execFile)
const windows = process.platform === 'win32'
const pixiVersion = 'v0.84.2'
const builds = {
  'darwin-arm64': ['osx-arm64', 'aarch64-apple-darwin', '039d4b48c7e17bc62a36faa2af1b13d0d187f5dd6e8fea17e0587302438df6e6'],
  'darwin-x64': ['osx-64', 'x86_64-apple-darwin', 'a633a4f8276955b73248397c17ce77380eb7133dc96c54bc271239b7dc9b8837'],
  'linux-arm64': ['linux-aarch64', 'aarch64-unknown-linux-musl', '0957b6352d077bb3ffcce913f90b1e6cfbc6b98888a45d59ee2910e8c4811110'],
  'linux-x64': ['linux-64', 'x86_64-unknown-linux-musl', '6d2a576bde0a7b26533a068fec0aea6e4ee21c36668efc1dc73fce90110906ae'],
  'win32-x64': ['win-64', 'x86_64-pc-windows-msvc', 'aa4f02efac31566176d639007e65a36740aa7b56c22673c44ecfd2611e7a6b2c'],
}

async function findCommand(directories, names, args, output) {
  for (const directory of new Set(directories)) {
    if (windows && basename(directory).toLowerCase() === 'windowsapps' && names.includes('python')) continue
    for (const name of names) {
      const file = await executable(directory, name)
      if (file) {
        try {
          const { stdout } = await run(file, args, { timeout: 20000, windowsHide: true })
          if (!output || output.test(stdout)) return file
        } catch {
          continue
        }
      }
    }
  }
}

async function findSuite(directories, pythonDirectories = directories) {
  const [oiiotool, dot] = await Promise.all([
    findCommand(directories, ['oiiotool'], ['--version']),
    findCommand(directories, ['dot'], ['-V']),
  ])
  if (!oiiotool || !dot) return
  const python = await findCommand(pythonDirectories, windows ? ['python'] : ['python', 'python3'],
    ['-I', '-c', 'import sys, venv, numpy, OpenImageIO; assert sys.version_info >= (3, 10) and hasattr(OpenImageIO, "ImageInput")'])
  if (python) return { python, oiiotool, dot }
}

async function findMediaInfo(directories) {
  const mediainfo = await findCommand(directories, ['mediainfo'], ['--Version'], /MediaInfo Command line/i)
  if (mediainfo) return { mediainfo }
}

const measurement = {
  tool: 'measurement',
  environment: 'measure',
  override: 'CINE3_MEASUREMENT_DIR',
  dependencies: 'python = "==3.12.12", numpy = "==2.4.6", py-openimageio = "==3.2.2.0", openimageio-tools = "==3.2.2.0", graphviz = "==14.1.2"',
  exposed: 'python = "python", oiiotool = "oiiotool", dot = "dot"',
  discover: findSuite,
  configure: tools => run(tools.dot, ['-c'], { windowsHide: true }),
}

const mediaInfo = {
  tool: 'mediainfo',
  environment: 'mediainfo',
  override: 'CINE3_MEDIAINFO_DIR',
  dependencies: 'mediainfo = "==26.10"',
  exposed: 'mediainfo = "mediainfo"',
  discover: findMediaInfo,
}

async function findPost(directories, pythonDirectories = directories) {
  const postPython = await findCommand(pythonDirectories, windows ? ['python'] : ['python', 'python3'],
    ['-I', '-c', 'import bagit, opentimelineio, scipy.signal, soundfile; soundfile.available_formats(); ' + musicImports])
  if (postPython) return { postPython }
}

const post = {
  tool: 'post',
  environment: 'post',
  override: 'CINE3_POST_DIR',
  dependencies: 'python = "==3.12.12", pip = "*", scipy = "1.*", librosa = ">=0.11", pysoundfile = "==0.14.0", bagit = "==1.9.0"',
  exposed: 'cine3-post = "python"',
  discover: findPost,
  wheelRequirements: platform => [platform === 'osx-64' ? 'opentimelineio==0.17.0' : 'opentimelineio==0.18.1', ...youtubePackages],
  async prepare(prefix, requirements) {
    const python = windows ? join(prefix, 'python.exe') : join(prefix, 'bin', 'python')
    await run(python, ['-I', '-m', 'pip', '--isolated', 'install', '--only-binary=:all:', ...requirements],
      { windowsHide: true, maxBuffer: 8 * 1024 * 1024 })
  },
}

export async function ensurePost(toolsDirectory) {
  if (process.env.CINE3_POST_DIR) {
    const root = resolve(process.env.CINE3_POST_DIR)
    const tools = await findPost([root, join(root, 'bin'), join(root, 'Scripts')])
    if (tools) return tools
    throw new Error('CINE3_POST_DIR must supply Python with OpenTimelineIO, SciPy, SoundFile, bagit, librosa, yt-dlp and yt-dlp-ejs: ' + root)
  }
  return await findPost(pathDirectories()) ?? managedSuite(toolsDirectory, post)
}

async function managedSuite(toolsDirectory, suite) {
  let arch = await nativeArch()
  if (windows && arch === 'arm64' && Number(release().split('.')[2]) >= 22000) arch = 'x64'
  const key = process.platform + '-' + arch
  if (!builds[key]) throw new Error('No managed ' + suite.tool + ' environment for ' + key + '. Set ' + suite.override + '.')
  const [platform, target, sha256] = builds[key]
  const manifest = `version = 1

[envs.${suite.environment}]
channels = ["https://conda.anaconda.org/conda-forge"]
platform = "${platform}"
dependencies = { ${suite.dependencies} }
exposed = { ${suite.exposed} }
shortcuts = []
`

  function findManagedTools(home) {
    const prefix = join(home, 'envs', suite.environment)
    const commands = [windows ? join(prefix, 'Library', 'bin') : join(prefix, 'bin')]
    return suite.discover(commands, windows ? [prefix] : commands)
  }

  const requirements = suite.wheelRequirements?.(platform) ?? []
  const revision = createHash('sha256').update(pixiVersion).update(manifest).update(requirements.join(' ')).digest('hex').slice(0, 12)
  const root = join(toolsDirectory, suite.tool, revision)
  const pointer = join(root, 'current')
  try {
    const existing = await findManagedTools(join(root, await readFile(pointer, 'utf8')))
    if (existing) return existing
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
  }

  const name = 'pixi-' + target + (windows ? '.zip' : '.tar.gz')
  const pixi = await installDistribution(toolsDirectory, {
    tool: 'pixi', name, sha256,
    url: 'https://github.com/prefix-dev/pixi/releases/download/' + pixiVersion + '/' + name,
  }, directory => executable(directory, 'pixi'))
  await mkdir(root, { recursive: true })
  const home = await mkdtemp(join(root, 'env-'))
  try {
    const manifests = join(home, 'manifests')
    await mkdir(manifests)
    await writeFile(join(manifests, 'pixi-global.toml'), manifest)
    process.stderr.write('Installing ' + suite.tool + ' environment for ' + platform + '\n')
    await run(pixi, ['global', 'sync'], {
      cwd: home, env: { ...process.env, PIXI_HOME: home, PIXI_CACHE_DIR: join(toolsDirectory, 'pixi-cache') },
      maxBuffer: 8 * 1024 * 1024, windowsHide: true,
    })
    await suite.prepare?.(join(home, 'envs', suite.environment), requirements)
    const tools = await findManagedTools(home)
    if (!tools) throw new Error('The installed ' + suite.tool + ' environment could not load its native tools')
    await suite.configure?.(tools)
    const next = join(home, 'current')
    await writeFile(next, basename(home))
    await rename(next, pointer)
    return tools
  } catch (error) {
    await rm(home, { recursive: true, force: true, maxRetries: 3 })
    throw error
  }
}

export async function ensureMeasurement(toolsDirectory) {
  if (process.env.CINE3_MEASUREMENT_DIR) {
    const root = resolve(process.env.CINE3_MEASUREMENT_DIR)
    const tools = await findSuite([root, join(root, 'bin'), join(root, 'Scripts'), join(root, 'Library', 'bin')])
    if (tools) return tools
    throw new Error('CINE3_MEASUREMENT_DIR must supply Python 3.10+ with venv, NumPy and OpenImageIO, oiiotool and dot: ' + root)
  }
  const installed = await findSuite(pathDirectories())
  if (installed) return installed
  return managedSuite(toolsDirectory, measurement)
}

export async function ensureMediaInfo(toolsDirectory) {
  if (process.env.CINE3_MEDIAINFO_DIR) {
    const root = resolve(process.env.CINE3_MEDIAINFO_DIR)
    const tools = await findMediaInfo([root, join(root, 'bin'), join(root, 'Library', 'bin')])
    if (tools) return tools
    throw new Error('CINE3_MEDIAINFO_DIR must supply the MediaInfo CLI: ' + root)
  }
  const installed = await findMediaInfo(pathDirectories())
  if (installed) return installed
  return managedSuite(toolsDirectory, mediaInfo)
}
