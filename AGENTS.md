## Workspace Agent Guide

Use the local skills in `.agents/skills` when they materially improve the task.

Preferred workflow for non-trivial coding work:
- Start from `karpathy-guidelines` to surface assumptions, keep scope tight, and define verification.
- Use `brainstorming` before implementation when the request is underspecified.
- Use `writing-plans` to produce a short execution plan with explicit checks.
- Use `test-driven-development` for fixes and feature work whenever tests are practical.
- Use `systematic-debugging` when the root cause is unclear.
- Use `requesting-code-review` and `verification-before-completion` before declaring success.

Operating rules:
- Keep changes surgical and tied directly to the request.
- Prefer the simplest implementation that satisfies the approved scope.
- Verify with tests, reproductions, or concrete checks before finishing.
- If ambiguity remains high or the tradeoffs are non-obvious, stop and clarify before coding.

Knowledge wiki rules:
- Keep `knowledge_wiki/` as a lightweight markdown layer between raw sources and downstream coding decisions.
- Do not overwrite raw sources from the wiki. Raw files remain the source of truth.
- Update wiki pages only from human-confirmed artifacts or stable, high-value summaries.
- Use the wiki for style rules, boundary cases, counterexamples, storyline candidates, index, and log updates.
- Do not introduce complex review agents, batch ingest systems, or search infrastructure just to maintain the wiki.
