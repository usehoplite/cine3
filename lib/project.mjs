import { createHash, randomUUID } from 'node:crypto'
import { mkdir, readFile, readdir, rename, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const sourceRoot = fileURLToPath(new URL('../.agents/skills/', import.meta.url))
const skillHomes = ['.agents/skills', '.claude/skills']
const instructionsFile = new URL('../AGENTS.md', import.meta.url)

async function ifPresent(operation) {
  try {
    return await operation
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
  }
}

async function replaceFile(destination, content, mode = 0o644) {
  const temporary = destination + '.' + randomUUID()
  try {
    await writeFile(temporary, content, { flag: 'wx', mode })
    await rename(temporary, destination)
  } finally {
    await rm(temporary, { force: true })
  }
}

async function* filesIn(directory) {
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    const filename = path.join(directory, entry.name)
    if (entry.isDirectory()) yield* filesIn(filename)
    if (entry.isFile()) yield filename
  }
}

function digest(bytes) {
  return createHash('sha256').update(bytes).digest('hex')
}

async function installSkills(project, runtime) {
  const index = path.join(runtime, 'skill-hashes.json')
  const previous = JSON.parse((await ifPresent(readFile(index, 'utf8'))) ?? '{}')
  const hashes = {}
  const metadata = JSON.parse(await readFile(new URL('../package.json', import.meta.url), 'utf8'))
  const names = metadata.files.filter(file => file.startsWith('.agents/skills/')).map(file => path.posix.basename(file))

  for (const name of names) {
    for await (const source of filesIn(path.join(sourceRoot, name))) {
      const relative = path.relative(sourceRoot, source)
      const bytes = await readFile(source)
      const hash = digest(bytes)
      for (const home of skillHomes) {
        const key = path.posix.join(home, relative.split(path.sep).join('/'))
        const target = path.join(project, key)
        const existing = await ifPresent(readFile(target))
        if (existing && !existing.equals(bytes)) {
          if (digest(existing) !== previous[key]) {
            console.error('Preserved locally edited skill file ' + target)
            if (previous[key]) hashes[key] = previous[key]
            continue
          }
        }
        if (!existing || !existing.equals(bytes)) {
          await mkdir(path.dirname(target), { recursive: true })
          await replaceFile(target, bytes)
        }
        hashes[key] = hash
      }
    }
  }
  await replaceFile(index, JSON.stringify(hashes, null, 2) + '\n')
  return names
}

function quoteShell(value) {
  return "'" + value.replaceAll("'", "'\\''") + "'"
}

async function installCommands(runtime, native) {
  const directories = [...new Set(Object.values(native).map(executable => path.dirname(executable)))]
  if (process.platform === 'win32') {
    const prefix = directories.join(';').replaceAll("'", "''")
    await replaceFile(path.join(runtime, 'activate.ps1'), "$env:Path = '" + prefix + ";' + $env:Path\r\n")
    return
  }

  const directory = path.join(runtime, 'bin')
  await mkdir(directory, { recursive: true })
  for (const [name, executable] of Object.entries(native)) {
    const launcher = '#!/bin/sh\nexec ' + quoteShell(executable) + ' "$@"\n'
    await replaceFile(path.join(directory, name), launcher, 0o755)
  }
  if (!native['natron-python']) await rm(path.join(directory, 'natron-python'), { force: true })
  await replaceFile(path.join(runtime, 'activate'), 'export PATH=' + quoteShell(directory) + ':"$PATH"\n')
}

async function initializeProgress(project) {
  const progress = path.join(project, 'progress')
  await mkdir(progress, { recursive: true })
  try {
    await writeFile(path.join(progress, 'status.md'), '# Project progress\n\nWorkspace initialized.\n', { flag: 'wx' })
  } catch (error) {
    if (error.code !== 'EEXIST') throw error
  }

  const instructions = await readFile(instructionsFile, 'utf8')
  const target = path.join(project, 'AGENTS.md')
  const current = (await ifPresent(readFile(target, 'utf8'))) ?? ''
  const lines = new Set(current.split(/\r?\n/))
  const sections = instructions.split(/(?=^## Cine3 )/m)
  const missing = sections.filter(section => !lines.has(section.split(/\r?\n/, 1)[0]))
  if (missing.length) {
    await replaceFile(target, current + (current ? '\n\n' : '') + missing.join(''))
  }
}

export async function initializeProject(project, natron, ffmpeg, blender) {
  const runtime = path.join(project, '.cine3')
  const native = { ...ffmpeg, ...blender, ...natron }
  await mkdir(runtime, { recursive: true })
  await replaceFile(path.join(runtime, '.gitignore'), '*\n')
  const skills = await installSkills(project, runtime)
  await initializeProgress(project)
  await installCommands(runtime, native)
  await replaceFile(path.join(runtime, 'natron.json'), JSON.stringify(natron, null, 2) + '\n')
  await replaceFile(path.join(runtime, 'tools.json'), JSON.stringify(native, null, 2) + '\n')
  return skills
}
