#!/usr/bin/env python3
"""
Lo que no se copia EN EL MOMENTO del handoff, no se recupera después.

La respuesta llega a un sitio y el pipeline vive en otro. Entre los dos hay un
salto, y todo lo que no cruza ese salto (la atribución, el hilo, el motivo) se
reconstruye a mano, mal, o se pierde.

Esto cruza lo que llegó a tu CRM contra lo que había en el origen y te dice qué
se está cayendo por el camino. Y mira dos cosas que suelen pasar desapercibidas:

  · el campo vacío en el 100% de los registros, que no es un campo, es un hueco
  · el campo relleno en el 100% con UN SOLO valor, que parece lleno y no informa

No toca ninguna API, no escribe en ningún CRM y no escribe archivos.

Uso:
    python3 handoff.py deals.csv origen.csv
    python3 handoff.py deals.csv origen.csv --clave email --clave-origen correo
"""

import argparse
import csv
import sys
from collections import Counter

CLAVES = ("email", "correo", "e-mail", "mail", "contacto", "id", "hilo", "thread")


def carga(ruta):
    try:
        with open(ruta, newline="", encoding="utf-8-sig") as f:
            lector = csv.DictReader(f)
            return (lector.fieldnames or []), list(lector)
    except FileNotFoundError:
        sys.exit(f"No encuentro: {ruta}")


def busca_clave(cab, pedida, ruta):
    if pedida:
        if pedida not in cab:
            sys.exit(f"\n🔴 «{pedida}» no está en {ruta}.\n   Columnas: {', '.join(cab)}\n")
        return pedida
    for c in cab:
        if c.strip().lower() in CLAVES:
            return c
    sys.exit(
        f"\n🔴 No sé por qué columna cruzar {ruta}.\n"
        f"   Columnas: {', '.join(cab)}\n"
        f"   Dímelo con --clave / --clave-origen. Prefiero parar a cruzar por la\n"
        f"   columna equivocada y darte un 0% de trazabilidad que no significa nada.\n"
    )


def norm(v):
    return (v or "").strip().lower()


def pct(x, d=1):
    return f"{x * 100:.{d}f}".replace(".", ",") + "%"


def main():
    ap = argparse.ArgumentParser(description="Audita qué pierde tu handoff al CRM.")
    ap.add_argument("deals", help="CSV de lo que llegó al CRM")
    ap.add_argument("origen", help="CSV del origen: respuestas, conversaciones, contactos")
    ap.add_argument("--clave", help="Columna de cruce en deals.csv")
    ap.add_argument("--clave-origen", help="Columna de cruce en origen.csv")
    a = ap.parse_args()

    cab_d, deals = carga(a.deals)
    cab_o, origen = carga(a.origen)
    if not deals:
        sys.exit("El CSV de deals está vacío.")
    kd = busca_clave(cab_d, a.clave, a.deals)
    ko = busca_clave(cab_o, a.clave_origen, a.origen)

    claves_o = {norm(f.get(ko)) for f in origen if norm(f.get(ko))}
    claves_d = {norm(f.get(kd)) for f in deals if norm(f.get(kd))}
    n = len(deals)

    print(f"\n{'=' * 76}\n  AUDITORÍA DEL HANDOFF · {n} deals · {len(origen)} en el origen\n{'=' * 76}")
    print(f"\n  Cruzando «{kd}» de {a.deals} contra «{ko}» de {a.origen}")

    sin_clave = sum(1 for f in deals if not norm(f.get(kd)))
    huerfanos = [f for f in deals if norm(f.get(kd)) and norm(f.get(kd)) not in claves_o]
    perdidos = claves_o - claves_d
    trazables = n - sin_clave - len(huerfanos)

    print(f"\n  TRAZABILIDAD")
    print(f"    Deals que se pueden seguir hasta su origen  {trazables:>6}  {pct(trazables / n):>8}")
    print(f"    Deals sin la clave rellena                  {sin_clave:>6}  {pct(sin_clave / n):>8}")
    print(f"    Deals huérfanos (clave sin origen)          {len(huerfanos):>6}  {pct(len(huerfanos) / n):>8}")
    if origen:
        print(f"    Respuestas que nunca llegaron a deal        {len(perdidos):>6}"
              f"  {pct(len(perdidos) / len(origen)):>8}")

    # Los dos disfraces del campo que el handoff no trae.
    print(f"\n  CAMPOS DEL CRM  (cobertura y cuánta información traen)")
    muertos, planos, flojos = [], [], []
    for col in cab_d:
        vals = [norm(f.get(col)) for f in deals]
        llenos = [v for v in vals if v]
        cob = len(llenos) / n
        distintos = len(set(llenos))
        marca = "   "
        if cob == 0:
            marca, _ = "🔴 ", muertos.append(col)
        elif distintos == 1 and cob > 0.9:
            marca, _ = "🔴 ", planos.append((col, llenos[0]))
        elif cob < 0.5:
            marca, _ = "⚠️ ", flojos.append((col, cob))
        print(f"    {marca}{col[:26]:<26} {pct(cob):>8}   {distintos:>4} valores distintos")

    print(f"\n{'-' * 76}")
    if muertos:
        print(f"\n  🔴 CAMPOS VACÍOS EN EL 100%: {', '.join(muertos)}")
        print(f"     No son campos, son huecos. El handoff no los trae, y cualquier")
        print(f"     informe o automatismo que dependa de ellos está construido sobre nada.")
    if planos:
        print(f"\n  🔴 CAMPOS CON UN SOLO VALOR")
        for col, v in planos:
            print(f"     · {col} = «{v}» en todos")
        print(f"     Parecen rellenos y no informan de nada. Es un valor por defecto que")
        print(f"     se escribió en todos, no un dato que viajó desde el origen. Este es")
        print(f"     el disfraz peor, porque en un informe de cobertura sale al 100%.")
    if flojos:
        print(f"\n  ⚠️  CAMPOS QUE LLEGAN A MEDIAS")
        for col, cob in flojos:
            print(f"     · {col}: {pct(cob)}")
    if huerfanos:
        print(f"\n  ⚠️  {len(huerfanos)} DEALS HUÉRFANOS")
        for f in huerfanos[:4]:
            print(f"     · {norm(f.get(kd))}")
        print(f"     Están en el CRM y no se sabe de dónde salieron. No es que la")
        print(f"     atribución sea mala: es que no existe para ellos.")
    if not (muertos or planos or flojos or huerfanos):
        print(f"\n  ✅ Todo lo que hay en el CRM se puede seguir hasta su origen, y todos")
        print(f"     los campos traen información de verdad.")

    print(f"\n{'-' * 76}")
    print("  Lo que falta aquí no se arregla enriqueciendo después: se arregla")
    print("  copiándolo en el momento del salto. Después ya no está en ningún sitio.")
    print(f"\n{'=' * 76}\n")
    return 1 if (muertos or planos or huerfanos) else 0


if __name__ == "__main__":
    sys.exit(main())
