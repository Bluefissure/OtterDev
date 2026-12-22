#!/bin/bash
set -euo pipefail
if [[ $# != 3 || -z ${HC_TERMINAL_ID:-} ]]; then
  echo 'Inside HC: child.sh NAME REPOSITORY TASK_FILE' >&2
  exit 2
fi
repo=$(realpath -e -- "$2")
task=$(realpath -e -- "$3")
[[ -d $repo && -f $task && -r $task ]] || { echo 'Invalid repository or task file' >&2; exit 2; }
parent=$HC_TERMINAL_ID
prompt="Read the task file at ${task}. Work only in the assigned repository. Do not delegate. Report completion or blockers via hc send ${parent}, with a short summary and the absolute result path."
exec hc run --bg --name "$1" --cwd "$repo" omp --profile otter-dev "$prompt"
