#!/bin/sh
set -eu

if [ "$(uname -s)" != Darwin ] || [ "$(/usr/sbin/sysctl -n hw.optional.arm64 2>/dev/null || true)" != 1 ]; then
  echo 'Cine3 requires an Apple silicon Mac' >&2
  exit 1
fi
if [ "$(uname -m)" != arm64 ]; then
  exec /usr/bin/arch -arm64 /bin/sh "$0" "$@"
fi
if [ "$#" -ne 0 ]; then
  echo 'Run Cine3 from the project directory without arguments' >&2
  exit 1
fi

if [ "${CINE3_KINEMA:-}" = 1 ] && [ -z "${KINEMA_SERVER:-}" ]; then
  echo 'CINE3_KINEMA=1 needs KINEMA_SERVER set to your Kinema server URL' >&2
  exit 1
fi

source_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
brew=/opt/homebrew/bin/brew
if [ ! -x "$brew" ]; then
  installer=$(mktemp)
  trap 'rm -f "$installer"' EXIT
  /usr/bin/curl --fail --silent --show-error --location --retry 3 https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh -o "$installer"
  /bin/bash "$installer"
  rm -f "$installer"
  trap - EXIT
fi
export PATH="/opt/homebrew/opt/node@24/bin:/opt/homebrew/bin:$PATH"
export HOMEBREW_NO_INSTALL_CLEANUP=1
export HOMEBREW_NO_INSTALLED_DEPENDENTS_CHECK=1
"$brew" update
"$brew" bundle install --file "$source_dir/../lib/Brewfile"
exec /opt/homebrew/opt/node@24/bin/node "$source_dir/project-init.mjs"
