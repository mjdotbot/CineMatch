# CineMatch

Rate a few films you've seen and get five suggestions, with the reasons behind each one. It works on phones and laptops.

It's a hybrid recommender: 70% of a film's score comes from viewers with your taste, and 30% from films like the ones you liked. You can change that mix on the page and watch the list change.

## Run it

You need [Python](https://www.python.org/downloads/) 3.11 or newer. Open this folder in VS Code, then open **Terminal > New Terminal** and run:

| Windows | Mac or Linux |
|---|---|
| `python start.py` | `python3 start.py` |

The first start installs what it needs, which can take a few minutes. Then open http://127.0.0.1:5002. Press Ctrl+C in the terminal to stop.

## What's where

```
cinematch/
  frontend/              What people see
    index.html           All four pages: home, rate, matches, how it works
    css/                 base.css (shared) and pages.css
    js/main.js           Start here: shows the right page
    js/rate.js ...       One script per page
    js/api.js            Every request to the backend
    images/posters.svg   One drawing per genre, coloured in by make.js
  backend/               What answers the page
    app.py               The FastAPI server and every /api address
    tests/               Automatic checks
  recommender/           The machine learning
    films.py             Reads and tidies the data
    model.py             The two scores and the blend
    evaluate.py          Measures how good the suggestions are
    results.json         What it measured, shown on "How it works"
  data/                  The MovieLens files
  start.py               Installs and starts everything
```

## The API

FastAPI makes a page where you can try each address: http://127.0.0.1:5002/docs (it needs internet).

| Address | What it does |
|---|---|
| `POST /api/recommend` | Takes ratings, returns five films with scores and reasons |
| `GET /api/movies/{id}/similar` | Five films like this one, from the similarity matrix built at the start |
| `GET /api/movies` | Search films, with `search`, `genre` and `page` |
| `GET /api/genres`, `GET /api/results` | The genre list, and the test results |

## How it works

1. **People like you.** Ratings above 2.5 stars count as likes and below as dislikes. Cosine similarity finds the 40 viewers closest to you, and their ratings are averaged, with closer viewers counting more. This is user-based collaborative filtering.
2. **Films like yours.** Each film's genres and tags become a TF-IDF vector. Cosine similarity between every pair of films is worked out once at the start.
3. **The blend.** Both scores are scaled so the best film you haven't rated gets 1, then mixed 70/30.

MovieLens has 100,836 ratings of 9,724 films by 610 people. CineMatch keeps the 3,650 films with at least five ratings, which leaves 90,274 ratings.

## How good is it?

The test shows the recommender 10 ratings from a person, asks for five films, and checks them against that person's hidden ratings. A film is right if they gave it 4 stars or more. Half of the people were used to choose the blend. These numbers come from the other 305.

| Method | Right suggestions | At least one of five right | Different films suggested | Variety within a list |
|---|---|---|---|---|
| **Blend (70/30)** | **46.7%** | **82.1%** | **189** | **0.936** |
| People only | 47.0% | 82.9% | 113 | 0.957 |
| Films only | 3.4% | 14.3% | 1,031 | 0.153 |
| Most popular films | 36.9% | 72.7% | 9 | 0.982 |

Variety is 1 minus the average similarity between the five films. So the blend is as accurate as people only and reaches 67% more of the catalogue, but a single list isn't more varied.

To measure again, which takes a minute or two (on Windows, use `.venv\Scripts\python`):

```
.venv/bin/python -m recommender.evaluate
```

## Run the tests

```
.venv\Scripts\python -m pytest        (Windows)
.venv/bin/python -m pytest            (Mac or Linux)
```

## Credits

Data: [MovieLens ml-latest-small](https://grouplens.org/datasets/movielens/) by GroupLens at the University of Minnesota, who don't endorse this project. It may be shared under the same terms but not used commercially. Keep `data/MOVIELENS-README.txt`, which holds those terms, next to the data.

F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and Context. ACM Transactions on Interactive Intelligent Systems 5, 4: 19:1-19:19. https://doi.org/10.1145/2827872

Fonts: Big Shoulders Display and Instrument Sans, under the SIL Open Font License. The posters are drawings made for this project, not the films' real posters.
