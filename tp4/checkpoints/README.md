# Final model checkpoint

The final model is **not stored in Git**. It is kept locally under
`checkpoints/khmer_sparktts_step1500/` and should be hosted on Hugging Face.

## Artifact details

| Field | Value |
|---|---|
| Checkpoint | Stage 3 final (1,500 cumulative steps) |
| Archive | `khmer_sparktts_step1500.zip` |
| Archive size | 1,888,974,637 bytes |
| Archive SHA-256 | `15F8CF214AEC66F3ACDFC7B46A345CA760E4C10AEA9C2E98EDF3CF11DCE95901` |
| Weights | `model.safetensors` |
| Weights size | 2,026,568,872 bytes |
| Weights SHA-256 | `7493E587CA236FBFF6B472EA3CB5D74CE458ACABB33909C1541F14F89DD8C34B` |
| Parameters | 506,634,112 (all trainable in float32) |
| Architecture | Qwen2 causal LM, 24 layers, hidden size 896, vocabulary 166,000 |

The archive contains the fine-tuned language model and its tokenizer:

```text
khmer_sparktts_step1500/
├── config.json
├── generation_config.json
├── model.safetensors
├── tokenizer.json
├── tokenizer_config.json
├── vocab.json
├── merges.txt
├── added_tokens.json
├── special_tokens_map.json
├── chat_template.jinja
└── training_args.bin
```

`training_args.bin` records the Stage 3 configuration (`max_steps=900`,
`learning_rate=5e-5`, `warmup_steps=20`, `optim=adamw_8bit`, seed 3407). The
`model_name` field inside `config.json` still points to the Stage 2 directory
because it is inherited metadata from the preceding stage; it does not describe
the weights, which are the Stage 3 output at 1,500 cumulative steps.

## Verify a local copy

```powershell
Get-FileHash .\checkpoints\khmer_sparktts_step1500\model.safetensors -Algorithm SHA256
```

The result should match the weights hash above.

## Use with the inference notebook

The checkpoint needs the unchanged BiCodec and Wav2Vec2 components from the
base Spark-TTS 0.5B release. The inference notebook downloads those separately
and reads this directory for the fine-tuned LLM.

Set in `configs/inference.yaml`:

```yaml
model_dir: "checkpoints/khmer_sparktts_step1500"
codec_model: "unsloth/Spark-TTS-0.5B"
```

## Hosting on Hugging Face

The checkpoint is published at:

**https://huggingface.co/menghongg/khmer-sparktts-0.5b**

`configs/inference.yaml` already uses this repository as the fallback:

```yaml
model_dir: "checkpoints/khmer_sparktts_step1500"
hf_repo_id: "menghongg/khmer-sparktts-0.5b"
```

The inference loader downloads the Hub repository when the local directory is
absent.

To republish or update it:

```bash
hf auth login
hf upload menghongg/khmer-sparktts-0.5b \
    checkpoints/khmer_sparktts_step1500 . --repo-type model
```

Do not upload the base Spark-TTS files (BiCodec, Wav2Vec2) to the same
repository unless their licenses allow redistribution; the notebook downloads
the base release from its original source. The base weights are CC BY-NC-SA 4.0,
so the published checkpoint is non-commercial.

## Integrity policy

The weights are treated as read-only. This repository does not retrain,
quantize, merge, or otherwise modify the checkpoint. Converting the model to a
different precision for inference is allowed, but the released file above is the
reference artifact.
