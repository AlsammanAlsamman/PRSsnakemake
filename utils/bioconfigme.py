"""
bioconfigme - Configuration management utilities

Centralized access to analysis and software configuration.
All configuration access should go through this module.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Sequence

import yaml


class ConfigError(Exception):
    """Raised when configuration is invalid or missing."""


def _load_config_file(file_path: Path) -> Dict[str, Any]:
    """Load a single YAML configuration file."""
    if not file_path.exists():
        raise ConfigError(f"Configuration file not found: {file_path}")

    try:
        with file_path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"Failed to parse YAML file {file_path}: {exc}")
    except Exception as exc:
        raise ConfigError(f"Failed to read configuration file {file_path}: {exc}")


def _get_config() -> Dict[str, Any]:
    """Load and merge all configuration files."""
    # Repo convention: configuration lives in `config/`.
    config_dir = Path("config")

    analysis_config = _load_config_file(config_dir / "analysis.yml")
    software_config = _load_config_file(config_dir / "software.yml")

    return {"analysis": analysis_config, "software": software_config}


def get_results_dir() -> str:
    """Return results directory path from analysis configuration."""
    config = _get_config()
    results_dir = config["analysis"].get("results_dir")
    if not results_dir:
        raise ConfigError("results_dir not found in config/analysis.yml")
    return str(results_dir)


def get_analysis_value(
    path: Sequence[str], *, required: bool = True, default: Optional[Any] = None
) -> Any:
    """Get a value from analysis configuration using a path of keys."""
    config = _get_config()
    value: Any = config["analysis"]
    path_str = ".".join(path)

    try:
        for key in path:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                if required:
                    raise ConfigError(f"Configuration key '{path_str}' not found in config/analysis.yml")
                return default
    except (TypeError, KeyError):
        if required:
            raise ConfigError(f"Configuration key '{path_str}' not found in config/analysis.yml")
        return default

    return value


def get_software_module(tool_name: str) -> str:
    """Return the module string for a software tool."""
    config = _get_config()
    software = config["software"]

    if tool_name not in software:
        raise ConfigError(f"Software tool '{tool_name}' not found in config/software.yml")

    tool_config = software[tool_name]
    module = tool_config.get("module")
    if not module:
        raise ConfigError(f"Module not defined for tool '{tool_name}' in config/software.yml")

    return str(module)


def get_software_params(tool_name: str) -> Dict[str, Any]:
    """Return the params map for a software tool (empty dict if none)."""
    config = _get_config()
    software = config["software"]

    if tool_name not in software:
        raise ConfigError(f"Software tool '{tool_name}' not found in config/software.yml")

    tool_config = software[tool_name]
    params = tool_config.get("params", {})
    if params is None:
        return {}
    if not isinstance(params, dict):
        raise ConfigError(f"params for tool '{tool_name}' must be a mapping in config/software.yml")
    return params


def get_software_value(
    path: Sequence[str], *, required: bool = True, default: Optional[Any] = None
) -> Any:
    """Get a value from software configuration using a path of keys."""
    config = _get_config()
    value: Any = config["software"]
    path_str = ".".join(path)

    try:
        for key in path:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                if required:
                    raise ConfigError(f"Configuration key '{path_str}' not found in config/software.yml")
                return default
    except (TypeError, KeyError):
        if required:
            raise ConfigError(f"Configuration key '{path_str}' not found in config/software.yml")
        return default

    return value


def get_default_resources() -> Dict[str, Any]:
    """Return default resources from analysis config, with safe fallback."""
    default_value = {"mem_mb": 32000, "cores": 2, "time": "00:30:00"}
    try:
        value = get_analysis_value(["default_resources"], required=False, default=default_value)
        if isinstance(value, dict):
            return {**default_value, **value}
        return default_value
    except ConfigError:
        return default_value
