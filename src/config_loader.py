"""Centralized environment variable loading for the trading agent configuration."""

import json
import os
from dotenv import load_dotenv

load_dotenv()

# Testnet by default so new clones do not hit mainnet without an explicit choice.
USE_TESTNET = os.getenv("USE_TESTNET", "true").strip().lower() in {"1", "true", "yes", "on"}


def _get_env(name: str, default: str | None = None, required: bool = False) -> str | None:
    """Fetch an environment variable with optional default and required validation."""
    value = os.getenv(name, default)
    if required and (value is None or value == ""):
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _get_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int | None = None) -> int | None:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"Invalid integer for {name}: {raw}") from exc


def _get_json(name: str, default: dict | None = None) -> dict | None:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise RuntimeError(f"Environment variable {name} must be a JSON object")
        return parsed
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON for {name}: {raw}") from exc


def _get_list(name: str, default: list[str] | None = None) -> list[str] | None:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    raw = raw.strip()
    # Support JSON-style lists
    if raw.startswith("[") and raw.endswith("]"):
        try:
            parsed = json.loads(raw)
            if not isinstance(parsed, list):
                raise RuntimeError(f"Environment variable {name} must be a list if using JSON syntax")
            return [str(item).strip().strip('"\'') for item in parsed if str(item).strip()]
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Invalid JSON list for {name}: {raw}") from exc
    # Fallback: comma separated string
    values = []
    for item in raw.split(","):
        cleaned = item.strip().strip('"\'')
        if cleaned:
            values.append(cleaned)
    return values or default


_hyperliquid_network_raw = (_get_env("HYPERLIQUID_NETWORK") or "mainnet").lower()
_hyperliquid_network = "testnet" if USE_TESTNET else _hyperliquid_network_raw

_dry_run_raw = os.getenv("HYPERLIQUID_DRY_RUN")
if _dry_run_raw is None or str(_dry_run_raw).strip() == "":
    # Safe default: dry-run when on testnet (no orders) until HYPERLIQUID_DRY_RUN=false.
    _hyperliquid_dry_run = USE_TESTNET
else:
    _hyperliquid_dry_run = str(_dry_run_raw).strip().lower() in {"1", "true", "yes", "on"}

CONFIG = {
    # Hyperliquid
    "use_testnet": USE_TESTNET,
    "hyperliquid_dry_run": _hyperliquid_dry_run,
    "hyperliquid_private_key": _get_env("HYPERLIQUID_PRIVATE_KEY") or _get_env("LIGHTER_PRIVATE_KEY"),
    "mnemonic": _get_env("MNEMONIC"),
    "hyperliquid_base_url": _get_env("HYPERLIQUID_BASE_URL"),
    "hyperliquid_network": _hyperliquid_network,
    "hyperliquid_vault_address": _get_env("HYPERLIQUID_VAULT_ADDRESS") or _get_env("HYPERLIQUID_ACCOUNT_ADDRESS"),

    # LLM — Anthropic Claude API (primary); validated when TradingAgent starts (not at import).
    "anthropic_api_key": _get_env("ANTHROPIC_API_KEY", required=False),
    "llm_model": _get_env("LLM_MODEL", "claude-sonnet-4-20250514"),
    "sanitize_model": _get_env("SANITIZE_MODEL", "claude-haiku-4-5-20251001"),
    "max_tokens": _get_int("MAX_TOKENS", 4096),
    "enable_tool_calling": _get_bool("ENABLE_TOOL_CALLING", False),

    # Extended thinking (Claude)
    "thinking_enabled": _get_bool("THINKING_ENABLED", False),
    "thinking_budget_tokens": _get_int("THINKING_BUDGET_TOKENS", 10000),

    # Runtime controls
    "assets": _get_env("ASSETS"),  # e.g., "BTC ETH SOL OIL GOLD SPX"
    "interval": _get_env("INTERVAL"),  # e.g., "5m", "1h"

    # Risk management
    "max_position_pct": _get_env("MAX_POSITION_PCT", "20"),
    "max_position_usd": _get_env("MAX_POSITION_USD") or _get_env("MAX_POSITION_SIZE"),
    "max_loss_per_position_pct": _get_env("MAX_LOSS_PER_POSITION_PCT", "20"),
    "max_leverage": _get_env("MAX_LEVERAGE", "2"),
    "max_total_exposure_pct": _get_env("MAX_TOTAL_EXPOSURE_PCT", "80"),
    "daily_loss_circuit_breaker_pct": _get_env("DAILY_LOSS_CIRCUIT_BREAKER_PCT", "25"),
    "max_daily_loss_usd": _get_env("MAX_DAILY_LOSS_USD") or _get_env("MAX_DAILY_LOSS"),
    "mandatory_sl_pct": _get_env("MANDATORY_SL_PCT", "5"),
    "max_concurrent_positions": _get_env("MAX_CONCURRENT_POSITIONS", "10"),
    "min_balance_reserve_pct": _get_env("MIN_BALANCE_RESERVE_PCT", "10"),

    # API server
    "api_host": _get_env("API_HOST", "0.0.0.0"),
    "api_port": _get_env("APP_PORT") or _get_env("API_PORT") or "3000",

    # Legacy / optional
    "taapi_api_key": _get_env("TAAPI_API_KEY"),
    "openrouter_api_key": _get_env("OPENROUTER_API_KEY"),
}
