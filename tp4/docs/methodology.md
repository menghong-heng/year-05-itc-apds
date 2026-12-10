# Methodology

## 1. Task and model

The task is Khmer text-to-speech with the open-source Spark-TTS 0.5B model.
Spark-TTS couples a Qwen2.5-style causal language model with BiCodec, a
single-stream speech codec. The language model predicts discrete speech tokens
conditioned on text; BiCodec reconstructs a waveform from those tokens.

The fine-tuning in this project updates **only the language model**. BiCodec,
including its Wav2Vec2 feature extractor and decoder, is frozen and reused from
the base checkpoint. This keeps the audio codec and the text-to-speech interface
unchanged while adapting the text-to-token mapping to Khmer.

| Component | Role during this project |
|---|---|
| Qwen2 causal LM (0.5B) | Fine-tuned in all three stages |
| BiCodec global tokens | Frozen; encode speaker/timbre information |
| BiCodec semantic tokens | Frozen; encode phonetic content |
| Wav2Vec2 XLSR-53 | Frozen; used by BiCodec during encoding |

## 2. Dataset

- **Source:** `djsamseng/openslr-khmer-tts-asr` on Hugging Face, derived from
  OpenSLR SLR42 (Khmer TTS/ASR).
- **Size:** 2,906 utterances, approximately 3 hours 58 minutes, 16 female
  speakers, 48 kHz FLAC.
- **Fields used:** `khmer` transcripts and `audio`. The `english` and
  `transliteration` fields were not used for training.
- **License:** CC BY-SA 4.0 (dataset card). Refer to the upstream sources for
  the original terms.

Every utterance is converted to a single supervised fine-tuning string:

```text
<|task_tts|><|start_content|>{Khmer transcript}<|end_content|>
<|start_global_token|>{32 BiCodec global tokens}<|end_global_token|>
<|start_semantic_token|>{semantic tokens}<|end_semantic_token|><|im_end|>
```

The exact token counts follow the BiCodec configuration in the base checkpoint.
Audio is mono, resampled to the codec's 16 kHz input rate, and volume-normalized
when the codec configuration requests it. Tokenization is deterministic because
BiCodec is frozen, so all three stages reuse one cached tokenized dataset.

## 3. Data split

| Split | Examples | Use |
|---|---:|---|
| Training | 2,615 (90%) | Gradient updates |
| Evaluation | 291 (10%) | Periodic loss evaluation only |

The split is created once with `train_test_split(test_size=0.1, seed=3407)` and
reused across stages. The evaluation split is not an independent benchmark: it
was used for monitoring during all three stages, and no objective test-set
metrics were computed.

## 4. Three-stage fine-tuning strategy

The model was trained in three sequential stages. Each stage:

1. loads the **final weights of the previous stage**;
2. creates a **new optimizer** and a **new linear learning-rate schedule** with
   its own warmup;
3. trains for a fixed number of additional steps.

The stages are therefore not a single 1,500-step run. Restarting the optimizer
and lowering the learning rate is the methodological contribution of the
schedule, and it is preserved in this repository.

| Stage | Additional steps | Learning rate | Cumulative steps | Warmup | Platform |
|---|---:|---:|---:|---:|---|
| 1 | 200 | 2e-4 | 200 | not preserved | Google Colab, Tesla T4 |
| 2 | 400 | 1e-4 | 600 | not preserved | Kaggle, Tesla T4 |
| 3 | 900 | 5e-5 | 1,500 | 20 | Kaggle, Tesla T4 |

### Shared training configuration

The following values are verified for Stage 3 and are used as the shared
configuration in the consolidated notebook:

| Setting | Value |
|---|---|
| Precision | float32 (no fp16/bf16 on T4) |
| Per-device train batch | 2 |
| Gradient accumulation | 4 |
| Effective batch | 8 |
| Optimizer | `adamw_8bit` |
| Weight decay | 0.001 |
| Scheduler | linear decay |
| Max sequence length | 2,048 |
| Packing | disabled |
| Gradient checkpointing | enabled |
| Seed | 3407 |
| Evaluation | every 50 steps |
| Checkpointing | every 100 steps, last 2 kept |
| Report to | none (W&B disabled) |

### Verified versus reconstructed settings

The surviving evidence is the original Stage 3 notebook and the
`training_args.bin` stored with the final weights. They verify Stage 3 exactly.
For Stages 1 and 2, the step counts and learning rates are verified from the
experiment record, but the original per-stage trainer settings (warmup, eval/save
intervals) were not preserved. The stage YAML files set those fields to `null`
or to the Stage 3 value and label the assumption under `provenance`. The
training notebook prints a warning when it falls back to 20 warmup steps.

## 5. Hardware and runtime

- Stage 1: Google Colab, NVIDIA Tesla T4.
- Stages 2 and 3: Kaggle, NVIDIA Tesla T4 (16 GB).
- Stage 3 peak reserved memory: 13.975 GB of 14.562 GB.
- Stage 3 runtime: 1:19:18 for 900 steps, 2.7523 epochs at effective batch 8.

Full fine-tuning in float32 is memory-intensive: the 506.6M parameters are all
trainable, and the T4 does not support bfloat16.

## 6. Checkpoint chaining in the repository

`configs/stage1.yaml` starts from the base LLM. `configs/stage2.yaml` starts from
`outputs/stage1/final`, and `configs/stage3.yaml` starts from
`outputs/stage2/final`. The consolidated notebook enforces the chain and raises
a clear error if the preceding stage is missing.

Intermediate Stage 1 and Stage 2 checkpoints were **not preserved** and are not
distributed. Only the final Stage 3 checkpoint (1,500 cumulative steps) is
available. Reproducing the full schedule therefore requires retraining Stage 1
and Stage 2 first; the repository does not claim that those checkpoints exist.

## 7. Reproducibility notes

- The consolidated notebook is a cleaned reconstruction of the original
  pipeline. It has not been executed end-to-end as a single artifact, and its
  cells contain no fabricated outputs.
- The original executed Stage 3 notebook is preserved unchanged under
  `notebooks/experimental/`.
- Dataset caching, fixed split seed 3407, and fixed training seed 3407 remove
  the main sources of variation. GPU nondeterminism and library versions can
  still produce small differences.
- The pinned Spark-TTS commit is
  `2f1ea9082400547242641f5271b6f941c9f439d1`. Requirements pin the training stack
  recorded in the original run.
- Per-step logs were not preserved, so exact loss trajectories cannot be
  replayed or plotted.
