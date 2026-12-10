"""Dataset tokenization with the frozen BiCodec codec."""

from __future__ import annotations

import gc
import logging
import shutil
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np
import soundfile as sf
import soxr
from datasets import Audio, load_dataset, load_from_disk
from sparktts.models.audio_tokenizer import BiCodecTokenizer
from sparktts.utils.audio import audio_volume_normalize

LOGGER = logging.getLogger(__name__)


def tokenize_example(
    example: dict[str, Any],
    audio_tokenizer: BiCodecTokenizer,
    device: Any,
    text_column: str = "khmer",
) -> dict[str, str]:
    """Convert one raw audio/text example into a Spark-TTS training string.

    The format matches the upstream Spark-TTS supervised fine-tuning prompt:
    task tag, Khmer transcript, global speaker tokens, semantic speech tokens.
    """
    import torch

    text = (example.get(text_column) or "").strip()
    audio = example["audio"]
    audio_source = (
        BytesIO(audio["bytes"]) if audio.get("bytes") is not None else audio["path"]
    )
    waveform, sample_rate = sf.read(audio_source, dtype="float32", always_2d=True)
    waveform = waveform.mean(axis=1)

    if not text or waveform.size == 0:
        raise ValueError(
            f"Missing Khmer transcript or audio for {example.get('filename', '<unknown>')}"
        )

    target_rate = int(audio_tokenizer.config["sample_rate"])
    if sample_rate != target_rate:
        waveform = soxr.resample(waveform, sample_rate, target_rate)
    if audio_tokenizer.config["volume_normalize"]:
        waveform = audio_volume_normalize(waveform)

    waveform = np.ascontiguousarray(waveform, dtype=np.float32)
    reference = audio_tokenizer.get_ref_clip(waveform)
    # Wav2Vec2 stays on the CPU in inference; move its features to the codec's
    # device before BiCodec encodes them.
    features = audio_tokenizer.extract_wav2vec2_features(waveform).to(device)

    with torch.inference_mode():
        semantic_ids, global_ids = audio_tokenizer.model.tokenize(
            {
                "wav": torch.from_numpy(waveform)[None, :].to(device),
                "ref_wav": torch.from_numpy(reference)[None, :].to(device),
                "feat": features,
            }
        )

    global_tokens = "".join(
        f"<|bicodec_global_{code}|>" for code in global_ids.flatten().tolist()
    )
    semantic_tokens = "".join(
        f"<|bicodec_semantic_{code}|>" for code in semantic_ids.flatten().tolist()
    )

    return {
        "text": (
            f"<|task_tts|><|start_content|>{text}<|end_content|>"
            f"<|start_global_token|>{global_tokens}<|end_global_token|>"
            f"<|start_semantic_token|>{semantic_tokens}<|end_semantic_token|><|im_end|>"
        )
    }


def _validate(dataset: Any) -> None:
    if "text" not in dataset.column_names:
        raise ValueError("Tokenized dataset has no 'text' column")
    if len(dataset) < 2:
        raise ValueError(f"Tokenized dataset is too small: {len(dataset)} examples")


def load_or_build_tokenized_dataset(
    dataset_id: str,
    tokenized_dir: str | Path,
    codec_dir: str | Path,
    device: Any,
    split: str = "train",
    force: bool = False,
    preview_chars: int = 300,
) -> Any:
    """Load a cached tokenized dataset, or build it with BiCodec.

    Tokenization depends only on the frozen codec, so the same cached dataset
    is reused by all three training stages.
    """
    import torch

    tokenized_dir = Path(tokenized_dir)
    if tokenized_dir.exists() and not force:
        dataset = load_from_disk(str(tokenized_dir))
        _validate(dataset)
        LOGGER.info("Loaded tokenized dataset from %s (%s examples)", tokenized_dir, len(dataset))
        return dataset

    if force and tokenized_dir.exists():
        shutil.rmtree(tokenized_dir)

    raw_dataset = load_dataset(dataset_id, split=split)
    # Decode FLAC with SoundFile so Datasets does not require TorchCodec or FFmpeg.
    raw_dataset = raw_dataset.cast_column("audio", Audio(decode=False))

    audio_tokenizer = BiCodecTokenizer(Path(codec_dir), device)
    audio_tokenizer.model.eval()
    audio_tokenizer.feature_extractor.eval()
    try:
        preview = tokenize_example(raw_dataset[0], audio_tokenizer, device)
        LOGGER.info("Tokenized prompt preview: %s", preview["text"][:preview_chars])
        tokenized = raw_dataset.map(
            tokenize_example,
            fn_kwargs={"audio_tokenizer": audio_tokenizer, "device": device},
            remove_columns=raw_dataset.column_names,
            desc="Tokenizing Khmer speech",
        )
        tokenized_dir.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=tokenized_dir.parent) as staging:
            staged = Path(staging) / "dataset"
            tokenized.save_to_disk(str(staged))
            staged.rename(tokenized_dir)
    finally:
        del audio_tokenizer
        gc.collect()
        torch.cuda.empty_cache()

    tokenized = load_from_disk(str(tokenized_dir))
    _validate(tokenized)
    LOGGER.info("Saved tokenized dataset to %s (%s examples)", tokenized_dir, len(tokenized))
    return tokenized
