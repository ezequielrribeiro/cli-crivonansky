"""Precedência e isolamento dos caminhos do runtime."""

from __future__ import annotations

from crivonansky import paths


def test_home_sobrepoe_o_padrao(tmp_path, monkeypatch):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))

    assert paths.state_dir() == tmp_path
    assert paths.pack_state_dir("mapper") == tmp_path / "workspace" / "mapper"
    assert paths.packs_store_dir() == tmp_path / "packs"
    assert paths.runtime_dir() == tmp_path / "runtime"


def test_config_precedencia(tmp_path, monkeypatch):
    monkeypatch.delenv("CRIVONANSKY_CONFIG", raising=False)
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))
    assert paths.config_file() == tmp_path / "crivonansky.json"

    explicit = tmp_path / "x.json"
    assert paths.config_file(str(explicit)) == explicit

    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(explicit))
    assert paths.config_file() == explicit
    assert paths.config_file(str(tmp_path / "y.json")) == tmp_path / "y.json"


def test_config_do_usuario_vence_o_legado(tmp_path, monkeypatch):
    monkeypatch.delenv("CRIVONANSKY_CONFIG", raising=False)
    home = tmp_path / "home"
    home.mkdir()
    user = home / "crivonansky.json"
    user.write_text("{}", encoding="utf-8")

    monkeypatch.setenv("CRIVONANSKY_HOME", str(home))
    assert paths.config_file() == user


def test_ensure_state_dir_cria(tmp_path, monkeypatch):
    home = tmp_path / "novo"
    monkeypatch.setenv("CRIVONANSKY_HOME", str(home))

    assert paths.ensure_state_dir() == home
    assert home.is_dir()
