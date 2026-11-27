import { join, resolve } from 'node:path'
import { executable, installDistribution, nativeArch, pathDirectories } from './distribution.mjs'

const version = '3.5.0'
const builds = {
  'darwin-arm64': ['macOS11_arm64_bin.tgz', 'b1f27d638ddca054db3f5ff866410d5b36f179770cee5591f116352b1853d957'],
  'darwin-x64': ['osx10.6_x86_64_bin.tgz', '69fcab29d555890434e90c91f7a2b86f0a21551f194dd816a8681d0f7e99a01d'],
  'linux-x64': ['linux_x86_64_bin.tgz', '0d1da052de22396f4141c5ca3ee0c17a434bc142048a327dd86565a9f20d0c13'],
  'win32-arm64': ['win_arm64_exe.zip', 'e154c7e4db8e25ad1720280190edd344a16ce89c48ac8af52878221cce1ce787'],
  'win32-x64': ['win64_exe.zip', 'c80f78ba30e715079a00a14c2e7c9f533c58e6c8fdbc27f2d32b3d7813f9d132'],
}

async function findSuite(directories) {
  for (const directory of directories) {
    const [iccdump, dispcal] = await Promise.all([
      executable(directory, 'iccdump'), executable(directory, 'dispcal'),
    ])
    if (iccdump && dispcal) return { iccdump, dispcal }
  }
}

export async function ensureArgyll(toolsDirectory) {
  if (process.env.CINE3_ARGYLL_DIR) {
    const root = resolve(process.env.CINE3_ARGYLL_DIR)
    const existing = await findSuite([root, join(root, 'bin')])
    if (existing) return existing
    throw new Error('CINE3_ARGYLL_DIR must contain iccdump and dispcal: ' + root)
  }
  const existing = await findSuite(pathDirectories())
  if (existing) return existing
  const platform = process.platform + '-' + await nativeArch()
  const build = builds[platform]
  if (!build) {
    process.stderr.write('No managed ArgyllCMS for ' + platform + '. For display measurement, supply iccdump and dispcal through CINE3_ARGYLL_DIR or PATH.\n')
    return {}
  }
  const [archive, sha256] = build
  const folder = 'Argyll_V' + version
  const name = folder + '_' + archive
  return installDistribution(toolsDirectory, {
    tool: 'argyll', name, folder, sha256,
    url: [
      'https://github.com/eoyilmaz/argyllcms-binaries/releases/download/' + version + '/' + name,
      'https://www.argyllcms.com/' + name,
    ],
  }, root => findSuite([join(root, 'bin')]))
}
