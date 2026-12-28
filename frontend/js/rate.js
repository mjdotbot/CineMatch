// The "Rate films" page.

import { getMovies } from "./api.js";
import { make, poster, stars } from "./make.js";
import { NEEDED, clearAll, count, ratings } from "./ratings.js";

const $ = id => document.getElementById(id);
const wall = $("wall");
let page = 1;
let latest = 0;

const card = film => make("article", "", poster(film), stars(film));

async function load(startAgain) {
  const turn = ++latest;
  page = startAgain ? 1 : page + 1;
  const genre = $("rate-genre").value;
  const search = $("search").value.trim();

  if ($("only-mine").checked) {
    const mine = Object.values(ratings).map(r => r.film)
      .filter(f => !genre || f.genres.includes(genre))
      .filter(f => f.title.toLowerCase().includes(search.toLowerCase()));
    wall.replaceChildren(...mine.map(card));
    $("found").textContent = mine.length ? "" : "No rated films to show here.";
    $("more").hidden = true;
    return;
  }

  try {
    const answer = await getMovies(search, genre, page);
    if (turn !== latest) return;   // a newer search has started
    if (startAgain) wall.replaceChildren();
    wall.append(...answer.movies.map(card));
    $("more").hidden = !answer.more;
    $("found").textContent = answer.total
      ? `${answer.total.toLocaleString()} ${answer.total === 1 ? "film" : "films"}, most-rated first`
      : "No film found. Check the spelling, or try one from 2023 or earlier.";
  } catch (error) {
    if (turn === latest) $("found").textContent = error.message;
  }
}

function updateTray() {
  const n = count();
  $("tray-text").textContent = n === 0 ? `Rate ${NEEDED} films to see your matches.`
    : n < NEEDED ? `${n} rated. ${NEEDED - n} more to go.`
    : `${n} rated.`;
  $("clear").hidden = n === 0;
  $("see-matches").setAttribute("aria-disabled", String(n < NEEDED));
}

export function showRate() {
  updateTray();
  load(true);
}

let wait;
$("search").addEventListener("input", () => { clearTimeout(wait); wait = setTimeout(() => load(true), 200); });
$("find").addEventListener("submit", event => event.preventDefault());
$("rate-genre").addEventListener("change", () => load(true));
$("only-mine").addEventListener("change", () => load(true));
$("more").addEventListener("click", () => load(false));
$("clear").addEventListener("click", () => { clearAll(); load(true); });
$("see-matches").addEventListener("click", event => { if (count() < NEEDED) event.preventDefault(); });
document.addEventListener("ratings-changed", updateTray);
