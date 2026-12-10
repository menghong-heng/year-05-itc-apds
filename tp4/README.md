# Khmer Spark-TTS 0.5B

Three-stage fine-tuning of [Spark-TTS 0.5B](https://github.com/SparkAudio/Spark-TTS)
for Khmer text-to-speech, prepared as an academic submission.

**Author:** Menghong Heng · **Course:** Year 05, Semester 01 — APDS · **Year:** 2026

---

## Overview

Spark-TTS is an LLM-based text-to-speech system: a Qwen2 causal language model
predicts discrete speech tokens, and the BiCodec codec reconstructs a waveform.
The released 0.5B checkpoint is trained primarily on Chinese and English, so this
project adapts its language model to Khmer while keeping BiCodec frozen.

The model was fine-tuned in **three sequential stages** rather than one long run:

| Stage | Additional steps | Learning rate | Cumulative steps | Platform |
|---|---:|---:|---:|---|
| 1 | 200 | `2e-4` | 200 | Google Colab, Tesla T4 |
| 2 | 400 | `1e-4` | 600 | Kaggle, Tesla T4 |
| 3 | 900 | `5e-5` | 1,500 | Kaggle, Tesla T4 |

Each stage reloads the previous stage's weights and creates a **new optimizer and
learning-rate schedule**. The final checkpoint therefore represents 1,500
cumulative steps, but the latest notebook contains only the 900 Stage 3 steps.

> **Status of this repository.** The training code is a cleaned, configurable
> reconstruction of the original pipeline. The model was **not retrained** for
> this submission, and the weights were **not modified**. The original executed
> Stage 3 notebook is preserved unchanged under
> [`notebooks/experimental/`](notebooks/experimental/).

## Objectives

1. Adapt Spark-TTS 0.5B to Khmer with limited, publicly available speech data.
2. Preserve the three-stage optimization schedule and its hyperparameters.
3. Produce a reproducible, documented training and inference workflow.
4. Separate verified experimental evidence from assumptions and future work.
5. Package the result for academic review without committing model weights.

## Repository structure

```text
TP04/
├── README.md
├── requirements.txt
├── .gitignore
├── configs/
│   ├── stage1.yaml              # 200 steps @ 2e-4 (Colab)
│   ├── stage2.yaml              # 400 steps @ 1e-4 (Kaggle)
│   ├── stage3.yaml              # 900 steps @ 5e-5 (Kaggle)
│   └── inference.yaml
├── notebooks/
│   ├── 01_train_khmer_sparktts.ipynb
│   ├── 02_inference_khmer_sparktts.ipynb
│   └── experimental/
│       ├── README.md
│       └── spark-tts-stage3-original-2026-12-10.ipynb
├── src/khmer_tts/
│   ├── config.py                # stage loading and path resolution
│   ├── preprocessing.py         # BiCodec dataset tokenization
│   ├── inference.py             # KhmerSparkTTS wrapper
│   └── audio_utils.py           # silence trimming and WAV output
├── results/
│   ├── README.md
│   ├── training_history.csv
│   └── stage3_train_metrics.json
├── samples/
│   ├── README.md
│   ├── manifest.json
│   └── *.wav                    # preserved Stage 3 outputs
├── docs/
│   ├── methodology.md
│   └── model_card.md
└── checkpoints/                 # local only, excluded from Git
    └── README.md
```

### Design decision: one training notebook, three configurations

Three separate stage notebooks and one consolidated notebook were considered.

| Approach | Strengths | Weaknesses |
|---|---|---|
| Three stage notebooks + inference | Explicit stage boundaries | ~80% duplicated code; configurations drift; harder to review |
| **One configurable training notebook + inference** | Single source of truth; stage boundaries preserved in YAML; less duplication | Stage selection is a configuration step |

The consolidated approach was selected. The three stages remain explicit as
`configs/stage1.yaml`, `stage2.yaml`, and `stage3.yaml`, and the notebook refuses
to run Stage 2 or 3 without the preceding checkpoint. This is more maintainable
and easier to audit than three near-identical notebooks. The original notebook
is still preserved as an experimental record.

## Dataset

| Field | Value |
|---|---|
| Dataset | [`djsamseng/openslr-khmer-tts-asr`](https://huggingface.co/datasets/djsamseng/openslr-khmer-tts-asr) |
| Origin | OpenSLR SLR42, Khmer TTS/ASR |
| Utterances | 2,906 |
| Duration | ~3 h 58 min |
| Speakers | 16, all female |
| Audio | 48 kHz FLAC |
| License | CC BY-SA 4.0 |
| Train / eval split | 2,615 / 291 (90/10, seed 3407) |

Only the `khmer` transcript and `audio` fields are used. The English translation
and transliteration fields are not part of training.

## Architecture

```mermaid
flowchart LR
    A[Khmer text] --> B[Qwen2 LLM<br/>fine-tuned, 0.5B]
    B --> C[BiCodec tokens<br/>32 global + semantic]
    C --> D[BiCodec decoder<br/>frozen]
    D --> E[16 kHz waveform]
```

| Component | Details | Updated? |
|---|---|---|
| Language model | Qwen2, 24 layers, hidden 896, 166k vocabulary, 506.6M parameters | Yes, full fine-tuning |
| BiCodec | Global speaker tokens + semantic speech tokens | No, frozen |
| Wav2Vec2 XLSR-53 | Feature extractor used by BiCodec | No, frozen |
| Output | 16 kHz mono speech | — |

## Data preparation

BiCodec converts each utterance into Spark-TTS's supervised fine-tuning string:

```text
<|task_tts|><|start_content|>{Khmer transcript}<|end_content|>
<|start_global_token|>{global tokens}<|end_global_token|>
<|start_semantic_token|>{semantic tokens}<|end_semantic_token|><|im_end|>
```

Audio is decoded with SoundFile, mixed to mono, resampled to the codec rate, and
volume-normalized when the codec configuration requests it. Because BiCodec is
frozen, tokenization is deterministic and the cached dataset is reused by all
three stages.

## Training methodology

### Sequential stages, fresh optimizer

The three stages are not a single 1,500-step run. For each stage:

1. load the previous stage's `final/` weights;
2. build a new optimizer and linear schedule with the stage's learning rate;
3. train the configured number of additional steps;
4. save the LLM and tokenizer to `outputs/stage{N}/final`.

Stage 3's full configuration is verified from the original notebook and the
saved `training_args.bin`. Stages 1 and 2 retain their verified step counts and
learning rates; settings that were not preserved are marked in the YAML files.

### Shared configuration (verified for Stage 3)

| Setting | Value |
|---|---|
| Precision | float32 |
| Per-device train batch | 2 |
| Gradient accumulation | 4 |
| Effective batch | 8 |
| Optimizer | `adamw_8bit` |
| Weight decay | 0.001 |
| Scheduler | linear |
| Warmup | 20 (Stage 3) |
| Max length | 2,048 tokens |
| Packing | disabled |
| Gradient checkpointing | enabled |
| Seed | 3407 |
| Evaluation / save | every 50 / 100 steps |
| Tracking | disabled (`report_to="none"`) |

Stage 3 used 900 steps, 2.7523 epochs, and reached 13.975 GB of peak reserved
memory on a 14.562 GB Tesla T4.

## Results

### Verified training metrics

| Metric | Stage 3 value |
|---|---:|
| Additional steps | 900 |
| Cumulative steps | 1,500 |
| Final aggregate `train_loss` | 3.9949 |
| Runtime | 1:19:18.39 |
| Epochs | 2.7523 |
| Train samples / second | 1.513 |
| Train steps / second | 0.189 |

These are the only surviving quantitative training results. Stage 1 and Stage 2
final metrics, per-step losses, and `trainer_state.json` were not preserved.
Consequently, **no loss curve is included**; plotting one from a single aggregate
value would fabricate data. See [`results/README.md`](results/README.md).

### Qualitative listening observations

These are listening impressions, **not** a formal evaluation:

| Checkpoint | Observation |
|---|---|
| 200 steps | Incorrect pronunciation; missing or incorrect words |
| 600 steps | Improved pronunciation; speech still somewhat unnatural |
| 1,500 steps | Significant qualitative improvement; a previously problematic test sentence was pronounced correctly |

BiCodec reconstruction from ground-truth tokens was also verified successfully.
No MOS, WER, CER, speaker-similarity, or benchmark scores exist for this model.

### Audio samples

Eight WAV files extracted from the original Stage 3 notebook are preserved in
[`samples/`](samples/) with a manifest of text, split, duration, and decoding
settings. They include a 2.81 s sentence, three training examples, three
validation examples, and one BiCodec reconstruction. One 20-second generation
reached the token cap and may be truncated.

## Installation

The reference environment is Python 3.13, PyTorch 2.11.0+cu130, CUDA 13.0, and a
Tesla T4. Colab and Kaggle images already provide a compatible PyTorch build.

```bash
git clone <your-repository-url>
cd TP04

python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell
# .venv\Scripts\Activate.ps1

# Install PyTorch for your CUDA runtime first, for example:
# pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu130

pip install -r requirements.txt
```

`requirements.txt` intentionally does not pin PyTorch, so that the CUDA build
matching the host is not overwritten. See the Spark-TTS
[Windows notes](https://github.com/SparkAudio/Spark-TTS/issues/5) for local
setup caveats.

## Usage

### Training

```bash
# Stage 1 (starts from the base Spark-TTS LLM)
KHMER_SPARKTTS_STAGE=1 jupyter lab notebooks/01_train_khmer_sparktts.ipynb

# After Stage 1 finishes:
KHMER_SPARKTTS_STAGE=2 ...
KHMER_SPARKTTS_STAGE=3 ...
```

On PowerShell:

```powershell
$env:KHMER_SPARKTTS_STAGE = "1"
jupyter lab notebooks/01_train_khmer_sparktts.ipynb
```

The notebook writes:

```text
outputs/stage{N}/
├── final/                  # LLM + tokenizer for the next stage
├── resolved_config.yaml
├── train_metrics.json
├── log_history.json
└── trainer_state.json
```

Stage 2 requires `outputs/stage1/final`; Stage 3 requires
`outputs/stage2/final`. Those intermediate checkpoints are **not distributed**.
The released final checkpoint is the Stage 3 output at 1,500 cumulative steps.

### Inference

1. Either place the final checkpoint at `checkpoints/khmer_sparktts_step1500/`
   (see [`checkpoints/README.md`](checkpoints/README.md)), or use the published
   Hub repository `menghongg/khmer-sparktts-0.5b`.
2. `configs/inference.yaml` already points at both options; the local directory
   takes priority when it exists.
3. Run `notebooks/02_inference_khmer_sparktts.ipynb`.

Generated files are written to `samples/generated/`, which is excluded from Git.

## Model weights

The final checkpoint is **not committed** to GitHub. It is hosted on Hugging
Face:

**https://huggingface.co/menghongg/khmer-sparktts-0.5b**

| Item | Value |
|---|---|
| Hugging Face repository | `menghongg/khmer-sparktts-0.5b` (public) |
| Local copy | `checkpoints/khmer_sparktts_step1500/` (ignored) |
| Weights | `model.safetensors`, 2,026,568,872 bytes |
| SHA-256 | `7493E587CA236FBFF6B472EA3CB5D74CE458ACABB33909C1541F14F89DD8C34B` |
| Parameters | 506,634,112 |
| Precision | float32 |

Only the fine-tuned LLM and tokenizer are hosted there. BiCodec and Wav2Vec2 are
downloaded from the unchanged base Spark-TTS release. `configs/inference.yaml`
points at the Hub repository by default:

```yaml
model_dir: "checkpoints/khmer_sparktts_step1500"
hf_repo_id: "menghongg/khmer-sparktts-0.5b"
```

To republish or update the checkpoint:

```bash
hf auth login
hf upload menghongg/khmer-sparktts-0.5b \
    checkpoints/khmer_sparktts_step1500 . --repo-type model
```

## Reproducibility

| Item | Status |
|---|---|
| Stage 3 hyperparameters | Verified from notebook and `training_args.bin` |
| Stage 1–2 step counts and learning rates | Verified from the experiment record |
| Stage 1–2 warmup / interval settings | Not preserved; explicit fallbacks in YAML |
| Dataset split seed | 3407, fixed |
| Training seed | 3407, fixed |
| Spark-TTS source | Pinned to commit `2f1ea9082400547242641f5271b6f941c9f439d1` |
| Training stack | Pinned in `requirements.txt` |
| Per-step loss logs | Not preserved |
| Stage 1–2 checkpoints | Not preserved |
| Consolidated notebook execution | Not executed end-to-end for this submission |

GPU nondeterminism and library differences can still produce small variations.
The original Stage 3 notebook is the authoritative executed record.

## Limitations

- Small corpus: 2,906 utterances, 16 speakers, all female; limited speaker,
  dialect, and domain coverage.
- **No objective evaluation**: no MOS, WER, CER, speaker similarity, or
  benchmark comparison. The stage progression is qualitative and author-reported.
- The 10% evaluation split was used for monitoring across all stages; it is not
  an independent final test set.
- Stage 1 and Stage 2 checkpoints and per-step logs were not preserved, so the
  intermediate trajectory cannot be re-evaluated.
- Full fine-tuning was performed on a single T4 in float32; no hyperparameter
  search, ablation, or multiple seeds.
- Long-form synthesis is bounded by the token/audio-duration cap and may
  truncate.
- The consolidated code is a reconstruction and has not been re-run end-to-end.

## Future improvements (proposed, not implemented)

- Run a held-out evaluation with CER/WER from a Khmer ASR model, MOS from a
  native-speaker panel, and speaker-similarity embeddings.
- Compare Stage 1, Stage 2, Stage 3, and the base model under identical decoding.
- Expand to more speakers, dialects, and domains; audit transcript quality.
- Compare full fine-tuning with LoRA/QLoRA under equal compute.
- Add long-form chunking and streaming inference.
- Explore quantization and ONNX/Triton deployment for latency.
- Add prosody/emotion control and explicit safety measures for voice cloning.

## References and acknowledgements

- Wang et al., *Spark-TTS: An Efficient LLM-Based Text-to-Speech Model with
  Single-Stream Decoupled Speech Tokens*, arXiv:2503.01710, 2025.
- [SparkAudio/Spark-TTS](https://github.com/SparkAudio/Spark-TTS) — code
  (Apache-2.0).
- [SparkAudio/Spark-TTS-0.5B](https://huggingface.co/SparkAudio/Spark-TTS-0.5B)
  — model weights (CC BY-NC-SA 4.0) — and the Unsloth mirror used for training.
- [menghongg/khmer-sparktts-0.5b](https://huggingface.co/menghongg/khmer-sparktts-0.5b)
  — this project's fine-tuned checkpoint.
- [Unsloth Spark-TTS notebook](https://github.com/unslothai/notebooks/blob/main/nb/Spark_TTS_(0_5B).ipynb)
  and Etherl's original notebook, which provided the fine-tuning scaffold.
- Sodimana et al., *A Step-by-Step Process for Building TTS Voices Using Open
  Source Data and Framework for Bangla, Javanese, Khmer, Nepali, Sinhala, and
  Sundanese*, SLTU 2018.
- [OpenSLR SLR42](https://www.openslr.org/42/) and the
  [Khmer TTS/ASR dataset card](https://huggingface.co/datasets/djsamseng/openslr-khmer-tts-asr)
  (CC BY-SA 4.0).
- Hugging Face Transformers, TRL, Datasets, and Unsloth.

## Citation

```bibtex
@misc{wang2025sparktts,
  title={Spark-TTS: An Efficient LLM-Based Text-to-Speech Model with Single-Stream Decoupled Speech Tokens},
  author={Xinsheng Wang and Mingqi Jiang and Ziyang Ma and Ziyu Zhang and Songxiang Liu and Linqin Li and Zheng Liang and Qixi Zheng and Rui Wang and Xiaoqin Feng and Weizhen Bian and Zhen Ye and Sitong Cheng and Ruibin Yuan and Zhixian Zhao and Xinfa Zhu and Jiahao Pan and Liumeng Xue and Pengcheng Zhu and Yunlin Chen and Zhifei Li and Xie Chen and Lei Xie and Yike Guo and Wei Xue},
  year={2025},
  eprint={2503.01710},
  archivePrefix={arXiv},
  primaryClass={cs.SD},
  url={https://arxiv.org/abs/2503.01710}
}
```

## License

No license is declared for this coursework repository. Upstream components keep
their original licenses:

- Spark-TTS **code**: Apache-2.0.
- Spark-TTS 0.5B **model weights**: CC BY-NC-SA 4.0 (non-commercial,
  share-alike). The fine-tuned checkpoint inherits these terms, so it may not be
  used commercially.
- OpenSLR Khmer dataset: CC BY-SA 4.0.

Do not use the model for unauthorized voice cloning or impersonation.
