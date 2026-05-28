from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

_DEFAULT_ARTIFACTS = Path(__file__).resolve().parent.parent / "artifacts"
ARTIFACTS_DIR = Path(os.getenv("ARTIFACTS_DIR", _DEFAULT_ARTIFACTS))

_MATRIX_FILES = ("X_scaled.joblib", "features_matrix.joblib")


class RecommenderEngine:
    def __init__(self) -> None:
        self.meta: pd.DataFrame | None = None
        self.X: np.ndarray | None = None
        self._loaded = False

    def load(self) -> None:
        if self._loaded:
            return

        meta_path = ARTIFACTS_DIR / "tracks_meta.csv"
        if not meta_path.is_file():
            raise FileNotFoundError(f"Нет {meta_path}")

        matrix_path = next(
            (ARTIFACTS_DIR / name for name in _MATRIX_FILES if (ARTIFACTS_DIR / name).is_file()),
            None,
        )
        if matrix_path is None:
            raise FileNotFoundError(f"Нет матрицы в {ARTIFACTS_DIR}")

        self.meta = pd.read_csv(meta_path)
        self.meta.reset_index(drop=True, inplace=True)

        self.X = joblib.load(matrix_path)
        if hasattr(self.X, "toarray"):
            self.X = self.X.toarray()

        if self.X.shape[0] != len(self.meta):
            raise ValueError(f"meta {len(self.meta)} != matrix {self.X.shape[0]}")

        self._loaded = True

    def recommend(self, track_name: str, artist_name: str, n: int = 10) -> list[dict[str, Any]]:
        self.load()
        assert self.meta is not None and self.X is not None

        matches = self.meta[
            (self.meta["track_name"].str.lower() == track_name.strip().lower())
            & (
                self.meta["artists"]
                .str.lower()
                .str.contains(artist_name.strip().lower(), regex=False)
            )
        ]
        if matches.empty:
            return []

        exclude = set(matches.index)
        idx = int(matches.index[0])

        sim = cosine_similarity(self.X[idx].reshape(1, -1), self.X)[0]
        order = np.argsort(sim)[::-1]

        picked: list[int] = []
        for i in order:
            if i in exclude:
                continue
            picked.append(int(i))
            if len(picked) >= n:
                break

        out = self.meta.iloc[picked].copy()
        out["similarity"] = [round(float(sim[i]), 3) for i in picked]
        out = out.drop_duplicates(subset=["track_name", "artists"], keep="first")

        return [_row_to_dict(r) for _, r in out.iterrows()]


def _row_to_dict(row: pd.Series) -> dict[str, Any]:
    genre = row.get("track_genre", "")
    if isinstance(genre, list):
        genre = ", ".join(map(str, genre))
    elif pd.isna(genre):
        genre = ""
    else:
        genre = str(genre)

    return {
        "track_id": row.get("track_id"),
        "track_name": row["track_name"],
        "artists": row["artists"],
        "track_genre": genre,
        "similarity": float(row["similarity"]),
    }


engine = RecommenderEngine()


def recommend(track_name: str, artist_name: str, n: int = 10) -> list[dict[str, Any]]:
    return engine.recommend(track_name, artist_name, n=n)