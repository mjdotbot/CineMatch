// Builds pieces of the page. Text always goes in as text, never as HTML.

import { rate, starsFor } from "./ratings.js";
import { openSimilar } from "./similar.js";

export const POSTERS = "images/posters.svg";

export function make(tag, className = "", ...children) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  element.append(...children);
  return element;
}

export function button(text, className, onClick) {
  const element = make("button", className, text);
  element.type = "button";
  element.addEventListener("click", onClick);
  return element;
}

function drawing(address, viewBox) {
  const space = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(space, "svg");
  svg.setAttribute("viewBox", viewBox);
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(space, "use");
  use.setAttribute("href", address);
  svg.append(use);
  return svg;
}

// Which drawing a poster gets: the first of these that the film has.
const DRAWINGS = ["Western", "Film-Noir", "Musical", "War", "Horror", "Animation", "Sci-Fi", "Fantasy",
  "Documentary", "Mystery", "Children", "Crime", "Romance", "Adventure", "Thriller", "Action", "Comedy", "Drama"];

// Ground, main shape, highlight, shadow, title
const COLOURS = [
  ["#f6b93b", "#d1303a", "#fff3d6", "#3b0d18", "#3b0d18"],
  ["#0f5e6b", "#f4a9a0", "#ffe5b8", "#062b33", "#ffe5b8"],
  ["#f28f7c", "#8d1836", "#ffe2c4", "#3d0a1b", "#3d0a1b"],
  ["#2f3278", "#ff7a59", "#ffd8a8", "#14153b", "#ffd8a8"],
  ["#c9e6dd", "#16706a", "#f2643f", "#0d3a3b", "#0d3a3b"],
  ["#7b1e3a", "#f7a89a", "#ffd23f", "#35091a", "#ffe1d8"],
  ["#ffd4cb", "#c2263b", "#fff6ea", "#263a6e", "#263a6e"],
  ["#2c6043", "#e8b34a", "#f6e9c0", "#10291c", "#f6e9c0"],
];

// A poster drawn from the film's genre. The same film always looks the same.
export function poster(film, clickable = true) {
  const genre = DRAWINGS.find(g => film.genres.includes(g)) || "Drama";
  const [a, b, c, d, text] = COLOURS[(film.id * 7 + film.title.length) % COLOURS.length];
  const size = film.title.length > 34 ? " longest" : film.title.length > 17 ? " long" : "";
  const name = make("span", "name" + size, film.title);
  if (film.year) name.append(make("small", "", String(film.year)));

  const element = make(clickable ? "button" : "div", "poster" + (film.id % 2 ? " flip" : ""));
  const colours = { "--a": a, "--b": b, "--c": c, "--d": d, "--text": text };
  for (const key in colours) element.style.setProperty(key, colours[key]);
  element.append(drawing(`${POSTERS}#${genre.toLowerCase()}`, "0 0 200 300"), name);
  if (clickable) {
    element.type = "button";
    element.setAttribute("aria-label", `${film.title}${film.year ? ", " + film.year : ""}. Show films like this`);
    element.addEventListener("click", () => openSimilar(film));
  }
  return element;
}

// Five stars. Clicking the current rating again removes it.
export function stars(film) {
  const row = make("div", "stars");
  row.setAttribute("role", "group");
  row.setAttribute("aria-label", `Rate ${film.title}`);
  const buttons = [1, 2, 3, 4, 5].map(n => button("", "", () => {
    rate(film, starsFor(film.id) === n ? 0 : n);
    show();
  }));
  buttons.forEach((b, i) => {
    b.append(drawing(`${POSTERS}#star`, "0 0 24 24"));
    b.setAttribute("aria-label", i ? `${i + 1} stars` : "1 star");
  });
  function show() {
    const now = starsFor(film.id);
    buttons.forEach((b, i) => {
      b.classList.toggle("on", i < now);
      b.setAttribute("aria-pressed", String(i + 1 === now));
    });
  }
  show();
  row.append(...buttons);
  return row;
}

export function genreOptions(select, genres) {
  for (const genre of genres) select.append(new Option(genre, genre));
}
