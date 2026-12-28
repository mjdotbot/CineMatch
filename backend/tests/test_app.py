"""Run with: python -m pytest"""

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.app import app, model
from recommender.films import tidy_title

page = TestClient(app)
IDS = {film["title"]: film["id"] for film in model.films}
SPACE_FAN = {IDS["Alien"]: 5, IDS["The Matrix"]: 5, IDS["Blade Runner"]: 4, IDS["Titanic"]: 1}


def ask(ratings=SPACE_FAN, **more):
    return page.post("/api/recommend", json={"ratings": ratings, **more})


def test_data():
    assert model.grid.shape == (3000, 6596)
    assert (model.grid > 0).sum() == 774684
    assert (model.grid > 0).sum(axis=0).min() == 10


def test_titles_are_tidied():
    assert tidy_title("Matrix, The (1999)") == ("The Matrix", 1999)
    assert tidy_title("Seven (a.k.a. Se7en) (1995)") == ("Seven", 1995)
    assert tidy_title("(500) Days of Summer (2009)") == ("(500) Days of Summer", 2009)


def test_five_new_films_best_first():
    films = ask().json()["movies"]
    scores = [f["score"] for f in films]
    assert len(films) == 5
    assert scores == sorted(scores, reverse=True) and 0 < scores[-1] and scores[0] <= 1
    assert not {f["id"] for f in films} & set(SPACE_FAN)


@pytest.mark.parametrize("weight", [0, 0.3, 0.7, 1])
def test_score_is_the_weighted_blend(weight):
    for film in ask(weight=weight).json()["movies"]:
        blend = weight * film["people"] + (1 - weight) * film["films"]
        assert film["score"] == pytest.approx(blend, abs=0.002)


def test_reasons_match_the_data():
    rated = {model.column[i]: s for i, s in SPACE_FAN.items()}
    nearest = model.score(rated)[3]
    for film in ask().json()["movies"]:
        stars = model.grid[nearest, model.column[film["id"]]]
        assert film["why"]["viewers"] == 40
        assert film["why"]["watched"] == (stars > 0).sum()
        assert film["why"]["liked"] == (stars >= 4).sum()
        assert film["why"]["because"] != "Titanic"   # one star isn't a like


def test_neighbours_use_cosine_similarity():
    me = np.zeros(len(model.films))
    for i, stars in SPACE_FAN.items():
        me[model.column[i]] = stars - 2.5
    by_hand = model.likes @ me / (np.linalg.norm(model.likes, axis=1) * np.linalg.norm(me))
    nearest = model.score({model.column[i]: s for i, s in SPACE_FAN.items()})[3]
    assert by_hand[nearest].min() >= np.sort(by_hand)[-40] - 1e-5


def test_genre_and_skip():
    first = ask(genre="Comedy").json()["movies"]
    assert first and all("Comedy" in f["genres"] for f in first)
    again = ask(genre="Comedy", skip=[first[0]["id"]]).json()["movies"]
    assert first[0]["id"] not in [f["id"] for f in again]


def test_only_low_ratings_still_works():
    assert ask({i: 1 for i in SPACE_FAN}).status_code == 200


@pytest.mark.parametrize("body, status", [
    ({"ratings": {}}, 422),
    ({"ratings": {1: 5, 2: 5}}, 422),
    ({"ratings": {1: 5, 2: 5, 3: 6}}, 422),
    ({"ratings": {1: 5, 2: 5, 3: 0}}, 422),
    ({"ratings": {1: 5, 2: 5, 99999999: 5}}, 404),
    ({"ratings": SPACE_FAN, "weight": 2}, 422),
    ({"ratings": SPACE_FAN, "genre": "Cooking"}, 400),
])
def test_clear_errors(body, status):
    answer = page.post("/api/recommend", json=body)
    assert answer.status_code == status
    assert answer.json()["error"].endswith(".")


def test_recent_films_are_there():
    years = {film["title"]: film["year"] for film in model.films}
    assert years["Oppenheimer"] == 2023 and years["Everything Everywhere All at Once"] == 2022


def test_unknown_films_are_named_so_the_page_can_forget_them():
    answer = ask({**SPACE_FAN, 99999999: 5})
    assert answer.status_code == 404 and answer.json()["unknown"] == [99999999]


def test_similar_films():
    films = page.get(f"/api/movies/{IDS['Toy Story']}/similar").json()["movies"]
    assert len(films) == 5 and IDS["Toy Story"] not in [f["id"] for f in films]
    assert "Animation" in films[0]["genres"] and films[0]["shared"]
    row = np.delete(model.similarity[model.column[IDS["Toy Story"]]], model.column[IDS["Toy Story"]])
    assert films[0]["score"] == pytest.approx(row.max(), abs=0.001)
    assert page.get("/api/movies/99999999/similar").status_code == 404


def test_search_and_pages():
    assert page.get("/api/movies?search=matrix 1999").json()["movies"][0]["title"] == "The Matrix"
    assert page.get("/api/movies?search=zzzz").json() == {"total": 0, "more": False, "movies": []}
    one, two = (page.get(f"/api/movies?page={n}").json()["movies"] for n in (1, 2))
    assert len(one) == 24 and one[0]["count"] >= two[0]["count"]
    assert not {f["id"] for f in one} & {f["id"] for f in two}


def test_pages_open_but_backend_files_do_not():
    assert "CineMatch" in page.get("/").text
    assert page.get("/api/results").json()["films"] == 6596
    for address in ("/backend/app.py", "/../backend/app.py", "/%2e%2e/data/ratings.csv", "/data/ratings.csv"):
        assert page.get(address).status_code == 404
