# -*- coding: utf-8 -*-
"""
comun.py — Piezas compartidas por los extractores de la Fase 1
Boutique Zepeda · books-label

    LectorCeldas        Lee el texto de una celda del PDF a partir de las
                        líneas de la tabla.
    abrir_o_crear_xlsx  Escritura acumulativa en fase_1/salida/
    abrir_pestaña       tabla_<proveedor>.xlsx.
    estilizar_encabezado

Por qué leer por celda
─────────────────────────────────────────────────────────────────
`extract_words` de pdfplumber parte algunos textos letra por letra
("LO V E TO") y, si se asignan a su columna por cercanía al encabezado,
los fragmentos lejanos se pierden. Eso no afecta a los campos cortos (id,
pág., clave), pero sí a `marca` y `modelo`.

La lista del proveedor es una tabla con líneas: al ubicar la celda que
contiene un punto (x de la columna, y del renglón) se toman todos sus
caracteres, sin importar cuántas líneas de texto tenga ni cómo estén
fragmentadas.
"""

import os
import re

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

# Holgura (px) al comparar coordenadas con las líneas de la tabla.
_HOLGURA = 0.5
# Distancia vertical (px) para buscar las líneas del renglón vecino.
_ALCANCE_VECINO = 12
# Hueco horizontal (px) a partir del cual dos caracteres seguidos de una
# misma línea son palabras distintas (algunos PDFs no traen el espacio).
_HUECO_ESPACIO = 1.5
# Margen interior (px) que el proveedor deja a cada lado de la celda.
_MARGEN_CELDA = 2.5
# Sobrante de una marca cortada: 1 a 3 letras ("CATERPILLA" + "R").
_RESTO_MARCA = re.compile(r"[^\W\d_]{1,3}")


# ─────────────────────────────────────────────
#  Lectura por celda
# ─────────────────────────────────────────────

class LectorCeldas:
    """Lee celdas de una página de pdfplumber usando las líneas de la tabla."""

    def __init__(self, page, decodificar=None):
        """`decodificar` se aplica a cada carácter (codificación propia de
        algunos PDFs de Price Shoes)."""
        # Solo las coordenadas que se consultan, sin repetir: cada celda
        # comparte sus líneas con las vecinas.
        self._verticales   = {(e["x0"], e["top"], e["bottom"])
                              for e in page.edges if e["orientation"] == "v"}
        self._horizontales = {(e["top"], e["x0"], e["x1"])
                              for e in page.edges if e["orientation"] == "h"}
        self._chars        = [((c["x0"] + c["x1"]) / 2, (c["top"] + c["bottom"]) / 2, c)
                              for c in page.chars]
        self._decodificar  = decodificar

    def _limites(self, x: float, y: float) -> tuple | None:
        """(izq, der, sup, inf) de la celda que contiene el punto, o None
        si la página no trae líneas ahí. `y` es el centro del renglón."""
        # Pakar solo dibuja el recuadro en las filas sombreadas (una sí y
        # una no). Si el renglón no tiene líneas propias, se usan las del
        # vecino: las columnas son las mismas.
        for alcance in (_HOLGURA, _ALCANCE_VECINO):
            xs  = [x0 for x0, top, bottom in self._verticales
                   if top - alcance <= y <= bottom + alcance]
            izq = max((v for v in xs if v <= x), default=None)
            der = min((v for v in xs if v > x), default=None)
            if izq is not None and der is not None:
                break
        else:
            return None

        ys  = [top for top, x0, x1 in self._horizontales
               if x0 - _HOLGURA <= x <= x1 + _HOLGURA]
        sup = max((v for v in ys if v <= y), default=None)
        inf = min((v for v in ys if v > y), default=None)
        if sup is None and inf is None:
            return None
        # Un renglón sin línea de cierre (p. ej. el último de la tabla) no
        # tiene límite de ese lado, o lo encuentra lejos, ya fuera de la
        # tabla. Como `y` es el centro, se toma la misma altura del otro lado.
        arriba = y - sup if sup is not None else float("inf")
        abajo  = inf - y if inf is not None else float("inf")
        if abajo > 2 * arriba:
            inf = y + arriba
        elif arriba > 2 * abajo:
            sup = y - abajo
        return izq, der, sup, inf

    def _lineas(self, limites: tuple) -> list:
        """Líneas de texto de la celda: [(texto, ancho, ancho_1er_caracter)]."""
        izq, der, sup, inf = limites
        por_linea = {}
        for cx, cy, c in self._chars:
            if izq <= cx <= der and sup <= cy <= inf:
                por_linea.setdefault(round(c["top"]), []).append(c)

        lineas = []
        for top in sorted(por_linea):
            chars = sorted(por_linea[top], key=lambda c: c["x0"])
            visibles = [c for c in chars if c["text"].strip()]
            if not visibles:
                continue
            texto, previo = "", None
            for c in chars:
                if previo is not None and c["x0"] - previo["x1"] > _HUECO_ESPACIO:
                    texto += " "
                texto += self._decodificar(c["text"]) if self._decodificar else c["text"]
                previo = c
            texto = re.sub(r"\s+", " ", texto).strip()
            ancho = visibles[-1]["x1"] - visibles[0]["x0"]
            lineas.append((texto, ancho, visibles[0]["x1"] - visibles[0]["x0"]))
        return lineas

    def modelo(self, x: float, y: float) -> str | None:
        """Código de modelo, sin el punto final que agrega Price Shoes."""
        limites = self._limites(x, y)
        if limites is None:
            return None
        return _unir_lineas(self._lineas(limites), limites[1] - limites[0]).rstrip(".")

    def marca(self, x: float, y: float) -> str | None:
        """Nombre de marca."""
        limites = self._limites(x, y)
        if limites is None:
            return None
        return _unir_lineas(self._lineas(limites), limites[1] - limites[0], _RESTO_MARCA)


def _unir_lineas(lineas: list, ancho_celda: float, resto=None) -> str:
    """
    Une las líneas de una celda con espacio, salvo donde el proveedor cortó
    una palabra:

        "KG-" + "BYH2423277"      → "KG-BYH2423277"   (corte en el guion)
        "VN0009QC6B" + "T"        → "VN0009QC6BT"     (no cabía otra letra)
        "396353" + "03"           → "396353 03"       (sí cabía: es un espacio)

    `resto` limita qué puede ser el sobrante de una palabra cortada. Sirve
    para las marcas, donde una palabra completa también puede llenar la línea
    ("NIGHTMARE" + "BEFORE").
    """
    ancho_util = ancho_celda - 2 * _MARGEN_CELDA
    resultado, texto_ant, ancho_ant = "", None, 0
    for texto, ancho, ancho_inicial in lineas:
        if texto_ant is not None:
            sin_lugar = (" " not in texto_ant
                         and ancho_ant + ancho_inicial > ancho_util
                         and (resto is None or resto.fullmatch(texto)))
            if not (sin_lugar or texto_ant.endswith("-") or texto.startswith("-")):
                resultado += " "
        resultado += texto
        texto_ant, ancho_ant = texto, ancho
    return resultado


# ─────────────────────────────────────────────
#  Escritura acumulativa en xlsx
# ─────────────────────────────────────────────

def abrir_o_crear_xlsx(path: str):
    if os.path.isfile(path):
        return load_workbook(path)
    wb = Workbook()
    wb.remove(wb.active)
    return wb


def abrir_pestaña(wb, nombre: str, columnas: list):
    """Devuelve la hoja con `columnas` como encabezado; la crea si no existe.

    Si la hoja trae un encabezado anterior, reacomoda sus filas por nombre
    de columna para que los registros nuevos no queden corridos. Las
    columnas nuevas quedan vacías en las filas viejas, y las que ya no son
    parte del formato se conservan al final.
    """
    if nombre not in wb.sheetnames:
        ws = wb.create_sheet(title=nombre)
        ws.append(columnas)
        return ws

    ws = wb[nombre]
    actuales = [c.value for c in ws[1]]
    if actuales[:len(columnas)] == columnas:
        return ws

    filas = [dict(zip(actuales, fila)) for fila in ws.iter_rows(min_row=2, values_only=True)]
    destino = columnas + [c for c in actuales if c and c not in columnas]
    ws.delete_rows(1, ws.max_row)
    ws.append(destino)
    for fila in filas:
        ws.append([fila.get(c) for c in destino])
    return ws


def estilizar_encabezado(ws):
    for cell in ws[1]:
        cell.fill      = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        cell.font      = Font(name="Calibri", color="FFFFFF", bold=False)
        cell.alignment = Alignment(horizontal="center")
    ws.freeze_panes = "A2"
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(horizontal="right")
