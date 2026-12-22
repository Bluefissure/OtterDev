#!/bin/bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
o() { timeout 30 omp --profile otter-dev "$@"; }
o --version
hc --version
agent=$(o config path)
[[ $agent == */profiles/otter-dev/agent && -d $agent/skills ]]
printf 'profile: %s\n' "$agent"
for f in AGENTS.md RULES.md; do cmp "$root/context/$f" "$agent/$f"; done
cmp "$root/config/mcp.example.json" "$agent/mcp.json"
cmp "$root/extensions/hc-subagents.ts" "$agent/extensions/hc-subagents.ts"
o config list --json > settings.json
o plugin list --json > plugins.json
o models --no-extensions --json > models.json
o render-system > system.txt
export agent root
env -u HC_TERMINAL_ID bun -e '
  const assert = require("node:assert/strict");
  const json = file => Bun.file(file + ".json").json();
  const settings = await json("settings");
  const check = (obj, prefix = "") => {
    for (const [k, v] of Object.entries(obj)) {
      const key = prefix + k;
      if (settings[key]) assert.deepEqual(settings[key].value, v, key);
      else if (v && typeof v === "object" && !Array.isArray(v)) check(v, key + ".");
      else assert.fail(`Unknown setting ${key}`);
    }
  };
  check(Bun.YAML.parse(await Bun.file(process.env.root + "/config/config.example.yml").text()));
  const roles = settings.modelRoles.value;
  const available = new Set((await json("models")).models.map(m => m.selector));
  const selected = ["default", "smol", "judge"].map(role => {
    const model = roles[role];
    assert(available.has(model), `Unavailable ${role}: ${model}`);
    console.log(role, model);
    return model;
  });
  assert.equal(new Set(selected.map(m => m.split("/")[0])).size, 1);
  await Bun.write("selected", [...new Set(selected)].join("\n") + "\n");
  const { npm, marketplace } = await json("plugins");
  assert.equal(marketplace.length, 0, "Unexpected marketplace plugin");
  const system = await Bun.file("system.txt").text();
  const reviewed = new Map([
    ["context-mode", ["2.2.23", "ctx_execute", "ctx_index", "ctx_search"]],
    ["@ff-labs/pi-fff", ["0.12.1", "fffind", "ffgrep"]],
  ]);
  for (const plugin of npm) {
    assert(reviewed.has(plugin.name), `Unexpected plugin: ${plugin.name}`);
    const [version, ...tools] = reviewed.get(plugin.name);
    assert.equal(plugin.version, version, `Review changed version of ${plugin.name}`);
    assert(plugin.enabled, `Disabled plugin: ${plugin.name}`);
    for (const name of tools) assert(system.includes(name), `Missing tool: ${name}`);
    console.log(plugin.name, version, tools.join(", "));
  }
  const extension = (await import(process.env.agent + "/extensions/hc-subagents.ts")).default;
  let start;
  extension({on(event, fn) { assert.equal(event, "before_agent_start"); start = fn; }});
  assert.equal(await start(), undefined);
  for (const id of ["t9", "t1b"]) {
    process.env.HC_TERMINAL_ID = id;
    const {message} = await start();
    assert.equal(message.customType, "hc-subagents");
    assert.equal(message.display, false);
    assert(message.content.includes(`hc send ${id}`));
    assert(message.content.includes("omp --profile otter-dev"));
  }
  console.log("settings, plugins, MCP file and reminder contract OK");
'
grep -Fq 'Development workflow' system.txt
grep -Fq 'Mandatory boundaries' system.txt
if grep -Eiq 'hyperframes|lavish|mcp__' system.txt; then
  echo 'Unexpected integration in system prompt' >&2; exit 1
fi
printf 'context and integration checks OK\n'
if [[ ${1:-} == --requests ]]; then
  while IFS= read -r model; do
    answer=$(env -u HC_TERMINAL_ID timeout 60 omp --profile otter-dev --model "$model" \
      --no-tools --no-skills --no-context-files --no-rules --no-session --no-title \
      --system-prompt 'Return only the requested literal.' -p 'Return exactly OK.' </dev/null)
    [[ $answer == OK ]] || { echo "Unexpected response: $model" >&2; exit 1; }
    printf '%s: OK\n' "$model"
  done < selected
fi
