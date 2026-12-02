from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import islice
from pathlib import Path

import ctranslate2
from sacremoses import MosesPunctNormalizer
from sentencepiece import SentencePieceProcessor

from docutranslate.translation.segmentation import (
    MAX_SOURCE_CHARACTERS,
    SourceSegment,
    split_source,
)

MODEL_FILES = (
    "model.bin",
    "config.json",
    "shared_vocabulary.json",
    "source.spm",
    "target.spm",
)
_LANGUAGE_TOKEN = ">>vie<<"
_END_TOKEN = "</s>"
_MAX_BATCH_SEGMENTS = 16
_MODEL_POSITION_LIMIT = 512


class ModelUnavailableError(RuntimeError):
    """The local assets or CPU are incompatible with the configured model."""


class TranslationError(RuntimeError):
    """Inference could not produce a complete result for a supplied segment."""


@dataclass(frozen=True, slots=True)
class TranslatedSegment:
    source: SourceSegment
    translation: str


class OpusTranslator:
    def __init__(
        self,
        model_dir: Path,
        *,
        threads: int = 2,
        max_input_tokens: int = 256,
        beam_size: int = 4,
    ) -> None:
        if threads < 1 or not 1 <= beam_size <= 8:
            raise ValueError(
                "Use at least one CPU thread and a beam size between 1 and 8"
            )
        if not 3 <= max_input_tokens <= _MODEL_POSITION_LIMIT:
            raise ValueError("Use an input token budget between 3 and 512")
        missing = [name for name in MODEL_FILES if not (model_dir / name).is_file()]
        if missing:
            files = ", ".join(missing)
            raise ModelUnavailableError(
                f"Prepare the local OPUS-MT model. Missing files: {files}"
            )

        try:
            self._source = SentencePieceProcessor(
                model_file=str(model_dir / "source.spm")
            )
            self._target = SentencePieceProcessor(
                model_file=str(model_dir / "target.spm")
            )
            self._translator = ctranslate2.Translator(
                str(model_dir),
                device="cpu",
                compute_type="int8",
                inter_threads=1,
                intra_threads=threads,
            )
        except (OSError, RuntimeError, ValueError) as error:
            raise ModelUnavailableError(
                "Reprepare the local OPUS-MT model and check CPU INT8 support"
            ) from error

        self._normalize = MosesPunctNormalizer(lang="en").normalize
        self._max_input_tokens = max_input_tokens
        self._beam_size = beam_size

    def _encode(self, text: str) -> list[str]:
        pieces = self._source.encode(self._normalize(text.strip()), out_type=str)
        return [_LANGUAGE_TOKEN, *pieces, _END_TOKEN]

    def token_count(self, text: str) -> int:
        return len(self._encode(text))

    def translate_batch(self, segments: Sequence[str]) -> list[str]:
        if len(segments) > _MAX_BATCH_SEGMENTS:
            raise ValueError(
                f"A batch may contain up to {_MAX_BATCH_SEGMENTS} segments"
            )
        if any(len(text) > MAX_SOURCE_CHARACTERS for text in segments):
            raise TranslationError("A segment exceeds the model input character limit")

        inputs = [self._encode(text) for text in segments]
        if any(len(tokens) > self._max_input_tokens for tokens in inputs):
            raise TranslationError("A segment exceeds the model input token budget")

        output = list(segments)
        active = [index for index, text in enumerate(segments) if text.strip()]
        if not active:
            return output

        try:
            results = self._translator.translate_batch(
                [inputs[index] for index in active],
                beam_size=self._beam_size,
                max_batch_size=self._max_input_tokens * 4,
                batch_type="tokens",
                max_input_length=self._max_input_tokens,
                max_decoding_length=_MODEL_POSITION_LIMIT - 1,
                return_end_token=True,
            )
            for index, result in zip(active, results, strict=True):
                tokens = result.hypotheses[0]
                if not tokens or tokens[-1] != _END_TOKEN:
                    raise TranslationError(
                        f"Translation hit the output limit at segment {index}"
                    )
                translated = self._target.decode(tokens[:-1]).strip()
                if not translated:
                    raise TranslationError(
                        f"The model returned empty output at segment {index}"
                    )
                output[index] = translated
        except TranslationError:
            raise
        except (IndexError, RuntimeError, ValueError) as error:
            raise TranslationError("Local OPUS-MT inference failed") from error
        return output

    def translate_text(self, text: str) -> Iterator[TranslatedSegment]:
        spans = split_source(text, self.token_count, self._max_input_tokens)
        while batch := list(islice(spans, _MAX_BATCH_SEGMENTS)):
            translations = self.translate_batch([span.text for span in batch])
            for span, translation in zip(batch, translations, strict=True):
                yield TranslatedSegment(span, translation)
