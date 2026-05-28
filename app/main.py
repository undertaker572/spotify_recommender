from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.recommender import engine, recommend


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine.load()
    yield


app = FastAPI(title="Spotify Recommender", lifespan=lifespan)


class RecommendRequest(BaseModel):
    track_name: str
    artist_name: str
    n: int = Field(10, ge=1, le=50)


class RecommendResponse(BaseModel):
    query: dict[str, Any]
    recommendations: list[dict[str, Any]]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/recommend", response_model=RecommendResponse)
def recommend_endpoint(body: RecommendRequest):
    recs = recommend(body.track_name, body.artist_name, n=body.n)
    if not recs:
        raise HTTPException(
            status_code=404,
            detail=f"Трек '{body.track_name}' / '{body.artist_name}' не найден",
        )
    return RecommendResponse(
        query={
            "track_name": body.track_name,
            "artist_name": body.artist_name,
            "n": body.n,
        },
        recommendations=recs,
    )