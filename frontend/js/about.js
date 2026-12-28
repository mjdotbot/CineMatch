// The "How it works" page. All numbers come from recommender/evaluate.py.

import { getResults } from "./api.js";
import { make } from "./make.js";

const $ = id => document.getElementById(id);
const percent = n => Math.round(n * 100) + "%";
const NAMES = { blend: "CineMatch's blend", people: "People only", popular: "Most popular films", films: "Films only" };

export async function showAbout() {
  try {
    const r = await getResults();
    const m = r.methods;
    $("people-count").textContent = r.people.toLocaleString();
    $("film-count").textContent = r.films.toLocaleString();
    $("tested-title").textContent = `About ${Math.round(m.blend.right * 100)} in 100 suggestions were films people really liked`;
    $("tested-how").textContent = `CineMatch saw only ${r.shown} ratings from each of ${r.tested_on} people and suggested five films. ` +
      `A suggestion counts as right if that person had really given the film 4 stars or more. Films they never rated count as wrong, so the true share may be higher.`;
    const best = Math.max(...Object.values(m).map(method => method.right));
    $("bars").replaceChildren(...["blend", "people", "popular", "films"].map(key => {
      const bar = make("i");
      bar.style.width = `calc((100% - 60px) * ${m[key].right / best})`;
      return make("div", key === "blend" ? "bar main" : "bar", make("span", "", NAMES[key]), make("div", "", bar, percent(m[key].right)));
    }));
    $("tested-note").textContent = `In ${percent(m.blend.any_right)} of tests, at least one of the five was right. ` +
      `People only is about as accurate as the blend, but the blend suggested ${m.blend.different_films.toLocaleString()} different films across all tests, against ${m.people.different_films} for people only and ${m.popular.different_films} for the most popular films.`;
  } catch (error) {
    $("tested-how").textContent = error.message;
  }
}
