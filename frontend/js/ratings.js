// Remembers the ratings in this browser, so closing the tab doesn't lose them.

const KEY = "cinematch";
export const NEEDED = 3;

let saved = { ratings: {}, skip: [] };
try {
  const old = JSON.parse(localStorage.getItem(KEY));
  if (old?.ratings && Array.isArray(old.skip)) saved = old;
} catch { /* nothing saved, or storage is turned off */ }

// ratings: { film id: { stars, film } }
export const ratings = saved.ratings;
export const skip = saved.skip;

function changed() {
  try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch { /* keep going without saving */ }
  document.dispatchEvent(new Event("ratings-changed"));
}

export const count = () => Object.keys(ratings).length;
export const starsFor = id => ratings[id]?.stars || 0;

export function rate(film, stars) {
  if (stars) ratings[film.id] = { stars, film };
  else delete ratings[film.id];
  changed();
}

// Drops saved films that aren't in the data any more.
export function forget(ids) {
  for (const id of ids) delete ratings[id];
  changed();
}

export function skipFilm(id) {
  skip.push(id);
  changed();
}

export function clearAll() {
  for (const id in ratings) delete ratings[id];
  skip.length = 0;
  changed();
}
