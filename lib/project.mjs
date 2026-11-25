import { createHash, randomUUID } from 'node:crypto'
import { lstat, mkdir, readFile, readdir, readlink, rename, rm, symlink, unlink, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const sourceRoot = fileURLToPath(new URL('../.agents/skills/', import.meta.url))
const skillHomes = ['.agents/skills', '.claude/skills']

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
  const names = (await readdir(sourceRoot, { withFileTypes: true }))
    .filter(entry => entry.isDirectory() && entry.name.startsWith('natron-'))
    .map(entry => entry.name)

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

async function installCommands(directory, native) {
  if (process.platform === 'win32') {
    const binaryRoot = path.dirname(native.NatronRenderer)
    const existing = await ifPresent(lstat(directory))
    if (existing) {
      if (!existing.isSymbolicLink()) throw new Error('Expected a directory junction at ' + directory)
      if (path.resolve(await readlink(directory)) === path.resolve(binaryRoot)) return
      await unlink(directory)
    }
    try {
      await symlink(binaryRoot, directory, 'junction')
    } catch (error) {
      if (error.code !== 'EEXIST' || path.resolve(await readlink(directory)) !== path.resolve(binaryRoot)) throw error
    }
    return
  }

  await mkdir(directory, { recursive: true })
  for (const [name, executable] of Object.entries(native)) {
    const launcher = '#!/bin/sh\nexec ' + quoteShell(executable) + ' "$@"\n'
    await replaceFile(path.join(directory, name), launcher, 0o755)
  }
  if (!native['natron-python']) await rm(path.join(directory, 'natron-python'), { force: true })
}

export async function initializeProject(project, native) {
  const runtime = path.join(project, '.cine3')
  await mkdir(runtime, { recursive: true })
  await replaceFile(path.join(runtime, '.gitignore'), '*\n')
  const skills = await installSkills(project, runtime)
  await installCommands(path.join(runtime, 'bin'), native)
  await replaceFile(path.join(runtime, 'natron.json'), JSON.stringify(native, null, 2) + '\n')
  return skills
}
