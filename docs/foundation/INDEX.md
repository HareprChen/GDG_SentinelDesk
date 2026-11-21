# Foundation index

The router for this codebase. **Every agent reads this file first, before touching any code.**
Match the task to the keywords below, load the matching system docs in full, and state the
ripple (which other systems this change could reach) before writing anything.

Kept short on purpose: one row per system. Detail lives in `systems/<system>.md`.
Format and rules: the Foundation reference in the Counterpoint plugin (`foundation.md`).

Last reviewed: <YYYY-MM-DD> by <name>

## Systems

| System | Keywords | Doc | Last reviewed | Owner |
|---|---|---|---|---|
| <system-name> | <comma, separated, words, a, task, might, use> | systems/<system-name>.md | <YYYY-MM-DD> | <person> |

## Groups (optional)

Name a tier when several systems should be read as one thing, for example the AI layer.

| Group | Systems | Why they travel together |
|---|---|---|
| <group> | <system, system> | <one line> |

## Cross-system dependencies

Foundational work routes through here before any code is written. One line per link that
crosses a boundary: what changes at one end, and what that reaches at the other.

- <system A> -> <system B>: <what flows, and what breaks if A changes>

## Open flags

Anything carrying a review-needed flag in the Foundation, with the file and the reason. Resolve
a flag only together with the change that fixes it.

- <none>
