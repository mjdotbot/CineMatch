// The "My matches" page.

import { getMatches } from "./api.js";
import { button, make, poster, stars } from "./make.js";
import { openSimilar } from "./similar.js";
import { NEEDED, count, forget, ratings, skip, skipFilm } from "./ratings.js";

const $ = id => document.getElementById(id);
let latest = 0;

function message(text, link) {
  const box = make("div", "message", make("p", "", text));
  if (link) {
    const a = make("a", "button plain", link);
    a.href = "#rate";
    box.append(a);
  }
  $("five").replaceChildren(box);
  $("took").textContent = "";
}

function reasons(film) {
  const { viewers, watched, liked, because, shared } = film.why;
  const lines = [];
  if (watched) {
    lines.push(`${watched} of the ${viewers} viewers most like you have seen it, and ${liked} gave it 4 stars or more.`);
  }
  if (because) lines.push(`It's close to ${because}, which you liked. They share: ${shared.join(", ")}.`);
  return make("div", "why", ...lines.map(line => make("p", "", line)));
}

function score(film, weight) {
  // The bar shows how much of the score came from each side of the blend.
  const people = make("i"), films = make("i"), meter = make("div", "meter", people, films);
  people.style.width = film.people * weight * 100 + "%";
  films.style.width = film.films * (1 - weight) * 100 + "%";
  return make("div", "score", make("b", "", `Match score ${Math.round(film.score * 100)}`), meter);
}

function matchCard(film, place, weight) {
  const facts = [film.year, film.genres.slice(0, 3).join(", "), `${film.average}★ from ${film.count} viewers`];
  const words = make("div", "words",
    make("div", "", make("h2", "", film.title), make("p", "facts", facts.filter(Boolean).join(" · "))),
    score(film, weight),
    reasons(film),
    make("div", "do",
      make("div", "row",
        button("Films like this", "link", () => openSimilar(film)),
        button("Not for me", "link", () => skipFilm(film.id))),
      make("p", "facts", "Seen it? Rate it to get a new match."),
      stars(film)));
  return make("article", place === 0 ? "match best" : "match", poster(film), words);
}

export async function showMatches() {
  const turn = ++latest;
  const enough = count() >= NEEDED;
  $("mix").hidden = !enough;
  if (!enough) {
    $("matches-note").textContent = "";
    $("matches-title").textContent = "Your matches start with your ratings";
    return message(`Rate at least ${NEEDED} films and your five matches will show up here.`, "Rate films");
  }
  $("matches-title").textContent = "Your five matches";
  $("matches-note").textContent = `Based on the ${count()} films you've rated.`;

  const weight = $("weight").value / 100;
  $("weight").setAttribute("aria-valuetext", `${$("weight").value}% people like you`);
  const stars = Object.fromEntries(Object.entries(ratings).map(([id, r]) => [id, r.stars]));
  try {
    const answer = await getMatches({ ratings: stars, weight, genre: $("match-genre").value || null, skip });
    if (turn !== latest) return;   // the slider moved again
    if (!answer.movies.length) return message("Nothing fits those choices. Try another genre, move the slider, or rate a few more films.");
    $("five").replaceChildren(...answer.movies.map((film, i) => matchCard(film, i, weight)));
    $("took").textContent = `Scored every film in ${answer.took_ms} ms. 100 means both sides put the film first.`;
  } catch (error) {
    if (turn !== latest) return;
    if (error.unknown) return forget(error.unknown);   // this also asks again
    message(error.message);
  }
}

$("weight").addEventListener("input", showMatches);
$("match-genre").addEventListener("change", showMatches);
document.addEventListener("ratings-changed", () => {
  if ($("matches").hidden) return;
  $("content").focus({ preventScroll: true });   // the button that was clicked is about to go
  showMatches();
});
