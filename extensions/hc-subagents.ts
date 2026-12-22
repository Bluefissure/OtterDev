import type { ExtensionAPI } from "@oh-my-pi/pi-coding-agent";

export default function hcSubagents(pi: ExtensionAPI) {
  pi.on("before_agent_start", () => {
    const parent = process.env.HC_TERMINAL_ID;
    if (!parent) return;

    return {
      message: {
        customType: "hc-subagents",
        display: false,
        content: `HC parent for new children: ${parent}. Profile: otter-dev.
Delegate only through HC, not the built-in subagent tool. Read hc --skill before first delegation; follow that live manual. Start interactive children with hc run --bg --cwd set to the assigned repository and explicit argv: omp --profile otter-dev. Pass the initial prompt as one argument, never interpolated shell code.
Tell each child to report completion or blockers with hc send ${parent} (resolve here, not in the child). For remote work use the full returned address and confirm the cross-machine return route per hc --skill first. Put long tasks and results in files: reference the task path at launch; report only summary and result path. Read the actual result before declaring success. Bound every wait. Clean up only terminals created for this task.`,
      },
    };
  });
}
