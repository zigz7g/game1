from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd


class DataFrameCache:
    def __init__(self, cache_dir: Path, ttl_minutes: int = 60) -> None:
        self.cache_dir = cache_dir
        self.ttl = timedelta(minutes=ttl_minutes)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        safe_key = key.replace("/", "_").replace("\\", "_").replace(":", "_")
        return self.cache_dir / f"{safe_key}.csv"

    def load(self, key: str) -> pd.DataFrame | None:
        path = self._path(key)
        if not path.exists():
            return None
        modified_at = datetime.fromtimestamp(path.stat().st_mtime)
        if datetime.now() - modified_at > self.ttl:
            return None
        return pd.read_csv(path, index_col=0, parse_dates=True)

    def save(self, key: str, data: pd.DataFrame) -> None:
        self._path(key).write_text(data.to_csv(), encoding="utf-8")
