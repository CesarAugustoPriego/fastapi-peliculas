const API = window.location.hostname.endsWith(".vercel.app")
  ? "/api"
  : "https://fastapi-peliculas-ljw9.onrender.com";

const loginPanel = document.querySelector("#login-panel");
const loginForm = document.querySelector("#login-form");
const catalog = document.querySelector("#catalog");
const movieForm = document.querySelector("#movie-form");
const movieList = document.querySelector("#movie-list");
const status = document.querySelector("#status");
const formTitle = document.querySelector("#form-title");
const saveMovie = document.querySelector("#save-movie");
const cancelEdit = document.querySelector("#cancel-edit");

let token = null;
let editingId = null;

function showStatus(message, error = false) {
  status.textContent = message;
  status.classList.toggle("error", error);
}

function resetMovieForm() {
  editingId = null;
  movieForm.reset();
  formTitle.textContent = "Agregar película";
  saveMovie.textContent = "Guardar película";
  cancelEdit.hidden = true;
}

function signOut() {
  token = null;
  movieList.replaceChildren();
  resetMovieForm();
  catalog.hidden = true;
  loginPanel.hidden = false;
}

async function api(path, { method = "GET", body } = {}) {
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`${API}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body)
    });
  } catch {
    throw new Error("No se pudo conectar con la API. Revisa Render y la configuración de CORS.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && token) {
      signOut();
      throw new Error("Vuelve a iniciar sesión.");
    }

    const detail = data?.detail;
    if (typeof detail === "string") throw new Error(detail);
    if (Array.isArray(detail)) {
      throw new Error(detail.map(item => item.msg).join(". "));
    }
    throw new Error(`La API devolvió el código ${response.status}.`);
  }

  return data;
}

function editMovie(movie) {
  editingId = movie.id;
  for (const field of ["title", "category", "year", "rating", "overview"]) {
    movieForm.elements.namedItem(field).value = movie[field];
  }
  formTitle.textContent = `Editar película #${movie.id}`;
  saveMovie.textContent = "Guardar cambios";
  cancelEdit.hidden = false;
  movieForm.elements.namedItem("title").focus();
}

async function loadMovies() {
  const movies = await api("/movies");
  movieList.replaceChildren();

  if (movies.length === 0) {
    const row = movieList.insertRow();
    const cell = row.insertCell();
    cell.colSpan = 7;
    cell.textContent = "Todavía no hay películas registradas.";
    return;
  }

  for (const movie of movies) {
    const row = movieList.insertRow();
    for (const field of ["id", "title", "year", "rating", "category", "overview"]) {
      row.insertCell().textContent = movie[field];
    }

    const actions = document.createElement("div");
    actions.className = "actions";

    const edit = document.createElement("button");
    edit.type = "button";
    edit.textContent = "Editar";
    edit.className = "secondary";
    edit.addEventListener("click", () => editMovie(movie));

    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "Eliminar";
    remove.className = "danger";
    remove.addEventListener("click", async () => {
      if (!window.confirm(`¿Eliminar «${movie.title}»?`)) return;
      remove.disabled = true;
      try {
        await api(`/movies/${movie.id}`, { method: "DELETE" });
        if (editingId === movie.id) resetMovieForm();
        await loadMovies();
        showStatus("Película eliminada.");
      } catch (error) {
        showStatus(error.message, true);
      } finally {
        remove.disabled = false;
      }
    });

    actions.append(edit, remove);
    row.insertCell().append(actions);
  }
}

loginForm.addEventListener("submit", async event => {
  event.preventDefault();
  const button = loginForm.querySelector("button");
  const fields = new FormData(loginForm);
  button.disabled = true;
  showStatus("Conectando con la API…");

  try {
    const result = await api("/login", {
      method: "POST",
      body: { email: fields.get("email"), password: fields.get("password") }
    });
    if (typeof result !== "string" || !result) {
      throw new Error("El servidor no devolvió un token válido.");
    }

    token = result;
    await loadMovies();
    loginForm.reset();
    loginPanel.hidden = true;
    catalog.hidden = false;
    showStatus("Sesión iniciada.");
  } catch (error) {
    signOut();
    showStatus(error.message, true);
  } finally {
    button.disabled = false;
  }
});

movieForm.addEventListener("submit", async event => {
  event.preventDefault();
  const fields = new FormData(movieForm);
  const id = editingId;
  const body = {
    title: fields.get("title").trim(),
    overview: fields.get("overview").trim(),
    year: Number(fields.get("year")),
    rating: Number(fields.get("rating")),
    category: fields.get("category").trim()
  };

  saveMovie.disabled = true;
  try {
    await api(id === null ? "/movies/" : `/movies/${id}`, {
      method: id === null ? "POST" : "PUT",
      body
    });
    resetMovieForm();
    await loadMovies();
    showStatus(id === null ? "Película agregada." : "Película actualizada.");
  } catch (error) {
    showStatus(error.message, true);
  } finally {
    saveMovie.disabled = false;
  }
});

cancelEdit.addEventListener("click", resetMovieForm);
document.querySelector("#logout").addEventListener("click", () => {
  signOut();
  showStatus("Sesión cerrada.");
});
