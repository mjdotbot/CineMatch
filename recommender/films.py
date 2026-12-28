"""Reads the MovieLens files and tidies them up."""

import re
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"

# A film needs this many ratings before CineMatch will suggest it.
MIN_RATINGS = 10


def tidy_title(raw):
    """Turn 'Matrix, The (1999)' into ('The Matrix', 1999)."""
    raw = raw.strip()
    year = re.search(r"\((\d{4})\)$", raw)
    title = re.sub(r"\s*\((\d{4})\)$", "", raw)
    # Drop a second name in brackets, such as "Seven (a.k.a. Se7en)".
    title = re.sub(r"(\s*\([^)]*\))+$", "", title) or title
    moved = re.match(r"^(.*), (The|A|An|Les|La|Le|L'|Il|Das|Der|Die|El|Los)$", title)
    if moved:
        gap = "" if moved[2].endswith("'") else " "
        title = moved[2] + gap + moved[1]
    return title, int(year[1]) if year else None


def load():
    """Return the films, and a grid of ratings with one row per person.

    In the grid, 0 means "not rated".
    """
    movies = pd.read_csv(DATA / "movies.csv")
    ratings = pd.read_csv(DATA / "ratings.csv")
    tags = pd.read_csv(DATA / "tags.csv")

    counts = ratings.groupby("movieId").size()
    movies = movies[movies.movieId.isin(counts[counts >= MIN_RATINGS].index)]
    movies = movies.reset_index(drop=True)
    column = {movie_id: i for i, movie_id in enumerate(movies.movieId)}

    ratings = ratings[ratings.movieId.isin(column)]
    people = {user_id: i for i, user_id in enumerate(sorted(ratings.userId.unique()))}
    grid = np.zeros((len(people), len(movies)), dtype="float32")
    grid[ratings.userId.map(people), ratings.movieId.map(column)] = ratings.rating

    # "in netflix queue" says nothing about the film itself.
    tags = tags.assign(tag=tags.tag.str.lower().str.strip())
    tags = tags[tags.tag != "in netflix queue"]
    tags_by_film = tags.groupby("movieId").tag.apply(lambda t: sorted(set(t)))

    films = []
    for i, row in enumerate(movies.itertuples()):
        title, year = tidy_title(row.title)
        stars = grid[:, i][grid[:, i] > 0]
        genres = [] if "no genres" in row.genres else row.genres.split("|")
        films.append({
            "id": int(row.movieId),
            "title": title,
            "year": year,
            "genres": genres,
            "tags": list(tags_by_film.get(row.movieId, [])),
            "average": round(float(stars.mean()), 1),
            "count": len(stars),
        })
    return films, grid
