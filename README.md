# OtterDev

Private Linux development profile for OMP with interactive, inspectable herdr-core terminals. The extension reminds the agent how to delegate; it does not disable tools or sandbox credentials. Do not publish until content, licenses and redistribution rights have been reviewed.

## Install

**Recommended and tested on Linux x86-64:** [Node.js 24.24.0 LTS](https://nodejs.org/dist/v24.24.0/), [CPython 3.14.11](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215) and Bun 1.4.2, with Bash and GNU coreutils.

**Minimum versions by component:** The installer runs on Python 3.8+, but OMP Python Eval requires Python 3.9+. The verification script requires Bun 1.4+. Check which interpreter OMP uses with `omp --profile otter-dev setup python --check`.

Verified releases: [OMP 19.8.9](https://github.com/can1357/oh-my-pi/releases/tag/v19.8.9) (`omp-linux-x64`, MIT) and [herdr-core 0.1.23](https://github.com/herdrdev/herdr-core/tree/v0.1.23) ([release manifest](https://releases.herdr.dev/core/0.1.23/manifest.json), Apache-2.0). If absent, install from those releases after checking their published SHA-256 values. Install `herdr-core` as `hc` or link it on PATH. This repository ships neither executable.

Run from this checkout. Use the official login UI, then enter three exact `provider/model` selectors from the same provider. No credentials belong in these variables. HC starts with its own login environment. If the network requires a local proxy, configure a credential-free `PI_PROXY` in the active profile's `agent/.env` locally. The installer and rollback never manage that file.

```bash
omp --profile otter-dev login
omp --profile otter-dev models --no-extensions
read -r -p 'default smol judge: ' main smol judge
scripts/install.sh --preview --models "$main" "$smol" "$judge"
scripts/install.sh --models "$main" "$smol" "$judge"
scripts/verify.sh                 # base inventory and reminder checks
scripts/verify.sh --requests      # also uses account quota, once per distinct model
```

See [setup requirements](SETUP.md) and [acceptance](tests/hc-smoke.md). The base install keeps MCP empty. Optional plugins are profile-local and independent of the base installer and its rollback.

- [context-mode 2.2.23](https://github.com/mksglu/context-mode) (Elastic-2.0, Node ≥24.15): `omp --profile otter-dev plugin install context-mode@2.2.23`. This version registers `ctx_execute`, `ctx_index` and `ctx_search` directly; do not add a second MCP server. Give `ctx_index` exactly one of `path`, `content` or `url`, omitting the other fields entirely.
- [@ff-labs/pi-fff 0.12.1](https://github.com/dmtrKovalenko/fff) (MIT): its stock Pi TUI entry fails on OMP 19.8.9. Use the [reviewed OMP adapter from PR 1025](https://github.com/dmtrKovalenko/fff/pull/1025/changes/52497b07a00d55b42306559962b89e6c5c8f4c46) until released. In a private directory outside this checkout, unpack the npm release, add `src/{core,omp,tui}.ts` from that revision, and run `npm pkg set 'omp.extensions[0]=./src/omp.ts' 'dependencies.@sinclair/typebox=0.34.52'`, then `npm install --omit=dev --legacy-peer-deps --ignore-scripts` and `omp --profile otter-dev plugin link "$PWD"`. Keep the linked directory. Use `fffind` and `ffgrep` inside OMP; do not replace the built-in tools.

In the profile's local `agent/.env`, set `CONTEXT_MODE_DATA_DIR`, `FFF_FRECENCY_DB` and `FFF_HISTORY_DB` to separate absolute directories inside the profile. Set `FFF_ENABLE_HOME_SCAN=0`, `FFF_ENABLE_ROOT_SCAN=0` and `FFF_FOLLOW_SYMLINKS=0` to limit indexing. Restart OMP after changing plugins; check `omp --profile otter-dev plugin doctor` and rerun `scripts/verify.sh`.

## Update and undo

Review new repository files locally. Restart sessions after applying. Repeat installs reuse local choices; pass `--models` again to change them. The installer refuses unknown or locally edited conflicts. Compare and reconcile those yourself before updating. Use a separate `--config` overlay outside this checkout for personal overrides.

```bash
scripts/install.sh --preview
scripts/install.sh
scripts/verify.sh
scripts/install.sh --rollback --preview  # inspect the latest changing install
scripts/install.sh --rollback            # only if you want to undo it
```

Journals and backups stay in `.otter-dev-install/` beside the profile's `agent/` directory. Rollback leaves later edits, nonempty directories, login and runtime state alone; `.undone` journals retain backups. An unchanged install adds no rollback step.

## Everyday commands

```bash
omp --profile otter-dev config path
omp --profile otter-dev
hc run --bg --name otter-parent --cwd "$PWD" omp --profile otter-dev
hc attach otter-parent
```

Inside an HC parent, read `hc --skill` before delegation. Set `repo` and `task` to the assigned repository and a reviewed task file. Run the helper from this checkout. Set `child` to the returned address. Use `Ctrl+\` to detach.

```bash
scripts/child.sh review "$repo" "$task"
hc ls --table
hc get "$child"
hc read --lines 40 "$child"
hc attach --observe "$child"     # or hc attach "$child" to take control
hc wait "$child" --timeout 90
# After reading and accepting the result, only for your own terminal:
hc kill "$child"
hc rm "$child"
```
