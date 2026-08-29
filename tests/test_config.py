from pathlib import Path

import pytest

from media_transcriber.config import (
    DATA_ROOT,
    ORICO_ROOT,
    Settings,
    resolve_device,
)


def test_default_settings_use_fixed_model_and_orico_paths():
    settings = Settings()
    assert settings.model_name == "FunAudioLLM/Fun-ASR-Nano-2512"
    assert settings.output_root == DATA_ROOT / "output"
    assert settings.temp_root == DATA_ROOT / "state" / "tmp"
    assert settings.language == "中文"
    assert settings.timestamp == "10m"


def test_settings_reject_unknown_device_and_timestamp():
    with pytest.raises(ValueError):
        Settings(device="cuda")
    with pytest.raises(ValueError):
        Settings(timestamp="17s")


def test_auto_prefers_mps_and_records_actual_device():
    result = resolve_device("auto", lambda: True)
    assert result.requested == "auto"
    assert result.actual == "mps"


def test_auto_can_fall_back_to_cpu_but_strict_mps_cannot():
    result = resolve_device("auto", lambda: False)
    assert result.actual == "cpu"
    with pytest.raises(RuntimeError, match="MPS"):
        resolve_device("mps", lambda: False)


def test_orico_root_is_not_a_home_project_path():
    assert str(ORICO_ROOT) == "/Volumes/ORICO"
    assert "~/Projects" not in str(DATA_ROOT)
