// Starts the app and shows the right page for the address, such as #rate.

import { getGenres } from "./api.js";
import { showAbout } from "./about.js";
import { genreOptions, poster } from "./make.js";
import { showMatches } from "./matches.js";
import { count, NEEDED } from "./ratings.js";
import { showRate } from "./rate.js";

const $ = id => document.getElementById(id);

// Three posters for the cinema screen on the home page.
const FAN = [
  { id: 2716, title: "Ghostbusters", year: 1984, genres: ["Comedy"], x: "-64%", turn: "-10deg" },
  { id: 1380, title: "Grease", year: 1978, genres: ["Musical"], x: "64%", turn: "10deg" },
  { id: 3037, title: "Little Big Man", year: 1970, genres: ["Western"], x: "0%", turn: "0deg" },
];

function showHome() {
  $("home-start").textContent = count() ? "Rate more films" : "Start rating";
  if (count() >= NEEDED) { $("home-start").textContent = "See my matches"; $("home-start").href = "#matches"; }
  else $("home-start").href = "#rate";
  $("fan").replaceChildren(...FAN.map(film => {
    const p = poster(film, false);
    p.style.setProperty("--x", film.x);
    p.style.setProperty("--turn", film.turn);
    return p;
  }));
}

const PAGES = { home: showHome, rate: showRate, matches: showMatches, about: showAbout };
const TITLES = { home: "CineMatch", rate: "Rate films | CineMatch", matches: "My matches | CineMatch", about: "How it works | CineMatch" };

function showPage(event) {
  const name = location.hash.slice(1) || "home";
  if (!PAGES[name]) return;   // the "Skip to the page" link
  for (const page in PAGES) $(page).hidden = page !== name;
  for (const link of document.querySelectorAll("nav a")) {
    if (link.hash === "#" + name) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  document.title = TITLES[name];
  if ($("similar").open) $("similar").close();
  PAGES[name]();
  if (event) { scrollTo(0, 0); $("content").focus({ preventScroll: true }); }
}

addEventListener("hashchange", showPage);
showPage();

getGenres().then(genres => {
  genreOptions($("rate-genre"), genres);
  genreOptions($("match-genre"), genres);
}).catch(() => { /* the page itself shows the error */ });
