#!/usr/bin/env python3
"""Comprueba si los enlaces de data/links.json siguen vivos y limpia los caídos.

Uso:
    python3 scripts/check_links.py                    # solo informa
    python3 scripts/check_links.py --write            # además marca status "dead" / "ok"
    python3 scripts/check_links.py --prune            # borra los "dead", preguntando uno a uno
    python3 scripts/check_links.py --write --prune    # comprueba, marca y después pregunta

Un enlace se da por caído si el dominio no existe, responde 404/410 o la página
dice que el dominio está en venta. Los 403/429/5xx (antibots, Cloudflare,
caídas puntuales) solo se informan: no cambian el estado.

--prune solo no hace peticiones: trabaja con los status que ya hay en el fichero.
Para cada enlace caído pregunta: s = borrar, n = conservar (opción por defecto),
q = parar. Lo confirmado hasta ese momento se guarda, también al parar con Ctrl+C.
"""
import argparse
import json
import re
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "links.json"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
PARKED = re.compile(r"domain (is )?for sale|buy this domain|may be for sale|sedoparking|hugedomains|coming soon", re.I)


def check(link):
    req = urllib.request.Request(link["url"], headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read(100_000).decode("utf-8", "replace")
            if PARKED.search(body) and len(body) < 60_000:
                return "dead", "dominio en venta o aparcado"
            return "ok", str(r.status)
    except urllib.error.HTTPError as e:
        return ("dead" if e.code in (404, 410) else "unknown"), str(e.code)
    except Exception as e:  # DNS, TLS, timeouts
        msg = str(getattr(e, "reason", e))
        dns = re.search(r"nodename|not known|Name or service|getaddrinfo", msg)
        return ("dead" if dns else "unknown"), msg[:80]


def check_all(links, write):
    """Comprueba todos los enlaces; con write actualiza su status. Devuelve cuántos cambian."""
    print(f"Comprobando {len(links)} enlaces…")
    with ThreadPoolExecutor(16) as pool:
        results = list(pool.map(check, links))

    changed = 0
    for link, (status, detail) in zip(links, results):
        if status == "unknown":
            print(f"?  {link['name']}: {detail}  {link['url']}")
            continue
        if status != link.get("status", "ok") and link.get("status") != "review":
            print(f"{'✗' if status == 'dead' else '✓'}  {link['name']}: {link.get('status')} → {status} ({detail})  {link['url']}")
            if write:
                link["status"] = status
                changed += 1
    return changed


def ask(link, n, total):
    print(f"\n[{n}/{total}] {link['name']} — {link['description']}")
    print(f"        {link['url']}  ({link['category']} / {link['subcategory']})")
    while True:
        answer = input("        ¿Borrar? [s/N/q] ").strip().lower()
        if answer in ("s", "si", "sí", "y", "yes"):
            return "delete"
        if answer in ("", "n", "no"):
            return "keep"
        if answer in ("q", "quit"):
            return "quit"


def prune(links):
    """Pregunta por cada enlace caído y devuelve la lista sin los que se confirman."""
    dead = [l for l in links if l.get("status") == "dead"]
    if not dead:
        print("No hay enlaces con status \"dead\".")
        return links, 0

    print(f"\n{len(dead)} enlaces caídos. s = borrar, n = conservar, q = parar.")
    to_delete = set()
    try:
        for n, link in enumerate(dead, 1):
            answer = ask(link, n, len(dead))
            if answer == "quit":
                break
            if answer == "delete":
                to_delete.add(id(link))
    except (KeyboardInterrupt, EOFError):
        print("\nInterrumpido: se guarda lo confirmado hasta ahora.")

    return [l for l in links if id(l) not in to_delete], len(to_delete)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="actualiza el status de los enlaces comprobados")
    parser.add_argument("--prune", action="store_true", help="borra los enlaces caídos, con confirmación uno a uno")
    args = parser.parse_args()

    links = json.loads(DATA.read_text(encoding="utf-8"))
    changed = deleted = 0

    if args.write or not args.prune:
        changed = check_all(links, args.write)
        print(f"\n{len(links)} enlaces comprobados, {changed} actualizados.")

    if args.prune:
        links, deleted = prune(links)
        print(f"\n{deleted} enlaces borrados, quedan {len(links)}.")

    if changed or deleted:
        DATA.write_text(json.dumps(links, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
