import { createHash, randomUUID } from 'node:crypto'
import { lstat, mkdir, mkdtemp, readFile, readdir, readlink, realpath, rename, rm, rmdir, unlink, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const sourceRoot = fileURLToPath(new URL('../.agents/skills/', import.meta.url))
const codexHome = '.agents/skills'
const claudeHome = '.claude/skills'
const skillHomes = [codexHome, claudeHome]
const instructionsFile = new URL('../AGENTS.md', import.meta.url)
const checkoutHeading = '## Cine3 initializer development'
const rootGuide = '## Cine3 workspace\n\nRead [cinescratch/AGENTS.md](cinescratch/AGENTS.md) before starting or resuming. Work in `cinescratch/`. Its sibling `raws/` holds the originals and `output/` receives final renders named `final_<number>.<format>`.'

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

async function removeEmptyDirectory(directory) {
  try {
    await rmdir(directory)
  } catch (error) {
    if (!['ENOENT', 'ENOTEMPTY', 'EEXIST'].includes(error.code)) throw error
  }
}

function skillLocation(key) {
  const home = skillHomes.find(home => key.startsWith(home + '/'))
  if (!home || /[\\:]/.test(key) || key.split('/').some(part => ['', '.', '..'].includes(part))) return
  const [skill, ...files] = key.slice(home.length + 1).split('/')
  if (files.length) return { home, skill }
}

function skillPath(scratch, key) {
  const root = key === codexHome || key.startsWith(codexHome + '/') ? path.dirname(scratch) : scratch
  return path.join(root, key)
}

async function writeSkillIndex(index, hashes) {
  await replaceFile(index, JSON.stringify({ version: 2, hashes }, null, 2) + '\n')
}

async function relocateCodexSkills(scratch, index, previous, names, collisions, preserve) {
  const directories = new Set(names.map(name => path.posix.join(codexHome, name)))
  for (const key of Object.keys(previous)) {
    const location = skillLocation(key)
    if (location?.home === codexHome) directories.add(path.posix.join(codexHome, location.skill))
  }
  for (const key of directories) {
    const source = path.join(scratch, key)
    if (!await ifPresent(lstat(source))) continue
    if (path.relative(source, await realpath(source))) throw new Error('Cannot migrate linked project path ' + source)
    const target = skillPath(scratch, key)
    if (await ifPresent(lstat(target))) {
      collisions.add(key)
      await replaceFile(index, JSON.stringify({ version: 1, hashes: previous, collisions: [...collisions] }, null, 2) + '\n')
      await preserve(key, source)
    } else {
      const parent = path.dirname(target)
      await mkdir(parent, { recursive: true })
      if (path.relative(parent, await realpath(parent))) throw new Error('Cannot migrate into linked project path ' + parent)
      await rename(source, target)
    }
  }
  if (directories.size) {
    await removeEmptyDirectory(path.join(scratch, codexHome))
    await removeEmptyDirectory(path.join(scratch, path.dirname(codexHome)))
  }
  for (const file of Object.keys(previous)) {
    const location = skillLocation(file)
    if (location?.home === codexHome && collisions.has(path.posix.join(codexHome, location.skill))) delete previous[file]
  }
  await writeSkillIndex(index, previous)
}

async function retireSkillFiles(scratch, previous, installed, activeNames, preserve) {
  const directories = new Set()
  const retiredSkills = new Set()

  for (const [key, hash] of Object.entries(previous)) {
    if (installed.has(key)) continue
    const location = skillLocation(key)
    if (!location) continue
    const { home, skill } = location
    if (!activeNames.includes(skill)) retiredSkills.add(path.posix.join(home, skill))
    const target = skillPath(scratch, key)
    const directory = path.dirname(target)
    const resolved = await ifPresent(realpath(directory))
    if (!resolved || path.relative(directory, resolved)) continue
    const entry = await ifPresent(lstat(target))
    const bytes = entry?.isFile() ? await ifPresent(readFile(target)) : undefined
    if (entry && (!entry.isFile() || (bytes && digest(bytes) !== hash))) {
      if (activeNames.includes(skill)) await preserve(key)
    } else if (entry) {
      await rm(target, { force: true })
    }
    for (let dir = directory; dir !== skillPath(scratch, home); dir = path.dirname(dir)) directories.add(dir)
  }
  for (const directory of [...directories].sort((a, b) => b.length - a.length)) {
    await removeEmptyDirectory(directory)
  }
  for (const skill of retiredSkills) {
    const directory = skillPath(scratch, skill)
    const resolved = await ifPresent(realpath(directory))
    if (!resolved || path.relative(directory, resolved)) continue
    await preserve(skill)
  }
}

async function installSkills(scratch, runtime, kinema) {
  const index = path.join(runtime, 'skill-hashes.json')
  const saved = await ifPresent(readFile(index, 'utf8'))
  const record = JSON.parse(saved ?? '{}')
  const previous = record.hashes ?? record
  const hashes = {}
  const installed = new Set()
  const metadata = JSON.parse(await readFile(new URL('../package.json', import.meta.url), 'utf8'))
  const names = metadata.files.filter(file => file.startsWith('.agents/skills/')).map(file => path.posix.basename(file))
    .filter(name => name !== 'kinema' || kinema)
  let archive
  async function preserve(key, source = skillPath(scratch, key)) {
    archive ??= await mkdtemp(path.join(scratch, 'progress', 'retired-skills-'))
    const destination = path.join(archive, key)
    await mkdir(path.dirname(destination), { recursive: true })
    await rename(source, destination)
    console.error('Archived locally edited skill content at ' + destination)
  }

  if (saved && record.version !== 2) {
    await relocateCodexSkills(scratch, index, previous, names, new Set(record.collisions), preserve)
  }
  for (const name of names) {
    for await (const source of filesIn(path.join(sourceRoot, name))) {
      const relative = path.relative(sourceRoot, source)
      const bytes = await readFile(source)
      const hash = digest(bytes)
      for (const home of skillHomes) {
        const key = path.posix.join(home, relative.split(path.sep).join('/'))
        installed.add(key)
        const target = skillPath(scratch, key)
        const existing = await ifPresent(readFile(target))
        if (!existing || !existing.equals(bytes)) {
          if (existing && digest(existing) !== previous[key]) {
            const directory = path.dirname(target)
            if (!previous[key] || hash === previous[key] || path.relative(directory, await realpath(directory))) {
              console.error('Preserved locally edited skill file ' + target)
              if (previous[key]) hashes[key] = previous[key]
              continue
            }
            await preserve(key)
          }
          await mkdir(path.dirname(target), { recursive: true })
          await replaceFile(target, bytes)
        }
        hashes[key] = hash
      }
    }
  }
  await retireSkillFiles(scratch, previous, installed, names, preserve)
  await writeSkillIndex(index, hashes)
  return names
}

function quoteShell(value) {
  return "'" + value.replaceAll("'", "'\\''") + "'"
}

function shellColor(ocio) {
  return ocio ? [
    'if [ -z "${OCIO:-}" ] || [ "$OCIO" = "${CINE3_PROJECT_OCIO:-}" ]; then',
    '  export OCIO=' + quoteShell(ocio),
    'fi',
    'export CINE3_PROJECT_OCIO=' + quoteShell(ocio),
    '',
  ].join('\n') : ''
}

async function retireLaunchers(runtime) {
  const directory = path.join(runtime, 'bin')
  const entry = await ifPresent(lstat(directory))
  if (!entry) return
  const legacy = JSON.parse((await ifPresent(readFile(path.join(runtime, 'natron.json'), 'utf8'))) ?? '{}')
  if (entry.isSymbolicLink()) {
    const linked = path.resolve(runtime, await readlink(directory))
    if (legacy.NatronRenderer && !path.relative(linked, path.dirname(legacy.NatronRenderer))) await unlink(directory)
    return
  }
  if (!entry.isDirectory()) return
  const native = JSON.parse((await ifPresent(readFile(path.join(runtime, 'tools.json'), 'utf8'))) ?? '{}')
  const settings = JSON.parse((await ifPresent(readFile(path.join(runtime, 'blender-env.json'), 'utf8'))) ?? '{}')
  let archive
  for (const name of ['blender', 'ffmpeg', 'ffprobe', 'ffplay', 'python', 'oiiotool', 'dot', 'Natron', 'NatronRenderer', 'natron-python']) {
    const executable = native[name] ?? legacy[name]
    if (!executable) continue
    const command = 'exec ' + quoteShell(executable) + ' "$@"\n'
    const stock = [
      '#!/bin/sh\n' + command,
      '#!/bin/sh\n' + shellColor(settings.OCIO) + command,
      ['@echo off', 'setlocal DisableDelayedExpansion', '"' + executable.replaceAll('%', '%%') + '" %*',
        'exit /b %errorlevel%', ''].join('\r\n'),
    ]
    for (const file of [name, name + '.cmd']) {
      const target = path.join(directory, file)
      const launcher = await ifPresent(lstat(target))
      if (!launcher) continue
      if (launcher.isFile() && stock.includes(await readFile(target, 'utf8'))) {
        await rm(target, { force: true })
      } else {
        archive ??= await mkdtemp(path.join(runtime, '..', 'progress', 'retired-launchers-'))
        await rename(target, path.join(archive, file))
        console.error('Preserved retired launcher at ' + path.join(archive, file))
      }
    }
  }
  await removeEmptyDirectory(directory)
}

const batchPath = value => '"' + value.replaceAll('%', '%%') + '"'

async function installEnvironment(runtime, native, ocio, commands) {
  const directories = Object.entries(native).filter(([name]) => !['postPython', 'gimp', 'kdenlive', 'wave', 'fotufilm'].includes(name)).map(([, executable]) => path.dirname(executable))
  if (native.node) directories.unshift(path.dirname(native.node))
  if (native.postPython) {
    const bin = path.join(runtime, 'bin')
    await mkdir(bin, { recursive: true })
    if (process.platform === 'win32') {
      await replaceFile(path.join(bin, 'cine3-post.cmd'), ['@echo off', 'setlocal DisableDelayedExpansion',
        batchPath(native.postPython) + ' %*', 'exit /b %errorlevel%', ''].join('\r\n'))
    } else {
      await replaceFile(path.join(bin, 'cine3-post'), '#!/bin/sh\nexec ' + quoteShell(native.postPython) + ' "$@"\n', 0o755)
    }
    directories.unshift(bin)
  }
  for (const name of ['gimp', 'kdenlive', 'fotufilm']) {
    if (!native[name]) continue
    const bin = path.join(runtime, 'bin')
    await mkdir(bin, { recursive: true })
    if (process.platform === 'win32') {
      await replaceFile(path.join(bin, name + '.cmd'), ['@echo off', 'setlocal DisableDelayedExpansion',
        batchPath(native[name]) + ' %*', 'exit /b %errorlevel%', ''].join('\r\n'))
    } else {
      await replaceFile(path.join(bin, name), '#!/bin/sh\nexec ' + quoteShell(native[name]) + ' "$@"\n', 0o755)
    }
    directories.unshift(bin)
  }
  if (commands) directories.unshift(commands)
  const prefix = [...new Set(directories)].join(path.delimiter)
  if (process.platform === 'win32') {
    const color = ocio ? [
      'if (!$env:OCIO -or $env:OCIO -eq $env:CINE3_PROJECT_OCIO) {',
      "  $env:OCIO = '" + ocio.replaceAll("'", "''") + "'",
      '}',
      "$env:CINE3_PROJECT_OCIO = '" + ocio.replaceAll("'", "''") + "'",
      '',
    ].join('\r\n') : ''
    await replaceFile(path.join(runtime, 'activate.ps1'), color + "$env:Path = '" + prefix.replaceAll("'", "''") + ";' + $env:Path\r\n")
  } else {
    await replaceFile(path.join(runtime, 'activate'), shellColor(ocio) + 'export PATH=' + quoteShell(prefix) + ':"$PATH"\n')
  }
}

async function installMcp(scratch, runtime, { python, addon }, { wave, node, fontpool }, kinema) {
  const directory = path.join(runtime, 'mcp')
  const commands = path.join(runtime, 'commands')
  await mkdir(directory, { recursive: true })
  await mkdir(commands, { recursive: true })
  for (const file of await readdir(new URL('./mcp/', import.meta.url), { withFileTypes: true })) {
    if (!file.isFile() || !file.name.endsWith('.py')) continue
    await replaceFile(path.join(directory, file.name), await readFile(new URL('./mcp/' + file.name, import.meta.url)))
  }
  await replaceFile(path.join(directory, 'settings.json'), JSON.stringify({ addon }, null, 2) + '\n')
  const cli = path.join(directory, 'cli.py')
  if (process.platform === 'win32') {
    await replaceFile(path.join(commands, 'cine3-mcp.cmd'), [
      '@echo off', 'setlocal DisableDelayedExpansion', batchPath(python) + ' -E -s ' + batchPath(cli) + ' %*',
      'exit /b %errorlevel%', '',
    ].join('\r\n'))
  } else {
    await replaceFile(path.join(commands, 'cine3-mcp'), '#!/bin/sh\nexec ' + quoteShell(python) + ' -E -s ' + quoteShell(cli) + ' "$@"\n', 0o755)
  }
  const servers = {
    cine3_blender: { command: python, args: ['-E', '-s', cli, 'serve'] },
    wave: { command: wave, args: ['--wave-mcp'] },
    fontpool: { command: node, args: [fontpool] },
  }
  const codexServers = { ...servers }
  const kinemaHeaders = path.join(directory, 'kinema-headers')
  if (kinema) {
    // The key stays out of every file: Claude Code reads KINEMA_API_KEY or, through the helper, the key
    // `kinema login --key` stored in the Keychain for this server. Codex reads KINEMA_API_KEY.
    await replaceFile(kinemaHeaders, [
      '#!/bin/sh',
      'key=$(/usr/bin/security find-generic-password -s kinema -a ' + quoteShell(kinema) + ' -w 2>/dev/null) || key=',
      'case $key in',
      "  '' | *[!A-Za-z0-9_-]*) printf '{}\\n' ;;",
      '  *) printf \'{"Authorization":"Bearer %s"}\\n\' "$key" ;;',
      'esac',
      '',
    ].join('\n'), 0o755)
    servers.kinema = {
      type: 'http',
      url: kinema + '/mcp',
      headers: { Authorization: 'Bearer ${KINEMA_API_KEY:-}' },
      headersHelper: quoteShell(kinemaHeaders),
    }
    codexServers.kinema = { url: kinema + '/mcp', bearer_token_env_var: 'KINEMA_API_KEY' }
  } else {
    await rm(kinemaHeaders, { force: true })
  }
  const configs = {
    '.codex/config.toml': Object.entries(codexServers).map(([name, server]) => [
      '[mcp_servers.' + name + ']', ...Object.entries(server).map(([key, value]) => key + ' = ' + JSON.stringify(value)), '',
    ].join('\n')).join('\n'),
    '.mcp.json': JSON.stringify({ mcpServers: servers }, null, 2) + '\n',
  }
  const index = path.join(directory, 'config-hashes.json')
  const hashes = JSON.parse((await ifPresent(readFile(index, 'utf8'))) ?? '{}')
  for (const [name, config] of Object.entries(configs)) {
    const target = path.join(path.dirname(scratch), name)
    await mkdir(path.dirname(target), { recursive: true })
    const current = await ifPresent(readFile(target, 'utf8'))
    if (current === undefined) {
      try {
        await writeFile(target, config, { flag: 'wx' })
      } catch (error) {
        if (error.code !== 'EEXIST') throw error
        continue
      }
    } else if (current !== config) {
      if (digest(current) !== hashes[name]) {
        console.error('Preserved ' + target + '. Cine3 MCP entries for this project:\n' + config)
        continue
      }
      await replaceFile(target, config)
    }
    hashes[name] = digest(config)
  }
  await replaceFile(index, JSON.stringify(hashes, null, 2) + '\n')
  return commands
}

async function installGuide(target, instructions, index) {
  const current = (await ifPresent(readFile(target, 'utf8'))) ?? ''
  const prior = JSON.parse((await ifPresent(readFile(index, 'utf8'))) ?? '{}')
  const legacy = JSON.parse(await readFile(new URL('./legacy-guide.json', import.meta.url), 'utf8'))
  const sectionBreak = /(?=^## Cine3 )/m
  const missing = new Map()
  const hashes = {}
  for (const section of instructions.split(sectionBreak).filter(Boolean)) {
    const body = section.trimEnd().replaceAll('\r\n', '\n')
    const lines = body.split('\n')
    missing.set(lines[0], body)
    hashes[lines[0]] = [lines.length, digest(body)]
  }

  const firstHeading = missing.keys().next().value
  let updated = current.split(sectionBreak).map(section => {
    const heading = section.split(/\r?\n/, 1)[0]
    if (!missing.has(heading)) return section
    const body = missing.get(heading)
    missing.delete(heading)
    const candidates = [hashes[heading], ...(legacy[heading] ?? [])]
    if (prior[heading]) candidates.push(prior[heading])
    candidates.sort((a, b) => b[0] - a[0])
    for (const [lines, hash] of candidates) {
      const prefix = section.split('\n', lines).join('\n').replace(/\r$/, '')
      if (digest(prefix.replaceAll('\r\n', '\n')) === hash) {
        const replacement = prefix.includes('\r\n') ? body.replaceAll('\n', '\r\n') : body
        return replacement + section.slice(prefix.length)
      }
    }
    console.error('Preserved locally edited project instructions under ' + heading)
    return section
  }).join('')
  const firstSection = updated.search(/^## Cine3 /m)
  if (missing.has(firstHeading) && firstSection !== -1) {
    const newline = updated.includes('\r\n') ? '\r\n' : '\n'
    const introduction = missing.get(firstHeading).replaceAll('\n', newline)
    updated = updated.slice(0, firstSection) + introduction + newline + newline + updated.slice(firstSection)
    missing.delete(firstHeading)
  }
  if (missing.size) updated += (updated ? '\n\n' : '') + [...missing.values()].join('\n\n') + '\n'
  if (updated !== current) await replaceFile(target, updated)
  await replaceFile(index, JSON.stringify(hashes, null, 2) + '\n')
}

async function initializeProgress(project, status = '# Project progress\n\nWorkspace initialized.\n') {
  const progress = path.join(project, 'progress')
  await mkdir(progress, { recursive: true })
  try {
    await writeFile(path.join(progress, 'status.md'), status, { flag: 'wx' })
  } catch (error) {
    if (error.code !== 'EEXIST') throw error
  }
}

async function migrateLegacyWorkspace(root, scratch) {
  const runtime = path.join(root, '.cine3')
  if (!(await ifPresent(lstat(runtime)))?.isDirectory()) return
  const markers = ['skill-hashes.json', 'guide-hashes.json', 'tools.json', 'natron.json']
  const entries = await readdir(runtime)
  if (!markers.some(name => entries.includes(name))) return

  const previous = JSON.parse((await ifPresent(readFile(path.join(runtime, 'skill-hashes.json'), 'utf8'))) ?? '{}')
  const skills = new Set()
  for (const key of Object.keys(previous)) {
    const location = skillLocation(key)
    if (location?.home === claudeHome) {
      skills.add(path.join(location.home, location.skill))
    }
  }
  const relativePaths = [...skills]
  const guide = await ifPresent(readFile(path.join(root, 'AGENTS.md'), 'utf8'))
  if (guide && /^## Cine3 /m.test(guide)) relativePaths.push('AGENTS.md')
  relativePaths.push('.cine3')
  const moves = []
  for (const relative of relativePaths) {
    const source = path.join(root, relative)
    if (!await ifPresent(lstat(source))) continue
    const destination = path.join(scratch, relative)
    if (await ifPresent(lstat(destination))) {
      throw new Error('Both legacy and scratch workspaces contain ' + relative + '. Resolve the two paths before rerunning cine3-init.')
    }
    if (path.relative(source, await realpath(source))) throw new Error('Cannot migrate linked project path ' + source)
    const parent = path.dirname(destination)
    await mkdir(parent, { recursive: true })
    if (path.relative(parent, await realpath(parent))) throw new Error('Cannot migrate into linked project path ' + parent)
    moves.push({ source, destination })
  }
  if (await ifPresent(lstat(path.join(root, 'progress')))) {
    const status = await ifPresent(readFile(path.join(root, 'progress', 'status.md'), 'utf8'))
    const resume = 'Earlier checkpoints and their relative media paths are in the [original progress directory](../../progress/). Open an earlier scene there, then save a new checkpoint in cinescratch/progress/ with relative paths remapped.'
    await initializeProgress(scratch, (status ?? '# Project progress') + '\n\n## Workspace migration\n\n' + resume + '\n')
  }
  for (const { source, destination } of moves) await rename(source, destination)
  await writeSkillIndex(path.join(scratch, '.cine3', 'skill-hashes.json'), previous)
  if (skills.size) {
    await removeEmptyDirectory(path.join(root, claudeHome))
    await removeEmptyDirectory(path.join(root, path.dirname(claudeHome)))
  }
}

export async function prepareProject(directory) {
  let root = await realpath(directory)
  if (path.basename(root) === 'cinescratch' && await ifPresent(lstat(path.join(root, '.cine3', 'root-guide-hashes.json')))) {
    root = path.dirname(root)
  }
  const scratch = path.join(root, 'cinescratch')
  await Promise.all([scratch, path.join(root, 'raws'), path.join(root, 'output')].map(dir => mkdir(dir, { recursive: true })))
  if (path.relative(scratch, await realpath(scratch))) throw new Error('Expected project working directory at ' + scratch)
  await migrateLegacyWorkspace(root, scratch)
  const runtime = path.join(scratch, '.cine3')
  await mkdir(runtime, { recursive: true })
  const instructions = (await readFile(instructionsFile, 'utf8')).split(/(?=^## Cine3 )/m)
    .filter(section => !section.startsWith(checkoutHeading + '\n')).join('')
    .replaceAll('](.agents/skills/', '](../.agents/skills/')
  await installGuide(path.join(scratch, 'AGENTS.md'), instructions, path.join(runtime, 'guide-hashes.json'))
  await installGuide(path.join(root, 'AGENTS.md'), rootGuide, path.join(runtime, 'root-guide-hashes.json'))
  await installGuide(path.join(root, 'CLAUDE.md'), '## Cine3 workspace\n\n@cinescratch/AGENTS.md', path.join(runtime, 'claude-guide-hashes.json'))
  return scratch
}

export async function initializeProject(project, native, ocio, mcp, kinema) {
  const runtime = path.join(project, '.cine3')
  await mkdir(runtime, { recursive: true })
  await replaceFile(path.join(runtime, '.gitignore'), '*\n')
  for (const name of ['camera_metadata.py', 'dcp_project.py', 'delivery_inspect.py', 'patch_meter.py', 'render_chunks.py', 'render_qc.py', 'render_stream.py']) {
    await replaceFile(path.join(runtime, name), await readFile(new URL('./' + name, import.meta.url)))
  }
  await replaceFile(path.join(runtime, 'ACKNOWLEDGMENTS.md'), await readFile(new URL('../ACKNOWLEDGMENTS.md', import.meta.url)))
  await initializeProgress(project)
  const skills = await installSkills(project, runtime, kinema)
  await retireLaunchers(runtime)
  const commands = mcp && await installMcp(project, runtime, mcp, native, kinema)
  await installEnvironment(runtime, native, ocio, commands)
  if (ocio) await replaceFile(path.join(runtime, 'blender-env.json'), JSON.stringify({ OCIO: ocio }, null, 2) + '\n')
  await replaceFile(path.join(runtime, 'tools.json'), JSON.stringify(native, null, 2) + '\n')
  for (const name of ['natron.json', 'natron-env.json']) await rm(path.join(runtime, name), { force: true })
  return skills
}
