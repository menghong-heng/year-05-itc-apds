# Results and evaluation

## What is preserved

| Item | Status | Source |
|---|---|---|
| Stage 1 step count and learning rate | Verified | Original experiment record |
| Stage 2 step count and learning rate | Verified | Original experiment record |
| Stage 3 step count, learning rate, warmup, batch configuration | Verified | Original notebook and saved `training_args.bin` |
| Stage 3 final aggregate training loss | Verified | Original notebook output |
| Stage 3 runtime, throughput, epochs | Verified | Original notebook output |
| Per-step training log / loss curve | **Not preserved** | No checkpoint `trainer_state.json` or per-step log survives |
| Stage 1 and Stage 2 final metrics | **Not preserved** | No surviving log |
| Objective TTS metrics (MOS, WER, CER, speaker similarity) | **Not measured** | No formal evaluation was run |
| Qualitative listening observations | Recorded | Listening notes from the three stages |

The one-row-per-stage summary is in [`training_history.csv`](training_history.csv).
Stage 3 metrics are also stored in machine-readable form in
[`stage3_train_metrics.json`](stage3_train_metrics.json).

## Why there is no loss curve

A loss curve requires per-step or per-evaluation loss values. The surviving
notebook contains only the final aggregate `train_loss = 3.9949` for Stage 3,
and the distributed checkpoint contains model weights plus `training_args.bin`,
not `trainer_state.json`. Plotting a curve from a single value would fabricate
data, so no `loss_curves.png` is included.

If the original Colab/Kaggle run directories are recovered, place
`trainer_state.json` or the `training_log.csv` files under
`results/raw/` and plot them with the original step indices.

## Qualitative evaluation

The observations below are **qualitative listening impressions**, not a formal
or quantitative evaluation. They are reproduced as reported by the author.

| Checkpoint | Cumulative steps | Observation |
|---|---:|---|
| Stage 1 | 200 | Incorrect pronunciation; missing or incorrect words |
| Stage 2 | 600 | Improved pronunciation; speech still somewhat unnatural |
| Stage 3 | 1,500 | Significant qualitative improvement, including correct pronunciation of a previously problematic test sentence |

BiCodec reconstruction was also tested and successfully reconstructed Khmer
speech from ground-truth tokens. The reconstructed sample is included as
`samples/08_bicodec_reconstruction.wav`; it verifies the unchanged codec path,
not the TTS quality.

## Inference smoke test

The original Stage 3 notebook generated a 2.81-second WAV for the Khmer sentence
`ថ្ងៃនេះ អ្នក ចង់ ទៅ ញ៉ាំ អី ជាមួយ ខ្ញុំ` using temperature 0.7, top-k 50, and
top-p 0.95. Six additional prompted samples (three train, three validation) were
generated, and one 20-second generation reached the configured token limit.
These are runtime observations, not quality metrics.

The generated WAV files are in [`../samples/`](../samples/) with a manifest that
records the text, split, duration, sample rate, and decoding settings.

## Recommended evaluation protocol (proposed, not performed)

1. Select a held-out Khmer test set that is disjoint from fine-tuning data.
2. Measure intelligibility with an ASR system (CER/WER) and naturalness with a
   5-point MOS panel; report confidence intervals and rater count.
3. Measure speaker similarity with embeddings for the prompt/reference speaker.
4. Compare Stage 1, Stage 2, and Stage 3 checkpoints under identical decoding
   settings, plus the un-fine-tuned Spark-TTS baseline.
5. Report latency and real-time factor (RTF) on the same T4 hardware.
