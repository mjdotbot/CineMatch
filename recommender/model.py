"""The recommender. It blends two scores:

1. People: what the viewers most like you enjoyed (user-based collaborative
   filtering with cosine similarity).
2. Films: how close a film's genres and tags are to films you rated
   (TF-IDF with cosine similarity).
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from recommender import films as film_data

NEIGHBOURS = 40   # how many similar viewers to listen to
WEIGHT = 0.7      # share from people: as accurate as any blend tested, with more range
MIDDLE = 2.5      # above this is a like, below it is a dislike
HOW_MANY = 5


def words_for(film):
    """Genres and tags as separate words, so 'dark comedy' stays together."""
    return [g.lower() for g in film["genres"]] + ["tag:" + t for t in film["tags"]]


def zero_to_one(scores, rated):
    """Scale scores so the best film not rated yet is 1. Below 0 becomes 0."""
    scores = np.clip(scores, 0, None)
    scores[rated] = 0
    best = scores.max()
    return scores / best if best > 0 else scores


class Recommender:
    def __init__(self):
        self.films, self.grid = film_data.load()
        self.column = {film["id"]: i for i, film in enumerate(self.films)}

        # Likes become positive numbers, dislikes negative, not rated stays 0.
        self.likes = np.where(self.grid > 0, self.grid - MIDDLE, 0).astype("float32")
        self.lengths = np.linalg.norm(self.likes, axis=1)

        # How similar every film is to every other film, worked out once here.
        self.tfidf = TfidfVectorizer(analyzer=words_for)
        self.film_words = self.tfidf.fit_transform(self.films)
        self.similarity = cosine_similarity(self.film_words).astype("float32")

    def score(self, ratings, weight=WEIGHT, leave_out=None):
        """Score every film for one person. `ratings` is {column: stars}.

        `leave_out` hides one person in the data. Only the accuracy test uses it.
        """
        rated = list(ratings)
        me = np.array([ratings[column] - MIDDLE for column in rated], dtype="float32")

        # People: find the most similar viewers, then average what they thought.
        # This is cosine similarity. Films I haven't rated are 0, so they can be left out.
        size = np.maximum(self.lengths * np.linalg.norm(me), 1e-9)
        closeness = self.likes[:, rated] @ me / size
        if leave_out is not None:
            closeness[leave_out] = -1
        nearest = np.argsort(-closeness, kind="stable")[:NEIGHBOURS]
        nearest = nearest[closeness[nearest] > 0]
        people = zero_to_one(closeness[nearest] @ self.likes[nearest], rated)

        # Films: how close is each film to the ones this person liked?
        films = zero_to_one(me @ self.similarity[rated], rated)

        total = weight * people + (1 - weight) * films
        return total, people, films, nearest

    def recommend(self, ratings, weight=WEIGHT, genre=None, skip=()):
        """Return the five best films. `ratings` is {film id: stars}."""
        rated = {self.column[i]: stars for i, stars in ratings.items()}
        total, people, films, nearest = self.score(rated, weight)

        allowed = np.ones(len(self.films), dtype=bool)
        allowed[list(rated)] = False
        allowed[[self.column[i] for i in skip if i in self.column]] = False
        if genre:
            allowed &= np.array([genre in film["genres"] for film in self.films])
        total = np.where(allowed, total, 0)

        best = np.argsort(-total, kind="stable")[:HOW_MANY]
        return [
            {
                **self.public(i),
                "score": round(float(total[i]), 3),
                "people": round(float(people[i]), 3),
                "films": round(float(films[i]), 3),
                "why": self.why(i, rated, nearest),
            }
            for i in best if total[i] > 0
        ]

    def why(self, film, rated, nearest):
        """The facts behind one suggestion."""
        stars = self.grid[nearest, film]
        liked = [i for i, s in rated.items() if s > MIDDLE and self.similarity[film, i] > 0]
        closest = max(liked, key=lambda i: self.similarity[film, i] * (rated[i] - MIDDLE), default=None)
        return {
            "viewers": len(nearest),
            "watched": int((stars > 0).sum()),
            "liked": int((stars >= 4).sum()),
            "because": self.films[closest]["title"] if closest is not None else None,
            "shared": self.shared_words(film, closest) if closest is not None else [],
        }

    def shared_words(self, a, b):
        """Up to three genres or tags that make two films similar, strongest first."""
        both = self.film_words[a].multiply(self.film_words[b]).tocsr()
        names = self.tfidf.get_feature_names_out()
        order = np.argsort(-both.data, kind="stable")
        words = [names[both.indices[i]].removeprefix("tag:") for i in order]
        return list(dict.fromkeys(words))[:3]   # "sci-fi" can be both a genre and a tag

    def similar(self, film_id):
        """The five films closest to this one, from the ready-made matrix."""
        film = self.column[film_id]
        closeness = self.similarity[film].copy()
        closeness[film] = -1
        # Many films share the same genres, so popular ones win a tie.
        counts = np.array([f["count"] for f in self.films])
        best = np.lexsort((-counts, -closeness.round(4)))[:HOW_MANY]
        return [
            {**self.public(i), "score": round(float(closeness[i]), 3), "shared": self.shared_words(film, i)}
            for i in best if closeness[i] > 0
        ]

    def public(self, i):
        """What the page gets to know about a film."""
        film = self.films[i]
        return {key: film[key] for key in ("id", "title", "year", "genres", "average", "count")}
