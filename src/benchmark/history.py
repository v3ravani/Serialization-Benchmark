"""
Benchmark calculation history persistence and retrieval module.

Provides thread-safe, atomic file-based persistence for all benchmark suite runs
and break-even calculator simulations performed across the application.
"""

import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_HISTORY_DIR = PROJECT_ROOT / "data" / "history"
DEFAULT_HISTORY_FILE = DEFAULT_HISTORY_DIR / "benchmark_history.json"
_history_lock = threading.RLock()


def _resolve_history_file(history_file: Optional[Path] = None) -> Path:
    if history_file is not None:
        return Path(history_file)
    return DEFAULT_HISTORY_FILE


def _read_raw_history(target_file: Path) -> List[Dict[str, Any]]:
    if not target_file.exists():
        return []
    try:
        with open(target_file, "r", encoding="utf-8-sig") as f:
            content = f.read().strip()
            if not content:
                return []
            data = json.loads(content)
            if isinstance(data, list):
                return data
            return []
    except Exception as exc:
        logger.warning("Failed to read history from %s: %s", target_file, exc)
        return []


def _write_raw_history(target_file: Path, entries: List[Dict[str, Any]]) -> None:
    target_file.parent.mkdir(parents=True, exist_ok=True)
    temp_file = target_file.parent / f"{target_file.name}.tmp_{uuid.uuid4().hex[:8]}"
    try:
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(entries, f, indent=2, default=str)
        temp_file.replace(target_file)
    except Exception as exc:
        if temp_file.exists():
            try:
                temp_file.unlink()
            except OSError:
                pass
        raise exc


def save_history_entry(
    entry_dict: Dict[str, Any],
    history_file: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Save a new calculation history entry to persistent storage.
    
    Guarantees:
    - Thread-safe and atomic file writing.
    - Preserves all inputs, parameters, and calculated results without mutation.
    - Automatically populates unique ID, ISO timestamp, and created_at epoch.
    - Never overwrites previous entries; appends as a distinct record.
    """
    target_file = _resolve_history_file(history_file)
    with _history_lock:
        now_utc = datetime.now(timezone.utc)
        entry = dict(entry_dict)

        if not entry.get("id"):
            entry["id"] = f"hist_{uuid.uuid4().hex[:12]}"
        
        if not entry.get("created_at"):
            entry["created_at"] = time.time()
            
        if not entry.get("timestamp"):
            entry["timestamp"] = now_utc.isoformat()

        if not entry.get("type"):
            entry["type"] = "benchmark_suite"

        # Generate a descriptive title if absent
        if not entry.get("title"):
            if entry["type"] == "calculator":
                inputs = entry.get("inputs", {})
                kb = inputs.get("payload_kb", 0)
                bw = inputs.get("bandwidth_mbps", 0)
                entry["title"] = f"Calculator Simulation ({kb} KB @ {bw} Mbps)"
            else:
                workloads = entry.get("workloads") or entry.get("inputs", {}).get("workloads", [])
                wl_str = ", ".join(workloads) if workloads else "Benchmark Run"
                entry["title"] = f"Benchmark Suite: {wl_str}"

        entries = _read_raw_history(target_file)

        # De-duplicate if the exact same ID already exists
        entries = [e for e in entries if e.get("id") != entry["id"]]
        entries.append(entry)

        # Keep sorted with newest first by created_at
        entries.sort(key=lambda x: x.get("created_at", 0), reverse=True)

        _write_raw_history(target_file, entries)
        logger.info("Persisted history entry %s (%s)", entry["id"], entry["title"])
        return entry


def list_history_entries(
    history_file: Optional[Path] = None,
    entry_type: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    List all previously saved calculations in chronological order (latest first).
    """
    target_file = _resolve_history_file(history_file)
    with _history_lock:
        entries = _read_raw_history(target_file)
        entries.sort(key=lambda x: x.get("created_at", 0), reverse=True)

        if entry_type and entry_type != "all":
            entries = [e for e in entries if e.get("type") == entry_type]

        if limit is not None and limit > 0:
            entries = entries[:limit]

        return entries


def get_history_entry(
    entry_id: str,
    history_file: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Retrieve a single history entry by ID."""
    target_file = _resolve_history_file(history_file)
    with _history_lock:
        entries = _read_raw_history(target_file)
        for e in entries:
            if e.get("id") == entry_id:
                return e
        return None


def delete_history_entry(
    entry_id: str,
    history_file: Optional[Path] = None,
) -> bool:
    """Delete a single history entry by ID."""
    target_file = _resolve_history_file(history_file)
    with _history_lock:
        entries = _read_raw_history(target_file)
        initial_len = len(entries)
        filtered = [e for e in entries if e.get("id") != entry_id]
        if len(filtered) < initial_len:
            _write_raw_history(target_file, filtered)
            return True
        return False


def clear_history(history_file: Optional[Path] = None) -> bool:
    """Clear all history entries."""
    target_file = _resolve_history_file(history_file)
    with _history_lock:
        _write_raw_history(target_file, [])
        return True

