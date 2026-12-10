# Model card — Khmer Spark-TTS 0.5B (Stage 3)

## Model details

| Field | Value |
|---|---|
| Base model | Spark-TTS 0.5B (`unsloth/Spark-TTS-0.5B`, derived from `SparkAudio/Spark-TTS-0.5B`) |
| Fine-tuned component | Qwen2 causal language model, 506,634,112 parameters |
| Frozen component | BiCodec speech codec and Wav2Vec2 XLSR-53 feature extractor |
| Language | Khmer (`km`) |
| Checkpoint | Stage 3 final, 1,500 cumulative training steps |
| Precision | float32 weights |
| Sample rate | 16 kHz output |
| License | CC BY-NC-SA 4.0 (inherited from the base model weights); Spark-TTS code is Apache-2.0; data is CC BY-SA 4.0 |
| Hosted weights | https://huggingface.co/menghongg/khmer-sparktts-0.5b |
| Contact | Repository owner (see GitHub profile) |

## Intended use

- Academic coursework and research on low-resource Khmer TTS.
- Qualitative listening and demonstration of three-stage fine-tuning.
- Further Khmer speech research with appropriate evaluation.

## Out-of-scope use

- Unauthorized voice cloning, impersonation, fraud, or deepfakes.
- Production deployment without an independent quality and safety evaluation.
- Any use that violates the upstream Spark-TTS usage disclaimer or local law.

## Training data

- `djsamseng/openslr-khmer-tts-asr`: 2,906 Khmer utterances, 16 female
  speakers, ~3 h 58 min, derived from OpenSLR SLR42 (CC BY-SA 4.0).
- Split: 2,615 train / 291 evaluation, seed 3407.
- No external Khmer data was added.

## Training procedure

Three sequential full fine-tuning stages with a fresh optimizer and linear
schedule per stage:

| Stage | Additional steps | Learning rate | Cumulative |
|---|---:|---:|---:|
| 1 | 200 | 2e-4 | 200 |
| 2 | 400 | 1e-4 | 600 |
| 3 | 900 | 5e-5 | 1,500 |

Effective batch size 8 (2 × 4 gradient accumulation), `adamw_8bit`, weight decay
0.001, float32, max length 2,048, seed 3407. BiCodec was never updated.

## Evaluation

**No objective evaluation was performed.** No MOS, WER, CER, speaker similarity,
or benchmark score exists for this checkpoint.

Qualitative listening observations:

| Checkpoint | Observation |
|---|---|
| 200 steps | Incorrect pronunciation; missing or incorrect words |
| 600 steps | Improved pronunciation; still somewhat unnatural |
| 1,500 steps | Significant qualitative improvement; a previously problematic test sentence was pronounced correctly |

BiCodec reconstruction of ground-truth tokens was verified successfully. Eight
preserved audio samples are in `samples/` with a manifest. These are listening
examples, not a benchmark.

## Limitations

- Small dataset (2,906 utterances, 16 speakers), all female; limited speaker and
  domain coverage.
- No objective intelligibility or naturalness evaluation; the reported
  progression is qualitative and author-reported.
- Evaluation split overlaps the monitoring data used during training.
- Intermediate Stage 1 and Stage 2 checkpoints were not preserved, so the
  checkpoint chain cannot be fully re-evaluated.
- Per-step training logs were not preserved; only Stage 3 aggregate metrics
  remain.
- Single-GPU T4 training in float32; no hyperparameter search or ablation.
- Long-form synthesis is limited by the audio-token cap and may truncate.

## Ethical considerations

TTS models can be misused for impersonation. This checkpoint was trained on
consenting volunteer speech from a public corpus and is intended for academic
research. Users must obtain consent before synthesizing a real person's voice,
disclose synthetic audio, and comply with the upstream Spark-TTS usage
disclaimer.

## Citation

If you use this checkpoint, cite the upstream Spark-TTS paper:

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

See also `docs/methodology.md` and `results/README.md`.
