# Experimental records

## `spark-tts-stage3-original-2026-12-10.ipynb`

This is the original executed notebook, preserved **unchanged** as the primary
experimental record. It is the Stage 3 run only: `max_steps=900`, learning rate
`5e-5`, starting from the Stage 2 checkpoint. Its 900 steps are additional
steps, not the full 1,500-step schedule.

The notebook contains the original outputs, including the Stage 3 final training
metrics and embedded audio players. Those outputs are the source of:

- `results/stage3_train_metrics.json`
- the eight WAV files in `samples/`

### Why it is kept separately

The notebook is not a clean, portable artifact:

- hardcoded Kaggle paths (`/kaggle/working/...`);
- Kaggle and Colab metadata in the notebook header;
- stale prose ("The default is 600 steps") that does not match the 900-step run;
- a leftover `FileLink("khmer_sparktts_step600.zip")` cell from an earlier stage;
- the full pipeline is split across earlier Colab/Kaggle sessions that were not
  preserved.

The cleaned implementation is in
[`../01_train_khmer_sparktts.ipynb`](../01_train_khmer_sparktts.ipynb). The
original is retained for provenance and to avoid rewriting history.

## Missing records

The following items were not available when this repository was assembled:

- Stage 1 and Stage 2 notebooks or final metrics;
- per-step training logs / `trainer_state.json` for any stage;
- Stage 1 and Stage 2 checkpoints;
- a separate held-out evaluation set or objective TTS metrics.

No attempt has been made to reconstruct or invent them.
