import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { mkdir, mkdtemp, readFile, rename, rm, writeFile } from 'node:fs/promises'
import { release } from 'node:os'
import { basename, join, resolve, sep } from 'node:path'
import { promisify } from 'node:util'
import { dataDirectory, executable, installDistribution, nativeArch, pathDirectories } from './distribution.mjs'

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

async function findCommand(directories, names, args) {
  for (const directory of new Set(directories)) {
    if (windows && basename(directory).toLowerCase() === 'windowsapps' && names.includes('python')) continue
    for (const name of names) {
      const file = await executable(directory, name)
      if (file) {
        try {
          await run(file, args, { timeout: 20000, windowsHide: true })
          return file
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
    ['-I', '-c', 'import numpy, OpenImageIO; assert hasattr(OpenImageIO, "ImageInput")'])
  if (python) return { python, oiiotool, dot }
}

function findManagedTools(home) {
  const commands = [join(home, 'bin')]
  const interpreters = windows ? [join(home, 'envs', 'measure')] : commands
  return findSuite(commands, interpreters)
}

function measurementManifest(platform) {
  return `version = 1

[envs.measure]
channels = ["https://conda.anaconda.org/conda-forge"]
platform = "${platform}"
dependencies = { python = "==3.12.12", numpy = "==2.4.6", py-openimageio = "==3.2.2.0", openimageio-tools = "==3.2.2.0", graphviz = "==14.1.2" }
exposed = { python = "python", oiiotool = "oiiotool", dot = "dot" }
shortcuts = []
`
}

async function managedSuite([platform, target, sha256]) {
  const manifest = measurementManifest(platform)
  const revision = createHash('sha256').update(pixiVersion).update(manifest).digest('hex').slice(0, 12)
  const root = join(dataDirectory(), 'cine3', 'measurement', revision)
  const pointer = join(root, 'current')
  try {
    const existing = await findManagedTools(join(root, await readFile(pointer, 'utf8')))
    if (existing) return existing
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
  }

  const name = 'pixi-' + target + (windows ? '.zip' : '.tar.gz')
  const pixi = await installDistribution({
    tool: 'pixi', name, sha256,
    url: 'https://github.com/prefix-dev/pixi/releases/download/' + pixiVersion + '/' + name,
  }, directory => executable(directory, 'pixi'))
  await mkdir(root, { recursive: true })
  const home = await mkdtemp(join(root, 'env-'))
  try {
    const manifests = join(home, 'manifests')
    await mkdir(manifests)
    await writeFile(join(manifests, 'pixi-global.toml'), manifest)
    process.stderr.write('Installing Python, NumPy, OpenImageIO and Graphviz for ' + platform + '\n')
    await run(pixi, ['global', 'sync'], {
      cwd: home, env: { ...process.env, PIXI_HOME: home }, maxBuffer: 8 * 1024 * 1024, windowsHide: true,
    })
    const bin = join(home, 'bin')
    const dot = await executable(bin, 'dot')
    if (!dot) throw new Error('Graphviz was installed without dot')
    await run(dot, ['-c'], { windowsHide: true })
    const tools = await findManagedTools(home)
    if (!tools) throw new Error('The installed measurement environment could not load its native tools')
    const next = join(home, 'current')
    await writeFile(next, basename(home))
    await rename(next, pointer)
    return tools
  } catch (error) {
    await rm(home, { recursive: true, force: true, maxRetries: 3 })
    throw error
  }
}

export async function ensureMeasurement() {
  if (process.env.CINE3_MEASUREMENT_DIR) {
    const root = resolve(process.env.CINE3_MEASUREMENT_DIR)
    const tools = await findSuite([root, join(root, 'bin'), join(root, 'Scripts'), join(root, 'Library', 'bin')])
    if (tools) return tools
    throw new Error('CINE3_MEASUREMENT_DIR must supply Python with NumPy and OpenImageIO, oiiotool and dot: ' + root)
  }
  const managedRoot = join(dataDirectory(), 'cine3', 'measurement').toLowerCase() + sep
  const directories = pathDirectories().filter(dir => !windows || !dir.toLowerCase().startsWith(managedRoot))
  const installed = await findSuite(directories)
  if (installed) return installed
  let arch = await nativeArch()
  if (windows && arch === 'arm64' && Number(release().split('.')[2]) >= 22000) arch = 'x64'
  const key = process.platform + '-' + arch
  if (!builds[key]) throw new Error('No managed measurement environment for ' + key + '. Set CINE3_MEASUREMENT_DIR.')
  return managedSuite(builds[key])
}
