#!/usr/bin/env python3
"""
publicar.py — Fase 3 · Boutique Zepeda

Publica un catálogo etiquetado: sube el PDF al repositorio de catálogos
(GitHub Releases) y actualiza su tarjeta en el sitio web.

Uso:
    python3 fase_3/publicar.py <catalogo_final.pdf>
    python3 fase_3/publicar.py <catalogo_final.pdf> --simular

No mueve ni borra PDF, y no hace commit ni push.
Requiere: gh (con sesión iniciada), pdftoppm y cwebp.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / "config" / "config_publicar.json"
LIMITE_BYTES = 2 * 1024 ** 3  # GitHub: cada archivo de un release debe pesar menos de 2 GiB


def salir(mensaje):
    sys.exit(f"❌ {mensaje}")


def correr(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def slug(texto):
    ascii_ = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_.lower()).strip("-")


def preguntar(etiqueta, propuesta=""):
    sufijo = f" [{propuesta}]" if propuesta else ""
    while True:
        try:
            valor = input(f"{etiqueta}{sufijo}: ").strip() or propuesta
        except EOFError:
            salir(f"Falta el dato: {etiqueta}")
        if valor:
            return valor


def confirmar(pregunta):
    try:
        return input(f"{pregunta} [s/N]: ").strip().lower() in ("s", "si", "sí")
    except EOFError:
        return False


# ── Datos del catálogo ───────────────────────────────────────────────────────

def deducir(pdf, cfg):
    """Proveedor (carpeta) y temporada (clave) según la ruta del PDF."""
    partes = pdf.parts[:-1]
    proveedor = next((p for p in partes if p in cfg["proveedores"]), None)
    temporada = None
    if "cat_precios" in partes:
        temporada = next((p for p in partes[partes.index("cat_precios") + 1:]
                          if p in cfg["temporadas"]), None)
    return proveedor, temporada


def proponer_categoria(nombre):
    ruido = re.compile(r"^(precios|pk|pakar|cklass|ps|catalogo|final|(oi|pv)?\d+)$", re.I)
    palabras = [p for p in re.split(r"[_\-\s]+", nombre) if p and not ruido.match(p)]
    return " ".join(palabras).capitalize()


def elegir(titulo, opciones, propuesta):
    """Elige una clave de `opciones` {clave: texto}; acepta clave, texto o número."""
    claves = list(opciones)
    print(f"\n{titulo}:")
    for i, c in enumerate(claves, 1):
        print(f"  {i}. {opciones[c]}")
    while True:
        valor = preguntar("  Número", str(claves.index(propuesta) + 1) if propuesta else "")
        if valor.isdigit() and 1 <= int(valor) <= len(claves):
            return claves[int(valor) - 1]
        if valor in opciones:
            return valor
        print("  Escribe uno de los números de la lista.")


def reunir_datos(args, pdf, cfg, catalogos):
    prov, temp = deducir(pdf, cfg)
    prov, temp = args.proveedor or prov, args.temporada or temp
    if prov and prov not in cfg["proveedores"]:
        salir(f"Proveedor desconocido: {prov}. Opciones: {', '.join(cfg['proveedores'])}")
    if temp and temp not in cfg["temporadas"]:
        salir(f"Temporada desconocida: {temp}. Opciones: {', '.join(cfg['temporadas'])}")
    cat = args.categoria

    if not args.si:
        if not args.proveedor:
            prov = elegir("Proveedor", cfg["proveedores"], prov)
        if not args.temporada:
            temp = elegir("Temporada", {k: v["texto"] for k, v in cfg["temporadas"].items()}, temp)
        if not cat:
            existentes = [c["categoria"] for c in catalogos
                          if c["proveedor"] == cfg["proveedores"][prov]
                          and c["temporada"] == cfg["temporadas"][temp]["texto"]]
            print("\nCategoría (nombre visible en la tarjeta).")
            if existentes:
                print("  Ya están en esa temporada: " + ", ".join(existentes))
                print("  Escribe una igual para reemplazarla, o una nueva para agregarla.")
            cat = preguntar("  Categoría", proponer_categoria(pdf.stem))
    if not (prov and temp and cat):
        salir("Faltan datos: usa --proveedor, --temporada y --categoria.")
    return prov, temp, cat.strip()


# ── GitHub ───────────────────────────────────────────────────────────────────

def revisar_github(repo):
    if not shutil.which("gh"):
        salir("Falta gh. Instálalo con: sudo apt install gh")
    if correr("gh", "auth", "status", "--hostname", "github.com").returncode:
        salir("gh no tiene una sesión válida. Inicia sesión con: gh auth login")
    r = correr("gh", "api", f"repos/{repo}", "--jq", ".permissions.push")
    if r.returncode:
        salir(f"No se pudo consultar {repo}: {r.stderr.strip()}")
    if r.stdout.strip() != "true":
        salir(f"Tu cuenta de GitHub no tiene permiso de escritura en {repo}.")


def subir(pdf, nombre, temporada, repo):
    tag = temporada["etiqueta"]
    if correr("gh", "release", "view", tag, "-R", repo).returncode:
        r = correr("gh", "release", "create", tag, "-R", repo,
                   "--title", temporada["texto"], "--notes", f"Catálogos {temporada['texto']}")
        if r.returncode:
            salir(f"No se pudo crear el release {tag}: {r.stderr.strip()}")
        print(f"📦 Release creado: {tag}")
    with tempfile.TemporaryDirectory() as tmp:
        enlace = Path(tmp) / nombre          # el release toma el nombre del archivo
        enlace.symlink_to(pdf)
        print(f"⬆️  Subiendo {nombre} ({pdf.stat().st_size / 1e6:.0f} MB)...")
        r = subprocess.run(["gh", "release", "upload", tag, str(enlace), "-R", repo, "--clobber"])
    if r.returncode:
        salir("Falló la subida. El sitio no se modificó: vuelve a correr el mismo comando.")


def verificar(url, bytes_):
    error = ""
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
                recibido = int(r.headers.get("Content-Length") or 0)
            if recibido == bytes_:
                return
            error = f"pesa {recibido} bytes y debería pesar {bytes_}"
        except (urllib.error.URLError, TimeoutError) as e:
            error = str(e)
        time.sleep(3)
    salir(f"El enlace no quedó bien ({error}): {url}\n   El sitio no se modificó.")


# ── Sitio ────────────────────────────────────────────────────────────────────

def buscar_sitio(cfg):
    for ruta in cfg["rutas_sitio"]:
        p = Path(ruta).expanduser()
        if (p / "CATALOGOS" / "catalogos.json").is_file():
            return p
    salir("No encuentro el sitio. Revisa rutas_sitio en fase_3/config/config_publicar.json")


def revisar_sitio_al_dia(sitio):
    """El JSON se edita desde dos máquinas: hay que partir de la última versión."""
    if correr("git", "-C", str(sitio), "fetch", "-q").returncode:
        print("⚠️  No se pudo comprobar si el sitio está al día con GitHub.")
        return
    atras = correr("git", "-C", str(sitio), "rev-list", "--count", "HEAD..@{u}").stdout.strip()
    if atras not in ("", "0"):
        salir(f"El sitio tiene cambios en GitHub sin bajar. Corre: git -C {sitio} pull")


def crear_portada(pdf, destino, ancho):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "p1"
        # -cropbox: lo que ve el cliente al abrir el PDF
        r = correr("pdftoppm", "-cropbox", "-f", "1", "-l", "1", "-singlefile",
                   "-scale-to-x", str(ancho * 2), "-scale-to-y", "-1", "-png", str(pdf), str(base))
        png = base.with_suffix(".png")
        if r.returncode or not png.is_file():
            salir(f"No se pudo generar la portada: {r.stderr.strip()}")
        with open(png, "rb") as f:
            f.seek(16)
            w, h = int.from_bytes(f.read(4), "big"), int.from_bytes(f.read(4), "big")
        # Portada y contraportada en una sola página: la portada es la mitad derecha
        recorte = ["-crop", str(w // 2), "0", str(w - w // 2), str(h)] if w > h else []
        destino.parent.mkdir(parents=True, exist_ok=True)
        r = correr("cwebp", "-quiet", "-q", "82", *recorte, "-resize", str(ancho), "0",
                   str(png), "-o", str(destino))
        if r.returncode:
            salir(f"No se pudo guardar la portada: {r.stderr.strip()}")


def guardar_json(ruta, datos):
    tmp = ruta.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)


# ── Principal ────────────────────────────────────────────────────────────────

def main():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    ap = argparse.ArgumentParser(description="Publica un catálogo etiquetado en el sitio web.")
    ap.add_argument("pdf", help="PDF final, ya etiquetado")
    ap.add_argument("--proveedor", help=" | ".join(cfg["proveedores"]))
    ap.add_argument("--temporada", help=" | ".join(cfg["temporadas"]))
    ap.add_argument("--categoria", help="nombre visible en la tarjeta")
    ap.add_argument("--portada", action="store_true", help="vuelve a generar la portada desde la página 1")
    ap.add_argument("--si", action="store_true", help="no pregunta nada (requiere los datos completos)")
    ap.add_argument("--simular", action="store_true", help="muestra lo que haría, sin subir ni escribir")
    args = ap.parse_args()

    pdf = Path(args.pdf).expanduser().resolve()
    if not pdf.is_file():
        salir(f"No existe el archivo: {pdf}")
    with open(pdf, "rb") as f:
        if b"%PDF" not in f.read(1024):
            salir(f"No es un PDF: {pdf.name}")
    peso = pdf.stat().st_size
    if peso >= LIMITE_BYTES:
        salir("El PDF pesa 2 GiB o más; GitHub no lo acepta.")

    # En salidas/ también hay pruebas; un original no lleva nuestros precios
    if "cat_precios" not in pdf.parts:
        print("⚠️  Este PDF no está en cat_precios/: puede ser una prueba o un original sin precios.")
        if not args.simular and (args.si or not confirmar("   ¿Es la versión final?")):
            salir("No se publicó nada.")

    sitio = buscar_sitio(cfg)
    ruta_json = sitio / "CATALOGOS" / "catalogos.json"
    if not args.simular:
        revisar_github(cfg["repositorio"])
        revisar_sitio_al_dia(sitio)
    datos = json.loads(ruta_json.read_text(encoding="utf-8"))

    prov, temp, cat = reunir_datos(args, pdf, cfg, datos["catalogos"])
    proveedor, temporada = cfg["proveedores"][prov], cfg["temporadas"][temp]
    nombre = f"{slug(proveedor)}-{slug(cat)}.pdf"
    descargas = f"https://github.com/{cfg['repositorio']}/releases/download/"
    ruta_pdf = f"{temporada['etiqueta']}/{nombre}"

    # La misma categoría puede existir en varias temporadas: cada una es otra tarjeta
    actual = next((c for c in datos["catalogos"]
                   if c["proveedor"] == proveedor and slug(c["categoria"]) == slug(cat)
                   and c["temporada"] == temporada["texto"]), None)
    otras = [c for c in datos["catalogos"] if c is not actual]
    if any(c["pdf"] == ruta_pdf for c in otras):  # dos subcategorías comparten release
        nombre = f"{slug(proveedor)}-{slug(cat)}-{slug(temporada['texto'])}.pdf"
        ruta_pdf = f"{temporada['etiqueta']}/{nombre}"
    portada = actual["portada"] if actual else f"/CATALOGOS/PORTADAS/{prov}/{slug(cat)}.webp"
    if any(c["portada"] == portada for c in otras):
        portada = f"/CATALOGOS/PORTADAS/{prov}/{slug(cat)}-{slug(temporada['texto'])}.webp"
    archivo_portada = sitio / portada.lstrip("/")
    generar = args.portada or not archivo_portada.is_file()

    print(f"""
  Archivo    {pdf.name} ({peso / 1e6:.0f} MB)
  Proveedor  {proveedor}
  Categoría  {cat}
  Temporada  {temporada['texto']}
  Tarjeta    {'se actualiza' if actual else 'nueva'}
  Portada    {'se genera desde la página 1' if generar else 'se conserva la actual'}
  Enlace     {descargas}{ruta_pdf}
""")
    if args.simular:
        print("🔎 Simulación: no se subió ni se escribió nada.")
        return
    if not args.si and not confirmar("¿Publicar?"):
        salir("No se publicó nada.")

    subir(pdf, nombre, temporada, cfg["repositorio"])
    verificar(descargas + ruta_pdf, peso)
    print("🔗 Enlace comprobado.")

    if generar:
        crear_portada(pdf, archivo_portada, cfg["ancho_portada"])
        print(f"🖼️  Portada: {archivo_portada}")

    nueva = {"proveedor": proveedor, "categoria": cat, "temporada": temporada["texto"],
             "portada": portada, "pdf": ruta_pdf}
    if actual:
        actual.update(nueva)
    else:
        datos["catalogos"].append(nueva)
    datos["descargas"] = descargas
    guardar_json(ruta_json, datos)

    print(f"""✅ Catálogo subido y tarjeta actualizada.
   Falta publicar el sitio (puedes juntar varios catálogos en un solo commit):
     git -C {sitio} add CATALOGOS
     git -C {sitio} commit -m "Catálogos: {proveedor} {cat}"
     git -C {sitio} push
   Enlace para WhatsApp: {cfg['url_sitio']}""")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        salir("Cancelado.")
