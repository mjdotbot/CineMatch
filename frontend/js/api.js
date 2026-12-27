// Every question the page asks the backend goes through this file.

async function ask(address, options) {
  let answer;
  try {
    answer = await fetch(address, options);
  } catch {
    throw new Error("Can't reach CineMatch. Check that it's still running in the terminal.");
  }
  const data = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(data.error || "Something went wrong. Please try again.");
  return data;
}

export const getGenres = () => ask("/api/genres");
export const getResults = () => ask("/api/results");
export const getSimilar = id => ask(`/api/movies/${id}/similar`);
export const getMovies = (search, genre, page) =>
  ask("/api/movies?" + new URLSearchParams({ search, genre, page }));
export const getMatches = taste => ask("/api/recommend", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(taste),
});
