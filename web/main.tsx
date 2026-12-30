import { PageError } from "./pages";
import { useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

function App() {
  const [file, select] = useState<File>(),
    [error, fail] = useState(""),
    [busy, setBusy] = useState(false);
  const [status, update] = useState(""),
    [percent, set] = useState(0),
    [url, done] = useState(""),
    [name, title] = useState("");
  function choose(f?: File) {
    if (!f) return;
    if (!/\.(docx|pdf)$/i.test(f.name))
      return fail("Selecciona un PDF o DOCX.");
    fail("");
    select(f);
    title(f.name.replace(/\.[^.]+$/, ""));
  }
  function reset() {
    location.reload();
  }
  return (
    <>
      <header>
        <b><img src="./favicon.svg?v=2" width="22" height="22" alt="" /> Folio</b>
        <span>● Procesamiento local</span>
      </header>
      <main>
        <small>CONVERSOR DE LIBROS</small>
        <h1>
          De documento
          <br />a <i>libro digital.</i>
        </h1>
        <p>Convierte PDF y DOCX a EPUB gratis, sin subir archivos.</p>
        <section aria-live="polite">
          {busy ? (
            <>
              <h2>{status}</h2>
              <progress max="100" value={percent} />
              <button className="link" onClick={reset}>
                Cancelar
              </button>
            </>
          ) : url ? (
            <>
              <h2>Tu libro está listo</h2>
              <p>{name}.epub</p>
              <a href={url} download={name + ".epub"}>
                Descargar EPUB ↓
              </a>
              <button className="link" onClick={reset}>
                Convertir otro archivo
              </button>
            </>
          ) : file ? (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                const fields = new FormData(e.currentTarget),
                  cover = fields.get("cover") as File;
                setBusy(true);
                fail("");
                update("Preparando el archivo");
                set(2);
                try {
                  const { convert } = await import("./convert");
                  const blob = await convert(
                    file,
                    name.trim(),
                    String(fields.get("author")),
                    String(fields.get("lang")),
                    cover.size ? cover : undefined,
                    (s, n) => {
                      update(s);
                      set(n);
                    },
                    String(fields.get("ranges") || ""),
                  );
                  done(URL.createObjectURL(blob));
                } catch (err) {
                  if (err instanceof PageError) return fail(err.message);
                  console.error(err);
                  fail(
                    "No se pudo convertir. Comprueba que el archivo sea válido, esté sin contraseña y tengas conexión para cargar el OCR.",
                  );
                } finally {
                  setBusy(false);
                }
              }}
            >
              <strong>{file.name}</strong>
              <button className="link" type="button" onClick={reset}>
                Cambiar
              </button>
              <label>
                Título
                <input
                  required
                  pattern=".*\S.*"
                  value={name}
                  onChange={(e) => title(e.target.value)}
                />
              </label>
              <label>
                Autor (opcional)
                <input name="author" />
              </label>
              <label>
                Idioma del libro y OCR automático
                <select name="lang">
                  <option value="spa">Español</option>
                  <option value="eng">Inglés</option>
                </select>
              </label>
              <label>
                Portada (opcional)
                <input type="file" name="cover" accept="image/png,image/jpeg" />
              </label>
              {/\.pdf$/i.test(file.name) && (
                <label>
                  Conservar como imagen, sin OCR (opcional)
                  <input name="ranges" placeholder="Ej. 1, 3-5, 12" />
                  <span style={{ fontWeight: 400 }}>
                    Cuenta desde la primera p?gina del PDF, incluida la portada.
                  </span>
                </label>
              )}
              <button>Convertir a EPUB →</button>
            </form>
          ) : (
            <label
              className="drop"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                choose(e.dataTransfer.files[0]);
              }}
            >
              <input
                type="file"
                accept=".docx,.pdf"
                onChange={(e) => choose(e.target.files?.[0])}
              />
              <svg
                width="72"
                height="70"
                viewBox="0 0 72 70"
                fill="#fff7dc"
                stroke="#243f37"
                strokeWidth="2"
              >
                <rect
                  x="13"
                  y="12"
                  width="38"
                  height="49"
                  rx="4"
                  transform="rotate(-14 32 36)"
                  fill="#f7b258"
                />
                <rect
                  x="23"
                  y="9"
                  width="38"
                  height="50"
                  rx="4"
                  transform="rotate(9 42 34)"
                />
                <path d="M31 24l21 3m-22 5 21 3m-22 5 14 2" />
              </svg>
              <h2>Arrastra tu documento aquí</h2>
              <span>Seleccionar archivo ↑</span>
            </label>
          )}
          {error && <p role="alert">{error}</p>}
        </section>
        <footer>
          Sin registro · Sin anuncios · Tus archivos permanecen en tu
          dispositivo
        </footer>
        <details>
          <summary>¿Qué conserva la conversión?</summary>En DOCX se conservan
          títulos, listas, tablas e imágenes compatibles. En PDF se agrupan
          líneas para reconstruir párrafos. Las ilustraciones y las columnas pueden perderse.
          Las páginas sin texto usan OCR y pueden tardar varios minutos. Mantén
          esta pestaña abierta.
        </details>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
