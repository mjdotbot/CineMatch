// The "films like this" window.

import { getSimilar } from "./api.js";
import { make, poster } from "./make.js";

const box = document.getElementById("similar");
const list = document.getElementById("similar-list");
const note = document.getElementById("similar-note");
let latest = 0;

document.getElementById("similar-close").addEventListener("click", () => box.close());
box.addEventListener("click", event => { if (event.target === box) box.close(); });

export async function openSimilar(film) {
  const turn = ++latest;
  document.getElementById("similar-title").textContent = `Films like ${film.title}`;
  note.textContent = "Looking…";
  list.replaceChildren();
  if (!box.open) box.showModal();
  try {
    const { movies } = await getSimilar(film.id);
    if (turn !== latest) return;   // another film was opened in the meantime
    note.textContent = movies.length
      ? "Closest by genres and tags. 100% means they share exactly the same ones."
      : "This film has no genres or tags to compare.";
    list.replaceChildren(...movies.map(m => make("div", "", poster(m),
      make("p", "", make("strong", "", `${Math.round(m.score * 100)}% similar`), `Both: ${m.shared.join(", ")}`))));
  } catch (error) {
    if (turn === latest) note.textContent = error.message;
  }
}
