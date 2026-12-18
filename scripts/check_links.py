#!/usr/bin/env python3
"""Comprueba si los enlaces de data/links.json siguen vivos.

Uso:
    python3 scripts/check_links.py            # solo informa
    python3 scripts/check_links.py --write    # además marca status "dead" / "ok"

Un enlace se da por caído si el dominio no existe, responde 404/410 o la página
dice que el dominio está en venta. Los 403/429/5xx (antibots, Cloudflare,
caídas puntuales) solo se informan: no cambian el estado.
"""
import json
import re
import sys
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


def main():
    write = "--write" in sys.argv
    links = json.loads(DATA.read_text(encoding="utf-8"))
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

    if write and changed:
        DATA.write_text(json.dumps(links, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n{len(links)} enlaces comprobados, {changed} actualizados.")


if __name__ == "__main__":
    main()
