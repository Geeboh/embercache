# Agent and prompt caches

This reference explains the boundary between the skill and inference caching. The skill itself does not change model routing, tool schemas, context compression, provider settings or process supervision.

## Preserve stable request prefixes

Keep durable instructions and tool definitions stable within a worker's task. Add task results as the conversation progresses. Repeatedly rewriting old history, reordering tool schemas, injecting changing status into the system prompt, or switching models can reduce reuse. A stable text prefix is helpful only when the provider actually supports and retains a compatible prompt/KV cache; identical text is not a guarantee of a hit.

Prompt caching primarily reuses prefill work; it does not eliminate generation work. Model-specific caches and tokenizer/layout differences mean that switching to a smaller model is not equivalent to reusing the larger model's prefix. Keep a worker on a suitable model for its subtask rather than routing every turn independently.

Native package/build caches are separate from prompt/KV caching. The former reuse packages or artifacts with tool-defined keys; the latter reuse inference state. A semantic response cache that returns an old answer is a third mechanism and needs its own correctness evaluation.

## OMP registration

The installer adds the portable skill to the selected OMP agent directory and a short managed block in `RULES.md`. Current OMP passes sticky rules to task subagents, while `AGENTS.md` files are filtered from those subagents. The detailed skill is loaded on demand. This is an instruction mechanism, not an execution hook that forces every shell command through a cache.

Global means the selected OS user and OMP profile. Other profiles/users need their own registration. The installer does not enable disabled skill providers or override project rules. Start a fresh session after installation; use `omp skill list --json` or `/skill:embercache` to check discovery on a version supporting those commands.

## Optional integrations

Grounded Docs and configuring the existing Headroom runtime managed by Tersio are separate optional integrations; neither is part of this skill's installation. Use one owner for the Headroom process and one owner for conversation compaction. Inspect actual runtime versions/settings, preserve upstream routes, and verify after restart.

Do not infer prompt-cache effectiveness from a compression ratio. Measure completed-task time and acceptance, total input/output tokens including workers/retries, upstream cache-read tokens where available, proxy overhead and build/package cache hits. Compare fixed revisions and equivalent tasks. A failure fixed on a later attempt belongs in the total.

## Primary sources

- OMP skill discovery: https://github.com/can1357/oh-my-pi/blob/main/docs/skills.md
- OMP sticky rules and task subagents: https://github.com/can1357/oh-my-pi/blob/main/docs/context-files.md
- vLLM prefix caching design: https://docs.vllm.ai/en/latest/design/prefix_caching/

Source behavior reviewed 2026-11-29. Provider-specific retention and accounting must be checked for the actual deployed inference server.
