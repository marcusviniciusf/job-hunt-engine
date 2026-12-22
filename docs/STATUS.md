# Project status

Updated 2026-12-22 09:59 America/Sao_Paulo

[JHE-002](../tasks/engine/tasks.json) on main adds neutral collection, keyword and title filters and optional mobile triage. Older callers needing the mobile output must use `--profile react-native`. No services or blockers.

[Offline validation](../AGENTS.md) passed 33 tests and example checks. Five public feeds responded to the broad keyword smoke test. Leads require manual verification. Next optional check is comparing title-only precision on a user-provided employer catalog. [CI](https://github.com/marcusviniciusf/job-hunt-engine/actions).
