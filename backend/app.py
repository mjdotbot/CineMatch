"""The web server. It answers /api requests and serves the frontend folder."""

import json
import time
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from recommender.model import WEIGHT, Recommender

ROOT = Path(__file__).resolve().parent.parent
PAGE_SIZE = 24
Stars = Annotated[float, Field(ge=0.5, le=5, multiple_of=0.5)]

app = FastAPI(title="CineMatch")
model = Recommender()   # reads the data and builds the matrix once, at the start
by_popularity = sorted(range(len(model.films)), key=lambda i: -model.films[i]["count"])
genres = sorted({g for film in model.films for g in film["genres"]})


class Taste(BaseModel):
    """What the page sends to get suggestions."""
    ratings: dict[int, Stars] = Field(min_length=3, max_length=500)
    weight: float = Field(default=WEIGHT, ge=0, le=1)
    genre: str | None = None
    skip: list[int] = Field(default=[], max_length=500)


@app.exception_handler(HTTPException)
async def known_problem(request, error):
    return JSONResponse({"error": error.detail}, status_code=error.status_code)


@app.exception_handler(RequestValidationError)
async def bad_request(request, error):
    message = "Something in that request isn't valid."
    if any("ratings" in map(str, e["loc"]) for e in error.errors()):
        message = "Rate at least 3 films, from half a star to 5 stars."
    return JSONResponse({"error": message}, status_code=422)


def check_genre(genre):
    if genre and genre not in genres:
        raise HTTPException(400, "That genre isn't in the list.")


def check_film(film_id):
    if film_id not in model.column:
        raise HTTPException(404, "CineMatch doesn't know that film.")


@app.get("/api/genres")
def list_genres():
    return genres


@app.get("/api/movies")
def list_movies(search: str = "", genre: str = "", page: int = Query(1, ge=1)):
    """Films to rate, most-rated first."""
    check_genre(genre)
    words = search.lower().split()
    found = []
    for i in by_popularity:
        film = model.films[i]
        text = f"{film['title']} {film['year']}".lower()
        if all(w in text for w in words) and (not genre or genre in film["genres"]):
            found.append(i)
    start = (page - 1) * PAGE_SIZE
    return {
        "total": len(found),
        "more": start + PAGE_SIZE < len(found),
        "movies": [model.public(i) for i in found[start:start + PAGE_SIZE]],
    }


@app.get("/api/movies/{film_id}/similar")
def similar_movies(film_id: int):
    """Five films like this one, with similarity scores."""
    check_film(film_id)
    return {"movie": model.public(model.column[film_id]), "movies": model.similar(film_id)}


@app.post("/api/recommend")
def recommend(taste: Taste):
    """Five suggestions for a set of ratings."""
    check_genre(taste.genre)
    unknown = [film_id for film_id in taste.ratings if film_id not in model.column]
    if unknown:   # the page uses this list to forget films that have left the data
        return JSONResponse({"error": "CineMatch doesn't know that film.", "unknown": unknown}, status_code=404)
    started = time.perf_counter()
    movies = model.recommend(taste.ratings, taste.weight, taste.genre, taste.skip)
    return {"movies": movies, "took_ms": round((time.perf_counter() - started) * 1000, 1)}


@app.get("/api/results")
def results():
    """The numbers that recommender/evaluate.py measured."""
    return json.loads((ROOT / "recommender" / "results.json").read_text(encoding="utf-8"))


# Last, so it doesn't hide the /api addresses. Only this folder can be opened.
app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True))
