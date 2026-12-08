import { execFile } from 'node:child_process'
import { readdir } from 'node:fs/promises'
import { join } from 'node:path'
import { promisify } from 'node:util'
import { executable, pathDirectories } from './distribution.mjs'

const run = promisify(execFile)

async function findCommand(name, directories = pathDirectories()) {
  for (const directory of directories) {
    const command = await executable(directory, name)
    if (command) return command
  }
}

async function linuxDesktop() {
  const apt = await findCommand('apt-get')
  const dnf = await findCommand('dnf')
  if (apt || dnf) {
    const manager = apt ?? dnf
    const rootCommand = process.getuid() === 0 ? manager : 'sudo'
    const prefix = rootCommand === manager ? [] : [manager]
    const options = { maxBuffer: 32 * 1024 * 1024 }
    if (apt) await run(rootCommand, [...prefix, 'update'], options)
    const packages = ['gimp', 'kdenlive', 'qtractor', ...(apt ? ['ffmpeg', 'mediainfo', 'argyll', 'graphviz', 'xvfb', 'xauth'] : [])]
    await run(rootCommand, [...prefix, ...(apt ? [] : ['--refresh']), 'install', '-y', ...packages], options)
  }
  const gimp = await findCommand('gimp')
  const kdenlive = await findCommand('kdenlive')
  const qtractor = await findCommand('qtractor')
  if (!gimp || !kdenlive || !qtractor) throw new Error('Install GIMP, Kdenlive and Qtractor with your Linux package manager and add their executables to PATH.')
  return { gimp, kdenlive, qtractor }
}

async function windowsDesktop() {
  const packages = [['GIMP.GIMP.3', 'GIMP'], ['KDE.Kdenlive', 'kdenlive']]
  const roots = [process.env.ProgramFiles, process.env.ProgramW6432, process.env.LOCALAPPDATA && join(process.env.LOCALAPPDATA, 'Programs')].filter(Boolean)
  const result = {}
  for (const [id, folder] of packages) {
    try {
      await run('winget', ['install', '--id', id, '--exact', '--source', 'winget', '--silent', '--accept-source-agreements', '--accept-package-agreements', '--disable-interactivity'])
    } catch (error) {
      if ((Number(error.code) >>> 0) !== 0x8a15002b) throw error
    }
    const directories = roots.flatMap(root => [join(root, folder, 'bin'), join(root, folder), join(root, folder + ' 3', 'bin')])
    for (const directory of [...directories, ...pathDirectories()]) {
      const files = await readdir(directory).catch(error => {
        if (['ENOENT', 'ENOTDIR', 'EACCES'].includes(error.code)) return []
        throw error
      })
      const pattern = folder === 'GIMP' ? /^gimp(?:-\d+\.\d+)?\.exe$/i : /^kdenlive\.exe$/i
      const name = files.find(file => pattern.test(file))
      if (name) {
        result[folder.toLowerCase()] = join(directory, name)
        break
      }
    }
    if (!result[folder.toLowerCase()]) throw new Error('Could not locate ' + id + ' after WinGet installation. Add its bin directory to PATH.')
  }
  return result
}

export async function ensureDesktopTools() {
  return process.platform === 'win32' ? windowsDesktop() : linuxDesktop()
}
