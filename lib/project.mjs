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

export function natronEnvironment(settings, inherited = process.env) {
  const plugins = [settings.NATRON_PLUGIN_PATH, ...(inherited.NATRON_PLUGIN_PATH || '').split(';')]
  const env = { ...inherited, NATRON_PLUGIN_PATH: [...new Set(plugins.filter(Boolean))].join(';') }
  if (!env.OCIO && settings.OCIO) env.OCIO = settings.OCIO
  return env
}

async function installCommands(runtime, native, natron, settings) {
  const directory = path.join(runtime, 'bin')
  await mkdir(directory, { recursive: true })
  if (process.platform === 'win32') {
    const psQuote = value => "'" + value.replaceAll("'", "''") + "'"
    const launchers = [...Object.keys(natron), 'python', 'oiiotool', 'dot']
    const directories = [...new Set(Object.entries(native).filter(([name]) => !launchers.includes(name))
      .map(([, executable]) => path.dirname(executable)))]
    const binPath = psQuote([directory, ...directories].join(';') + ';')
    await replaceFile(path.join(runtime, 'activate.ps1'), "$env:Path = " + binPath + " + $env:Path\r\n")
    const cmdValue = value => value.replaceAll('%', '%%')
    const environment = ['@echo off', 'setlocal DisableDelayedExpansion',
      'set "NATRON_PLUGIN_PATH=' + cmdValue(settings.NATRON_PLUGIN_PATH) + ';%NATRON_PLUGIN_PATH%"']
    if (settings.OCIO) environment.push('if not defined OCIO set "OCIO=' + cmdValue(settings.OCIO) + '"')
    for (const name of launchers) {
      const setup = Object.hasOwn(natron, name) ? environment : ['@echo off', 'setlocal DisableDelayedExpansion']
      const lines = [...setup, '"' + cmdValue(native[name]) + '" %*', 'exit /b %errorlevel%']
      await replaceFile(path.join(directory, name + '.cmd'), lines.join('\r\n') + '\r\n')
    }
    if (!natron['natron-python']) await rm(path.join(directory, 'natron-python.cmd'), { force: true })
    return
  }

  const plugin = quoteShell(settings.NATRON_PLUGIN_PATH)
  const environment = ['case ";"${NATRON_PLUGIN_PATH-}";" in',
    '  *";"' + plugin + '";"*) ;;',
    '  *) export NATRON_PLUGIN_PATH=' + plugin + '${NATRON_PLUGIN_PATH:+;"$NATRON_PLUGIN_PATH"} ;;',
    'esac']
  if (settings.OCIO) environment.push('[ -n "${OCIO-}" ] || export OCIO=' + quoteShell(settings.OCIO))
  for (const [name, executable] of Object.entries(native)) {
    const lines = ['#!/bin/sh', ...(Object.hasOwn(natron, name) ? environment : []),
      'exec ' + quoteShell(executable) + ' "$@"']
    await replaceFile(path.join(directory, name), lines.join('\n') + '\n', 0o755)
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

export async function initializeProject(project, natron, ffmpeg, blender, measurement) {
  const runtime = path.join(project, '.cine3')
  const native = { ...measurement, ...ffmpeg, ...blender, ...natron }
  const envFile = path.join(runtime, 'natron-env.json')
  const previous = await ifPresent(readFile(envFile, 'utf8'))
  const legacy = previous ? !JSON.parse(previous).OCIO : Boolean(await ifPresent(readFile(path.join(runtime, 'natron.json'))))
  const skillRoot = path.join(project, '.agents', 'skills')
  const settings = { NATRON_PLUGIN_PATH: path.join(skillRoot, 'artificial-look-natron', 'pyplugs') }
  if (!legacy) settings.OCIO = path.join(skillRoot, 'natron-grading', 'ocio', 'config.ocio')
  await mkdir(runtime, { recursive: true })
  await replaceFile(path.join(runtime, '.gitignore'), '*\n')
  const skills = await installSkills(project, runtime)
  await initializeProgress(project)
  await installCommands(runtime, native, natron, settings)
  await replaceFile(envFile, JSON.stringify(settings, null, 2) + '\n')
  await replaceFile(path.join(runtime, 'natron.json'), JSON.stringify(natron, null, 2) + '\n')
  await replaceFile(path.join(runtime, 'tools.json'), JSON.stringify(native, null, 2) + '\n')
  return { skills, settings }
}
