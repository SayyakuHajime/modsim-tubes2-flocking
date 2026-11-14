#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
netlogo_home="${NETLOGO_HOME:-$HOME/.local/share/netlogo/NetLogo-6.4.0-64}"
if [[ "${1:-}" == "--help" ]]; then
  printf 'Usage: %s\nOpens FlockLab.nlogo in NetLogo Desktop. Override runtime with NETLOGO_HOME.\n' "$0"
  exit 0
fi
if [[ ! -f "$netlogo_home/netlogo-gui.sh" ]]; then
  printf 'NetLogo runtime not found: %s\nSet NETLOGO_HOME to your NetLogo installation.\n' "$netlogo_home" >&2
  exit 2
fi
cd -- "$netlogo_home"
exec bash "$netlogo_home/netlogo-gui.sh" "$project_dir/FlockLab.nlogo"
