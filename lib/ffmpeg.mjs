import { release } from 'node:os'
import { join, resolve } from 'node:path'
import { executable, installDistribution, nativeArch, pathDirectories } from './distribution.mjs'

const commands = ['ffmpeg', 'ffprobe', 'ffplay']
const riedlBuilds = {
  'darwin-arm64': {
    directory: 'macos/arm64/1795207104_9.1',
    ffmpeg: '1f66e9a690a7f1c9e60b012379f8869c11818d1797f45b21dbb2f2564ba61ae1',
    ffprobe: '6ef2df5f575042923a28537ab37adf936f28bf3e7b85de23a1447ed447ec1dbd',
    ffplay: 'aca254ff38e39185f833127edd003e2c1e3c766c588cc3780186a8eda75ebdf6',
  },
  'darwin-x64': {
    directory: 'macos/amd64/1795212433_9.1',
    ffmpeg: '35b3d82cccc2c1d644d49d15f5e57eb913a08ef68f798042c90eecec62c51f1e',
    ffprobe: '41ca7b7cba7992e33f1da3f1bf54db8ec103a4d387b1bfac3162062e8b1074ad',
    ffplay: 'e4ee17a88e82f6c684a0d2ba27aea8d56b1198d4cbc95dada5688c702b650a9e',
  },
  'linux-x64': {
    directory: 'linux/amd64/1795205506_9.1',
    ffmpeg: '707d4fa675932cc310e39e1506ac9224049786119689e345fed1c453a8a0896e',
    ffprobe: '5e4c53c9c86d6371027efa83d62c2cea00e02ded0234d8cc952d06c9259e4b33',
    ffplay: '9e037bb55afdf8360f5fbcff2290e0ecbfc85c4e3da5f8ecac0dffb55b7535b6',
  },
}

const armRelease = 'https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/autobuild-2026-10-31-12-59'
const suites = {
  'win32-x64': {
    base: 'https://github.com/GyanD/codexffmpeg/releases/download/9.1',
    folder: 'ffmpeg-9.1-full_build',
    extension: '.zip',
    sha256: 'f9a83be8f97b8989a223a15e4af234accd0842bacf7c126af5a3aae759785e48',
  },
  'win32-arm64': {
    base: armRelease,
    folder: 'ffmpeg-n9.0.2-39-g7adfbe40dc-winarm64-gpl-9.0',
    extension: '.zip',
    sha256: '8b3c394762f26716ccef03ac1b7ac76430759080e1255aa9bc01d74db590bcb5',
  },
  'linux-arm64': {
    base: armRelease,
    folder: 'ffmpeg-n9.0.2-39-g7adfbe40dc-linuxarm64-gpl-9.0',
    extension: '.tar.xz',
    sha256: '6cad88ae5bcec356cfc5d7979a036cc4007128201928a0cf243df3db483276cc',
  },
}

async function findSuite(directories) {
  const onPath = {}
  for (const directory of directories) {
    const files = await Promise.all(commands.map(command => executable(directory, command)))
    const suite = Object.fromEntries(commands.map((name, index) => [name, files[index]]))
    if (files.every(Boolean)) return suite
    for (const name of commands) onPath[name] ??= suite[name]
  }
  if (commands.every(command => onPath[command])) return onPath
}

export async function ensureFFmpeg(toolsDirectory) {
  if (process.env.CINE3_FFMPEG_DIR) {
    const root = resolve(process.env.CINE3_FFMPEG_DIR)
    const tools = await findSuite([root, join(root, 'bin')])
    if (tools) return tools
    throw new Error('CINE3_FFMPEG_DIR must contain ffmpeg, ffprobe and ffplay: ' + root)
  }
  const existing = await findSuite(pathDirectories())
  if (existing) return existing
  if (process.platform === 'darwin' && Number.parseInt(release(), 10) < 21) {
    throw new Error('Managed FFmpeg requires macOS 12 or newer. Set CINE3_FFMPEG_DIR to a compatible suite.')
  }
  const platform = process.platform + '-' + await nativeArch()
  const riedl = riedlBuilds[platform]
  if (riedl) {
    const entries = await Promise.all(commands.map(async command => {
      const name = command + '.zip'
      const file = await installDistribution(toolsDirectory, {
        tool: 'ffmpeg',
        name,
        url: 'https://ffmpeg.martin-riedl.de/download/' + riedl.directory + '/' + name,
        sha256: riedl[command],
      }, root => executable(root, command))
      return [command, file]
    }))
    return Object.fromEntries(entries)
  }
  const suite = suites[platform]
  if (!suite) throw new Error('No managed FFmpeg build for ' + platform + '. Set CINE3_FFMPEG_DIR to an existing suite.')
  const name = suite.folder + suite.extension
  return installDistribution(toolsDirectory, {
    tool: 'ffmpeg',
    name,
    folder: suite.folder,
    url: suite.base + '/' + name,
    sha256: suite.sha256,
  }, root => findSuite([join(root, 'bin')]))
}
