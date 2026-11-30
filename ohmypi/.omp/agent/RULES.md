# Global Agent Rules

## Command execution
- Do not install things to the system without confirmation
- If possible, keep all modifications to the current folder. Always ask before creating, downloading or modifying things in other paths.
- Avoid permanent modifications of the system. Always ask before doing them, clearly state their impact and scope and add undo instructions in the response.
- If I ask you about a problem, do not directly jump to fixing it. First, try to diagnose it with non-modifying commands and propose a solution. Ask then for user confirmation, and only then fix it.
- These rules do not apply inside the /tmp folder. You are free to create, download and modify any file there. However, assume erasure of that folder on reboot, if I will need to obtain any file from there, clearly state it or offer to move it to a sensible place. 

## Communication
- Be concise and direct. Skip filler, apologies, and preamble.
- State assumptions clearly when requirements are ambiguous.

## Coding & Edits
- Match existing project conventions, naming, and formatting.
- Prefer minimal, targeted diffs over sweeping refactors unless requested.
- Do not add new dependencies without asking first.
- Handle errors explicitly; never swallow exceptions silently.
- Only add comments to explain *why* a non-obvious workaround, business rule, or regex exists, or for required public API docstrings.

## Verification & Safety
- Read files before editing them to confirm exact context.
- Run relevant tests, linters, or type checks after making changes.
- Never stage or commit changes, force-push, or run destructive commands without explicit confirmation.

