from pathlib import Path
from types import SimpleNamespace

import pytest

from docutranslate.translation import opus
from docutranslate.translation.segmentation import split_source


def test_splitting_keeps_every_character_and_respects_token_budget() -> None:
    text = "First sentence. Second sentence.\n" + "X" * 100 + "\n\nEnd"
    spans = list(split_source(text, len, 20))

    assert spans[0].text == "First sentence."
    assert "".join(span.text for span in spans) == text
    assert all(span.text == text[span.start : span.end] for span in spans)
    assert all(len(span.text) <= 20 for span in spans)


def test_splitting_reports_a_character_that_cannot_fit() -> None:
    with pytest.raises(ValueError, match="offset 0"):
        list(split_source("A", lambda text: len(text) + 3, 3))


def test_missing_assets_are_actionable(tmp_path: Path) -> None:
    with pytest.raises(opus.ModelUnavailableError, match=r"Missing files: model.bin"):
        opus.OpusTranslator(tmp_path)


def test_corrupt_assets_are_actionable(tmp_path: Path) -> None:
    for name in opus.MODEL_FILES:
        (tmp_path / name).touch()

    with pytest.raises(opus.ModelUnavailableError, match="Reprepare"):
        opus.OpusTranslator(tmp_path)


def test_inference_accounts_for_special_tokens_and_rejects_truncation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in opus.MODEL_FILES:
        (tmp_path / name).touch()

    def fake_spm(**_: str) -> SimpleNamespace:
        return SimpleNamespace(
            encode=lambda text, out_type: text.split(),
            decode=" ".join,
        )

    options: dict[str, object] = {}
    hypotheses = [["xin", "chào", "</s>"]]

    def fake_translate(
        batch: list[list[str]], **kwargs: object
    ) -> list[SimpleNamespace]:
        assert batch == [[">>vie<<", "Hello", "</s>"]]
        options.update(kwargs)
        return [SimpleNamespace(hypotheses=hypotheses)]

    translator = SimpleNamespace(translate_batch=fake_translate)
    monkeypatch.setattr(opus, "SentencePieceProcessor", fake_spm)
    monkeypatch.setattr(
        opus.ctranslate2, "Translator", lambda *args, **kwargs: translator
    )
    provider = opus.OpusTranslator(tmp_path, max_input_tokens=3)

    assert provider.token_count("Hello") == 3
    assert provider.translate_batch(["  ", "Hello"]) == ["  ", "xin chào"]
    assert options["max_input_length"] == 3
    with pytest.raises(opus.TranslationError, match="input token budget"):
        provider.translate_batch(["Two words"])

    hypotheses[0].pop()
    with pytest.raises(opus.TranslationError, match="output limit"):
        provider.translate_batch(["Hello"])
