"""Makes the files in data/ from the full MovieLens 32M dataset.

You only need this to change the sample. The app runs on the files it made.
Download and unzip https://files.grouplens.org/datasets/movielens/ml-32m.zip, then:

    python -m recommender.make_data path/to/ml-32m

The full dataset has 32 million ratings, too many for a small app. This keeps a
random sample of people who were still rating films recently, so new films have
enough ratings, and the tags that people use most for each film.
"""

import sys
from pathlib import Path

import pandas as pd

from recommender.films import DATA, MIN_RATINGS

PEOPLE = 3000                   # how many people to keep
ACTIVE_SINCE = "2022-01-01"     # they rated at least one film after this day
FEWEST, MOST = 50, 1000         # ratings per person: enough to learn from, but no extremes
TAGS_PER_FILM = 10
TAG_USERS = 3                   # a tag needs this many people, which drops one-off notes
SEED = 1


def pick_people(ratings):
    """A random sample of people who were active recently."""
    people = ratings.groupby("userId").agg(count=("rating", "size"), last=("timestamp", "max"))
    since = pd.Timestamp(ACTIVE_SINCE).timestamp()
    fits = people[(people["last"] >= since) & people["count"].between(FEWEST, MOST)]
    print(f"{len(fits):,} people fit, keeping {PEOPLE:,}")
    return fits.sample(PEOPLE, random_state=SEED).index


def pick_tags(tags):
    """The tags that most people gave each film."""
    tags = tags.dropna(subset=["tag"])
    tags = tags.assign(tag=tags.tag.str.lower().str.strip())
    useless = (tags.tag == "in netflix queue") | tags.tag.str.startswith("nudity")
    tags = tags[~useless].drop_duplicates(["userId", "movieId", "tag"])
    counts = tags.groupby(["movieId", "tag"]).size().reset_index(name="people")
    counts = counts[counts.people >= TAG_USERS]
    counts = counts.sort_values(["movieId", "people", "tag"], ascending=[True, False, True])
    return counts.groupby("movieId").head(TAGS_PER_FILM)[["movieId", "tag"]]


def main(source):
    small = {"userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"}
    ratings = pd.read_csv(source / "ratings.csv", dtype=small)
    ratings = ratings[ratings.userId.isin(pick_people(ratings))]

    # Leave out films the app would skip anyway.
    counts = ratings.groupby("movieId").size()
    kept = counts[counts >= MIN_RATINGS].index
    ratings = ratings[ratings.movieId.isin(kept)]

    movies = pd.read_csv(source / "movies.csv")
    movies = movies[movies.movieId.isin(kept)]
    tags = pick_tags(pd.read_csv(source / "tags.csv", usecols=["userId", "movieId", "tag"]))
    tags = tags[tags.movieId.isin(kept)]

    ratings[["userId", "movieId", "rating"]].to_csv(DATA / "ratings.csv", index=False)
    movies.to_csv(DATA / "movies.csv", index=False)
    tags.to_csv(DATA / "tags.csv", index=False)
    print(f"{len(ratings):,} ratings of {len(movies):,} films, {len(tags):,} tags")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Say where the unzipped ml-32m folder is: python -m recommender.make_data path/to/ml-32m")
    main(Path(sys.argv[1]))
