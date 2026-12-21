# stash

Colección personal de herramientas y webs útiles, agrupadas por temas: utilidades, diseño, IA, desarrollo, música, juegos…

Es un site estático sin dependencias ni paso de build: `index.html` carga los datos de `data/` y los pinta con JavaScript.

## Estructura

```
index.html              página
assets/app.js           búsqueda, filtros y render
assets/style.css        estilos (claro y oscuro)
data/categories.json    categorías y subcategorías
data/links.json         los enlaces
scripts/check_links.py  comprueba si los enlaces siguen vivos
```

## Añadir un enlace

Añade una entrada a `data/links.json`:

```json
{
  "name": "iLovePDF",
  "url": "https://www.ilovepdf.com/",
  "description": "Unir, dividir, comprimir y convertir PDF online",
  "category": "utilidades",
  "subcategory": "pdf",
  "tags": ["online"],
  "status": "ok"
}
```

- `category` y `subcategory` son los `slug` de `data/categories.json`.
- `tags` admite: `online`, `app`, `open-source`, `api`, `español`, `catalán`.
- `status`: `ok`, `review` (pendiente de revisar, se muestra) o `dead` (caído, no se muestra).

## Verlo en local

```bash
python3 -m http.server 8787
```

y abre <http://localhost:8787>. Hace falta un servidor: abriendo `index.html` directamente, el navegador bloquea la carga de los JSON.

## Comprobar enlaces

```bash
python3 scripts/check_links.py                    # informa de cambios
python3 scripts/check_links.py --write            # y actualiza el status en links.json
python3 scripts/check_links.py --prune            # borra los "dead", preguntando uno a uno
python3 scripts/check_links.py --write --prune    # comprueba, marca y luego pregunta
```

Con `--prune`, para cada enlace caído responde `s` (borrar), `n` o Intro (conservar) o `q` (parar). Lo confirmado se guarda aunque pares a medias o pulses Ctrl+C. `--prune` solo no hace peticiones: usa los status que ya hay en el fichero.

## Publicar

GitHub Pages, desde la rama `main` y la carpeta raíz (Settings → Pages).
