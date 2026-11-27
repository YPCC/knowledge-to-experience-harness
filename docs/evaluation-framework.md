# Evaluation Framework — Clarity & Technical Accuracy

Lightweight checks for every generated video before it is considered “trusted.”

## Clarity Checks

- Script length matches target (60–120s).
- One main idea per video; progressive disclosure.
- Visuals support (do not contradict) the narration.
- On-screen text is sparse and high-contrast.
- Transcript is complete and timestamped.

## Technical Accuracy Checks

- Claims traceable to the source (GitHub commit, paper section, document span).
- No invented numbers, APIs, or results.
- Grounding statements (coding systems, versions, architecture) match source.
- Decision traces / provenance claims are accurate.

## Process

1. Automated: Compare key phrases in script against extracted source text.
2. Human review gate (optional but recommended for high-stakes domains).
3. Record evaluation result in the metadata provenance block.
4. Flag videos that fail for regeneration.

This framework is modular and can be extended with automated scoring or SME review workflows.

## Replay-Style Regression (Phase 4)

- `save_replay_fixture(vid_id, script, source_excerpt, out_dir)` writes `{vid_id}.replay.json`.
- `check_regression(vid_id, current_script, out_dir)` compares a new run against the saved baseline (token overlap).
- Useful for catching silent drift when stages or prompts change.

## Observability Trace

- `add_trace(eval_result, stage_times, provider)` attaches a lightweight trace block (provider + stage timings).
- Results continue to be written to `{vid_id}.evaluation.json` and can be stored in metadata.
