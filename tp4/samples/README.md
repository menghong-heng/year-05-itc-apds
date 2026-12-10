# Audio samples

These eight WAV files were extracted from the embedded audio players in the
original Stage 3 notebook (`notebooks/experimental/spark-tts-stage3-original-2026-12-10.ipynb`).
They are preserved outputs of the 1,500-step checkpoint; they were not
regenerated for this repository.

| File | Text (Khmer) | Split | Duration | Decoding |
|---|---|---|---:|---|
| `01_controllable_short.wav` | ថ្ងៃនេះ អ្នក ចង់ ទៅ ញ៉ាំ អី ជាមួយ ខ្ញុំ | custom | 2.81 s | temp 0.7, top-k 50, top-p 0.95 |
| `02_training_sample_1.wav` | ឆាយ ហុង ជា ហាង លក់ កុំព្យូទ័រ ដ៏ ធំ មួយ នៅ កម្ពុជា | train (in-sample) | 5.10 s | temp 0.7, top-k 1 |
| `03_training_sample_2.wav` | ខូហ្វីន មាន ឆ្កែ មួយ និង ឆ្មារ ពីរ ក្បាល | train (in-sample) | 3.86 s | temp 0.7, top-k 1 |
| `04_training_sample_3.wav` | ការ គ្រប់គ្រង សាច់ប្រាក់ ងាយស្រួល | train (in-sample) | 20.00 s* | temp 0.7, top-k 1 |
| `05_validation_sample_1.wav` | ខ្ញុំ បាទ មាន ផ្ទះ នៅ ក្នុង បុរី ប៉េងហួត ជា ច្រើន ខ្នង សំរាប់ លក់ | validation | 5.28 s | temp 0.7, top-k 1 |
| `06_validation_sample_2.wav` | អណ្តាត ម្តាយ ក្មេក ច្រៀង ដោយ ម៉េង កែវពេជ្រចិន្តា | validation | 3.86 s | temp 0.7, top-k 1 |
| `07_validation_sample_3.wav` | ប្រជា ជន នៅ ឡូសអាន់ជើលែស មាន ភាព ស៊ីវិល័យ | validation | 3.46 s | temp 0.7, top-k 1 |
| `08_bicodec_reconstruction.wav` | ខ្ញុំ បាទ មាន ផ្ទះ នៅ ក្នុង បុរី ប៉េងហួត ជា ច្រើន ខ្នង សំរាប់ លក់ | validation | 4.84 s | BiCodec detokenize (ground-truth tokens) |

\* The generation reached the configured 1,000-token / 20-second limit, so the
audio may be cut off. All files are 16 kHz, 16-bit PCM mono.

Machine-readable metadata, including the exact generation settings, is in
[`manifest.json`](manifest.json).

## Interpretation notes

- `02`–`04` are in-sample examples and are not evidence of generalization.
- `05`–`07` come from the 10% split used during training for evaluation; they
  were not part of the training subset, but they are not a separate benchmark.
- `08` validates that the unchanged BiCodec decoder can reconstruct Khmer speech;
  it does not evaluate the fine-tuned language model.
- These files support qualitative listening only. No MOS, WER, CER, or speaker
  similarity scores were computed. See [`../results/README.md`](../results/README.md).

## Regenerating samples

Use `notebooks/02_inference_khmer_sparktts.ipynb`. New files are written to
`samples/generated/`, which is excluded from Git so that the preserved
evaluation samples above remain unchanged.
