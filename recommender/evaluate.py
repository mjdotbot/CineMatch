"""Measures how good the suggestions are. Run it with:

    python -m recommender.evaluate

For each person in the data, it shows the recommender only 10 of their ratings,
asks for five films, and checks them against the ratings it kept hidden.
Half of the people choose the settings. The other half give the final numbers.
"""

import json
from pathlib import Path

import numpy as np

from recommender.model import HOW_MANY, WEIGHT, Recommender

RESULTS = Path(__file__).with_name("results.json")
SHOWN = 10     # ratings the recommender gets to see
REPEATS = 3    # different random picks of those 10


def pick(model, method, shown, person, likes):
    """Five suggestions from one method."""
    if method == "popular":
        scores = (likes - (model.grid[person] >= 4)).astype("float64")
    else:
        weight = {"people": 1.0, "films": 0.0}.get(method, method)
        scores = model.score(shown, weight, leave_out=person)[0].astype("float64")
    scores[list(shown)] = -1
    return np.argsort(-scores, kind="stable")[:HOW_MANY]


def test(model, people, method):
    right, any_right, variety, seen = [], [], [], set()
    likes = (model.grid >= 4).sum(axis=0)   # how many people liked each film
    for repeat in range(REPEATS):
        for person in people:
            rated = np.flatnonzero(model.grid[person])
            np.random.default_rng([repeat, person]).shuffle(rated)
            shown = {int(i): float(model.grid[person, i]) for i in rated[:SHOWN]}
            hidden_likes = {int(i) for i in rated[SHOWN:] if model.grid[person, i] >= 4}
            if not hidden_likes:
                continue
            five = pick(model, method, shown, person, likes)
            hits = sum(int(i) in hidden_likes for i in five)
            right.append(hits / HOW_MANY)
            any_right.append(hits > 0)
            # Variety: 1 minus the average similarity between the five films.
            pairs = model.similarity[np.ix_(five, five)][np.triu_indices(HOW_MANY, 1)]
            variety.append(1 - pairs.mean())
            seen.update(five.tolist())
    return {
        "right": round(float(np.mean(right)), 3),
        "any_right": round(float(np.mean(any_right)), 3),
        "variety": round(float(np.mean(variety)), 3),
        "different_films": len(seen),
        "tests": len(right),
    }


def main():
    model = Recommender()
    everyone = np.random.default_rng(1).permutation(len(model.grid))
    half = len(everyone) // 2
    choosing, final = everyone[:half], everyone[half:]

    print("Choosing the blend (share of right suggestions):")
    for weight in (0.9, 0.8, 0.7, 0.6, 0.5):
        print(f"  {weight:.0%} people:", test(model, choosing, weight))

    print("\nFinal numbers, on people not used above:")
    methods = {"blend": WEIGHT, "people": "people", "films": "films", "popular": "popular"}
    results = {}
    for name, method in methods.items():
        results[name] = test(model, final, method)
        print(f"  {name}:", results[name])

    RESULTS.write_text(json.dumps({
        "people": len(model.grid), "films": len(model.films),
        "ratings": int((model.grid > 0).sum()), "tested_on": len(final),
        "shown": SHOWN, "weight": WEIGHT, "methods": results,
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
