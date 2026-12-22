# Development workflow

Read the repository's instructions, nearby code, manifest and check commands before editing. Prefer its existing patterns. Scope the change to the request, including affected callers. Treat unexpected edits as work by the user or another agent; adapt around them.

After the last edit, run the smallest relevant checks that cover the behavior, its callers and requested edge cases. Inspect the real result before declaring success. Report commands actually run, outcomes, and unverified items or blockers. Label inferences separately from observations.

Before a requested commit, check the target repository's conventions, hooks and commit template, including whether configured paths exist. Stage only the requested changes. Never transplant another machine's global Git configuration.

Use the active project's reviewed settings. A profile separates configuration, not access to the filesystem or environment. Use a separate OS user or machine for stronger isolation. If browser work is necessary, use a separate temporary browser environment, not an existing session or another machine's CDP endpoint.
