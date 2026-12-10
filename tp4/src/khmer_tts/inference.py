"""Inference wrapper for the Khmer Spark-TTS model."""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from math import ceil, prod
from pathlib import Path
from typing import Any

import numpy as np
import torch
from huggingface_hub import snapshot_download
from omegaconf import OmegaConf
from transformers import AutoModelForCausalLM, AutoTokenizer

from sparktts.models.audio_tokenizer import BiCodecTokenizer


def resolve_model_dir(value: str | Path) -> Path:
    """Return a local model directory, downloading a Hub repository if needed."""
    path = Path(value).expanduser()
    if path.exists():
        return path.resolve()
    return Path(snapshot_download(str(value)))


@dataclass
class SynthesisResult:
    """Generated waveform and metadata."""

    waveform: np.ndarray
    sample_rate: int
    reached_duration_limit: bool

    @property
    def duration_seconds(self) -> float:
        return float(self.waveform.size) / float(self.sample_rate)


class KhmerSparkTTS:
    """Load the fine-tuned Khmer Spark-TTS LLM and the frozen BiCodec codec."""

    def __init__(
        self,
        model: Any,
        tokenizer: Any,
        codec: BiCodecTokenizer,
        device: torch.device,
        codec_config: Any,
    ) -> None:
        self.model = model
        self.tokenizer = tokenizer
        self.codec = codec
        self.device = device
        self.codec_config = codec_config

        speaker_config = codec_config.speaker_encoder
        self.global_token_count = int(speaker_config.token_num)

        vocab = tokenizer.get_vocab()
        self.global_codes = {
            vocab[f"<|bicodec_global_{code}|>"]: code
            for code in range(prod(speaker_config.fsq_levels))
        }
        self.semantic_codes = {
            vocab[f"<|bicodec_semantic_{code}|>"]: code
            for code in range(int(codec_config.quantizer.codebook_size))
        }
        self.end_global_id = vocab["<|end_global_token|>"]
        self.start_semantic_id = vocab["<|start_semantic_token|>"]
        self.end_semantic_id = vocab["<|end_semantic_token|>"]

        self._global_ids = list(self.global_codes)
        self._semantic_ids = list(self.semantic_codes)
        self._semantic_or_end_ids = [*self._semantic_ids, self.end_semantic_id]

    @classmethod
    def from_pretrained(
        cls,
        model_dir: str | Path,
        codec_dir: str | Path,
        device: str | torch.device | None = None,
        dtype: torch.dtype = torch.float32,
    ) -> "KhmerSparkTTS":
        """Load the fine-tuned LLM from ``model_dir`` and BiCodec from ``codec_dir``.

        ``model_dir`` may be a local directory or a Hugging Face repository ID.
        ``codec_dir`` points to a Spark-TTS 0.5B checkpoint that contains the
        unchanged ``BiCodec/`` folder and Wav2Vec2 feature extractor.
        """
        if device is None:
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
        device = torch.device(device)

        model_path = resolve_model_dir(model_dir)
        codec_path = resolve_model_dir(codec_dir)

        tokenizer = AutoTokenizer.from_pretrained(model_path)
        model = AutoModelForCausalLM.from_pretrained(model_path, torch_dtype=dtype)
        model.to(device).eval()

        codec_config = OmegaConf.load(codec_path / "BiCodec" / "config.yaml").audio_tokenizer
        # Wav2Vec2 is only needed for encoding. Keep it on the CPU and move the
        # BiCodec decoder to the GPU during inference.
        codec = BiCodecTokenizer(codec_path, torch.device("cpu"))
        codec.model.to(device).eval()

        return cls(model, tokenizer, codec, device, codec_config)

    @torch.inference_mode()
    def synthesize(
        self,
        text: str,
        temperature: float = 0.8,
        top_k: int = 50,
        top_p: float = 1.0,
        max_audio_seconds: float = 10.0,
        max_new_audio_tokens: int | None = None,
    ) -> SynthesisResult:
        """Generate Khmer speech for ``text`` with constrained token decoding."""
        text = text.strip()
        if not text:
            raise ValueError("Enter a Khmer phrase to synthesize.")
        if max_new_audio_tokens is None:
            sample_rate = int(self.codec.config["sample_rate"])
            hop_length = int(self.codec.config["latent_hop_length"])
            max_new_audio_tokens = ceil(max_audio_seconds * sample_rate / hop_length)
        if max_new_audio_tokens < 1:
            raise ValueError("Allow at least one semantic audio token.")

        prompt = (
            f"<|task_tts|><|start_content|>{text}"
            "<|end_content|><|start_global_token|>"
        )
        model_inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        prompt_length = model_inputs.input_ids.shape[1]
        semantic_start = self.global_token_count + 2

        def allowed_tokens(_batch_id: int, input_ids: torch.Tensor) -> list[int]:
            position = input_ids.shape[-1] - prompt_length
            if position < self.global_token_count:
                return self._global_ids
            if position == self.global_token_count:
                return [self.end_global_id]
            if position == self.global_token_count + 1:
                return [self.start_semantic_id]
            if position == semantic_start:
                return self._semantic_ids
            if position == semantic_start + max_new_audio_tokens:
                return [self.end_semantic_id]
            return self._semantic_or_end_ids

        pad_token_id = self.tokenizer.pad_token_id or self.tokenizer.eos_token_id
        generated = self.model.generate(
            **model_inputs,
            max_new_tokens=semantic_start + max_new_audio_tokens + 1,
            prefix_allowed_tokens_fn=allowed_tokens,
            do_sample=True,
            temperature=temperature,
            top_k=top_k,
            top_p=top_p,
            eos_token_id=self.end_semantic_id,
            pad_token_id=pad_token_id,
        )[0, prompt_length:].tolist()

        if (
            len(generated) < semantic_start + 2
            or generated[self.global_token_count:semantic_start]
            != [self.end_global_id, self.start_semantic_id]
            or generated[-1] != self.end_semantic_id
        ):
            raise RuntimeError(
                "The model did not produce a complete Spark-TTS audio sequence."
            )

        reached_limit = len(generated) == semantic_start + max_new_audio_tokens + 1
        if reached_limit:
            warnings.warn(
                "The generation reached the audio duration limit; speech may be cut off.",
                stacklevel=2,
            )

        global_tokens = [
            self.global_codes[token] for token in generated[: self.global_token_count]
        ]
        semantic_tokens = [
            self.semantic_codes[token] for token in generated[semantic_start:-1]
        ]

        waveform = self.codec.detokenize(
            torch.tensor([global_tokens], dtype=torch.long, device=self.device),
            torch.tensor([semantic_tokens], dtype=torch.long, device=self.device),
        )
        return SynthesisResult(
            waveform=np.asarray(waveform, dtype=np.float32),
            sample_rate=int(self.codec.config["sample_rate"]),
            reached_duration_limit=reached_limit,
        )

    def describe(self) -> str:
        """Return a short human-readable model summary."""
        return (
            f"Khmer Spark-TTS on {self.device} | "
            f"global tokens={self.global_token_count} | "
            f"semantic vocabulary={len(self._semantic_ids)} | "
            f"sample rate={self.codec.config['sample_rate']} Hz"
        )
