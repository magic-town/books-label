#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
extraer_pakar.py — Extractor de lista de precios: Pakar
Boutique Zepeda · books-label · Fase 1

Soporta catálogos Estándar y Premium mediante el flag `marcar_premium`
del JSON de configuración.

Cómo se calculan los precios
─────────────────────────────────────────────────────────────────
    precio_socio        sale de la columna CLAVE: "C104P9" → 1049
    contado_completo    = round10(precio_socio * (1 + %contado_completo))
    contado_al_recibir  = round10(precio_socio * (1 + %contado_al_recibir))
    precio_en_pagos     = round10(precio_socio * (1 + %precio_en_pagos))

    Los porcentajes salen del rango que contiene a precio_socio en
    TABLA_INCREMENTOS_ESTANDAR o TABLA_INCREMENTOS_PREMIUM (más abajo).
    Es el mismo mecanismo de Price Shoes; ver fase_1/docs/PRECIOS.md.

    precio_socio es privado: se usa como base de cálculo y no se escribe
    en ninguna salida.

Lectura del PDF
─────────────────────────────────────────────────────────────────
    El encabezado (PÁG., CÓDIGO, MARCA, TALLA, CLAVE) calibra en qué
    coordenada X cae cada columna, y cada palabra se asigna a la más
    cercana. `modelo` se lee por celda (ver fase_1/comun.py).

    Parámetros del JSON:
        tolerancia_x     separación máxima (px) entre letras de una palabra
        tol_col          distancia máxima (px) entre palabra y columna
        tol_row          desfase vertical máximo (px) dentro de una fila
        encoding_offset  solo si el PDF trae codificación propia; 0 = no

─────────────────────────────────────────────────────────────────
Uso:
    python3 fase_1/extraer_pakar.py --config fase_1/config/config_pakar.json

Salidas:
    fase_1/salida/tabla_pakar.xlsx   (acumulativa, pestaña por proveedor)
        id | catalogo | temp | pag | marca | talla | modelo |
        contado_completo | contado_al_recibir | precio_en_pagos | fecha

    fase_2/precios/<excel_output>.xlsx
        ID | precio_venta   (mismo valor que precio_en_pagos)

Dependencias:
    pdfplumber, pandas, openpyxl
─────────────────────────────────────────────────────────────────
"""

import argparse
import json
import logging
import math
import os
import re
import sys
from collections import namedtuple
from datetime import datetime

import pandas as pd
import pdfplumber
from openpyxl import Workbook

from comun import LectorCeldas, abrir_o_crear_xlsx, abrir_pestaña, estilizar_encabezado

# ─────────────────────────────────────────────
#  Rutas fijas
# ─────────────────────────────────────────────

REPO_DIR          = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FASE2_PRECIOS_DIR = os.path.join(REPO_DIR, "fase_2", "precios")
SALIDA_PAKAR_PATH = os.path.join(REPO_DIR, "fase_1", "salida", "tabla_pakar.xlsx")

COLUMNAS_STD = [
    "id", "catalogo", "temp", "pag", "marca", "talla", "modelo",
    "contado_completo", "contado_al_recibir", "precio_en_pagos",
    "fecha",
]


# ─────────────────────────────────────────────
#  Tablas de incrementos (sobre precio_socio)
# ─────────────────────────────────────────────
#
# Aquí se ajustan los precios de Pakar, a mano. 0.40 = 40 % sobre
# precio_socio.
#
# Si cambias una tabla, hay que repetir el cambio en las calculadoras
# locales de las dos máquinas (ver fase_1/docs/PRECIOS.md).

RangoIncremento = namedtuple(
    "RangoIncremento",
    ["desde", "hasta", "pct_contado_completo", "pct_contado_al_recibir", "pct_precio_en_pagos"],
)

# Catálogo Estándar (default, marcar_premium=false)
TABLA_INCREMENTOS_ESTANDAR = [
    RangoIncremento(0,    199,  0.40, 0.48, 0.65),
    RangoIncremento(200,  399,  0.40, 0.48, 0.65),
    RangoIncremento(400,  599,  0.40, 0.48, 0.65),
    RangoIncremento(600,  799,  0.40, 0.48, 0.68),
    RangoIncremento(800,  999,  0.40, 0.48, 0.68),
    RangoIncremento(1000, 1199, 0.40, 0.48, 0.68),
    RangoIncremento(1200, 1399, 0.40, 0.50, 0.69),
    RangoIncremento(1400, 1599, 0.40, 0.50, 0.69),
    RangoIncremento(1600, 1799, 0.40, 0.50, 0.68),
    RangoIncremento(1800, 1999, 0.40, 0.50, 0.67),
    RangoIncremento(2000, 2999, 0.40, 0.50, 0.65),
    RangoIncremento(3000, 6500, 0.40, 0.50, 0.67),
]

# Catálogo Premium (marcar_premium=true)
TABLA_INCREMENTOS_PREMIUM = [
    RangoIncremento(0,    199,  0.43, 0.49, 0.65),
    RangoIncremento(200,  399,  0.44, 0.50, 0.68),
    RangoIncremento(400,  599,  0.44, 0.50, 0.68),
    RangoIncremento(600,  799,  0.44, 0.50, 0.72),
    RangoIncremento(800,  999,  0.44, 0.50, 0.72),
    RangoIncremento(1000, 1199, 0.44, 0.50, 0.72),
    RangoIncremento(1200, 1399, 0.44, 0.50, 0.70),
    RangoIncremento(1400, 1599, 0.44, 0.50, 0.70),
    RangoIncremento(1600, 1799, 0.44, 0.50, 0.70),
    RangoIncremento(1800, 1999, 0.44, 0.50, 0.68),
    RangoIncremento(2000, 2999, 0.44, 0.50, 0.66),
    RangoIncremento(3000, 6500, 0.44, 0.50, 0.67),
]


def _seleccionar_tabla_incrementos(config: dict) -> list:
    """Elige la tabla de incrementos según config['marcar_premium']."""
    if config.get("marcar_premium", False):
        return TABLA_INCREMENTOS_PREMIUM
    return TABLA_INCREMENTOS_ESTANDAR


# ─────────────────────────────────────────────
#  Cálculo de precios
# ─────────────────────────────────────────────

_RE_CLAVE = re.compile(r"C(\d+)P(\d+)")


def _extraer_precio_socio(clave: str) -> int | None:
    """
    Une los dígitos de CLAVE (formato C<n>P<n>) en un entero:

        "C104P9" → 1049
        "C47P5"  → 475

    Devuelve None si no trae ese formato (p. ej. "CANCELADO" o vacío).
    """
    m = _RE_CLAVE.search(clave or "")
    return int(m.group(1) + m.group(2)) if m else None


def _redondear_decena(valor: float) -> int:
    """Decena más cercana: unidad < 5 baja, unidad >= 5 sube (143 → 140, 165 → 170).

    El round() previo quita el error de punto flotante: 175 * 1.40 da
    244.99999999999997 y sin él bajaría a 240 en vez de subir a 250.
    """
    return math.floor(round(valor, 6) / 10 + 0.5) * 10


def _calcular_precios(precio_socio: int, tabla: list) -> tuple:
    """(contado_completo, contado_al_recibir, precio_en_pagos) según el
    rango de `tabla` que contiene a precio_socio, o (None, None, None) si
    ningún rango lo contiene."""
    for rango in tabla:
        if rango.desde <= precio_socio <= rango.hasta:
            return (
                _redondear_decena(precio_socio * (1 + rango.pct_contado_completo)),
                _redondear_decena(precio_socio * (1 + rango.pct_contado_al_recibir)),
                _redondear_decena(precio_socio * (1 + rango.pct_precio_en_pagos)),
            )
    return None, None, None


# ─────────────────────────────────────────────
#  Argumentos y logger
# ─────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        description="Extractor de lista de precios Pakar — Boutique Zepeda"
    )
    parser.add_argument("--config", required=True, help="Ruta al archivo JSON de configuración")
    return parser.parse_args()


def setup_logger() -> logging.Logger:
    logger = logging.getLogger("extraer_pakar")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    logger.addHandler(ch)
    return logger


# ─────────────────────────────────────────────
#  Decodificador (encoding opcional)
# ─────────────────────────────────────────────

def _decodificar(txt: str, offset: int) -> str:
    resultado = []
    i = 0
    while i < len(txt):
        m = re.match(r'\(cid:(\d+)\)', txt[i:])
        if m:
            n = int(m.group(1))
            if 19 <= n <= 28:
                resultado.append(str(n - 19))
            i += len(m.group(0))
        else:
            c = txt[i]
            o = ord(c)
            if offset != 0 and 32 <= o <= 126:
                n2 = o + offset
                resultado.append(chr(n2) if 32 <= n2 <= 126 else c)
            else:
                resultado.append(c)
            i += 1
    return ''.join(resultado)


# ─────────────────────────────────────────────
#  Estadísticas por página
# ─────────────────────────────────────────────

def _log_estadisticas_pagina(
    logger: logging.Logger,
    config: dict,
    registros_por_pagina: list[tuple[int, int]],
):
    """Log de media, desviación estándar y alertas por página."""
    if not registros_por_pagina:
        return
    conteos    = [c for _, c in registros_por_pagina]
    promedio   = sum(conteos) / len(conteos)
    desviacion = (sum((c - promedio) ** 2 for c in conteos) / len(conteos)) ** 0.5
    x          = config.get("desviacion_alerta", 2)
    alertas    = [(pag, cnt) for pag, cnt in registros_por_pagina
                  if abs(cnt - promedio) > desviacion * x]
    logger.info("═" * 45)
    logger.info(f"📊 Promedio por página: {promedio:.1f}  σ={desviacion:.1f}")
    if alertas:
        detalle = ", ".join(f"Pág {pag} ({cnt} filas)" for pag, cnt in alertas)
        logger.warning(f"  ⚠️  Páginas fuera del rango: {detalle}")
    else:
        logger.info("  ✔ Todas las páginas dentro del rango esperado")


# ─────────────────────────────────────────────
#  Extractor Pakar
# ─────────────────────────────────────────────

def _contiene_intercalado(texto: str, label: str) -> bool:
    """True si las letras de `label` aparecen en orden dentro de `texto`.
    En las listas Premium el encabezado MODELO viene encimado con LÍNEA y
    se lee "LÍNMEAODELO"."""
    letras = iter(texto)
    return all(c in letras for c in label)


class ExtractorPakar:
    """Pakar: texto limpio, extracción tabular por coordenadas X."""

    _RE_ID = re.compile(r"\d{3}-\d{3}")
    CAMPOS = ["pag", "id", "marca", "talla", "modelo", "precio_socio"]

    def __init__(self, config: dict, logger: logging.Logger):
        self.config  = config
        self.logger  = logger
        self.tol_x   = config.get("tolerancia_x", 20.0)
        self.tol_col = config.get("tol_col", 0)
        # El "top" de una columna puede quedar décimas de px abajo del resto
        # de su fila (CLAVE usa otra fuente); ver _agrupar_filas.
        self.tol_row = config.get("tol_row", 1.0)
        self.offset  = config.get("encoding_offset", 0)

        self.col_pag    = config.get("col_pag",    "PÁG.")
        self.col_modelo = config.get("col_modelo", "MODELO")
        # Columnas que se arman asignando palabras por cercanía en X.
        self.col_labels = {
            self.col_pag:                     "pag",
            config.get("col_id",    "CÓDIGO"): "id",
            config.get("col_marca", "MARCA"):  "marca",
            config.get("col_talla", "TALLA"):  "talla",
            config.get("col_clave", "CLAVE"):  "clave",
        }

    def extraer(self, pdf_path: str) -> pd.DataFrame:
        registros            = []
        registros_por_pagina = []
        col_x, x_modelo      = None, None
        self.cancelados      = 0
        self.sin_clave       = 0

        with pdfplumber.open(pdf_path) as pdf:
            self.logger.info(f"📄 Total páginas: {len(pdf.pages)}")
            self.logger.info("═" * 45)

            for i, page in enumerate(pdf.pages, 1):
                words = page.extract_words(x_tolerance=self.tol_x, y_tolerance=5, keep_blank_chars=False)
                if self.offset:
                    words = [{**w, "text": _decodificar(w["text"], self.offset)} for w in words]

                lector = LectorCeldas(
                    page, (lambda t: _decodificar(t, self.offset)) if self.offset else None)
                antes = len(registros)
                for encabezado, cuerpo in self._separar_tablas(words):
                    # Lo que está antes del primer encabezado de la página es
                    # continuación de la tabla anterior: usa sus columnas.
                    if encabezado:
                        col_x    = self._mapear_columnas(encabezado)
                        x_modelo = self._ubicar_modelo(encabezado)
                    # Sin CLAVE no es una tabla de precios (p. ej. los avisos de
                    # modelos cancelados o que cambian de marca).
                    if col_x and "clave" in col_x:
                        registros += self._leer_productos(cuerpo, col_x, x_modelo, lector)

                validos = len(registros) - antes
                registros_por_pagina.append((i, validos))
                self.logger.info(f"  Página {i}: {validos} registros")

        _log_estadisticas_pagina(self.logger, self.config, registros_por_pagina)
        if self.cancelados:
            self.logger.info(f"  Productos cancelados por el proveedor: {self.cancelados} (omitidos)")
        if self.sin_clave:
            self.logger.warning(f"  ⚠️  {self.sin_clave} producto(s) sin CLAVE legible — omitidos, revisar la lista")

        return pd.DataFrame(registros, columns=self.CAMPOS)

    def _leer_productos(self, cuerpo: list, col_x: dict, x_modelo: float | None,
                        lector: LectorCeldas) -> list:
        """Productos de una tabla; omite los que no traen un precio en CLAVE."""
        productos = []
        for y, fila in self._agrupar_filas(cuerpo, col_x):
            precio_socio = _extraer_precio_socio(fila.get("clave"))
            if not fila.get("id"):
                continue
            if precio_socio is None:
                # Los pies de página también caen aquí; solo se cuentan los
                # que sí son un producto.
                if self._RE_ID.fullmatch(fila["id"]):
                    if "cancelado" in fila:
                        self.cancelados += 1
                    else:
                        self.sin_clave += 1
                continue
            modelo = lector.modelo(x_modelo, y) if x_modelo is not None else None
            productos.append({
                "pag":          fila.get("pag", ""),
                "id":           fila["id"],
                "marca":        fila.get("marca", ""),
                "talla":        fila.get("talla", ""),
                "modelo":       modelo or "",
                "precio_socio": precio_socio,
            })
        return productos

    def _separar_tablas(self, words: list) -> list:
        """
        Divide la página en tablas: [(palabras del encabezado, palabras del
        cuerpo)]. Una página puede traer varias, cada una con sus propias
        posiciones de columna (p. ej. "Última actualización de nuestros
        proveedores"). El primer elemento es lo que está arriba del primer
        encabezado y lleva el encabezado vacío.
        """
        inicios = sorted(w["top"] for w in words if self.col_pag in w["text"])
        cortes  = [0] + inicios + [float("inf")]
        tablas  = []
        for inicio, fin in zip(cortes, cortes[1:]):
            tabla = [w for w in words if inicio - 5 <= w["top"] < fin - 5]
            if inicio == 0:
                tablas.append(([], tabla))
            else:
                tablas.append(([w for w in tabla if w["top"] <= inicio + 5],
                               [w for w in tabla if w["top"] > inicio + 5]))
        return tablas

    def _mapear_columnas(self, encabezado: list) -> dict:
        """Coordenada X de cada columna, según las palabras del encabezado."""
        col_x = {}
        for w in sorted(encabezado, key=lambda w: w["x0"]):
            for label, campo in self.col_labels.items():
                if campo not in col_x and label in w["text"]:
                    col_x[campo] = w["x0"]
                    break
        return col_x

    def _ubicar_modelo(self, encabezado: list) -> float | None:
        """Coordenada X del encabezado MODELO, aunque venga encimado."""
        for coincide in (str.__contains__, _contiene_intercalado):
            for w in encabezado:
                if coincide(w["text"], self.col_modelo):
                    return w["x0"]
        return None

    def _agrupar_filas(self, words: list, col_x: dict) -> list:
        """
        Agrupa las palabras en filas y devuelve [(y, {campo: texto})]. Las
        filas de productos cancelados llevan además la marca "cancelado".

        Una fila se arma por cercanía vertical y no por round(top): si el
        "top" cae cerca de .5 (157.28 vs 157.58), redondear mandaría CLAVE a
        una fila aparte y el producto perdería su precio. Se agrupa mientras
        la diferencia con la primera palabra de la fila sea <= tol_row; el
        espacio real entre filas es de unos 11 px.
        """
        grupos = []
        for w in sorted((w for w in words if w["text"].strip()), key=lambda w: w["top"]):
            if grupos and w["top"] - grupos[-1][0]["top"] <= self.tol_row:
                grupos[-1].append(w)
            else:
                grupos.append([w])

        filas = []
        for grupo in grupos:
            fila, y = {}, None
            for w in grupo:
                if "CANCELADO" in w["text"]:
                    fila["cancelado"] = True
                campo = min(col_x, key=lambda c: abs(w["x0"] - col_x[c]))
                if self.tol_col > 0 and abs(w["x0"] - col_x[campo]) > self.tol_col:
                    continue
                if campo == "id":
                    y = (w["top"] + w["bottom"]) / 2
                fila[campo] = f"{fila[campo]} {w['text'].strip()}" if campo in fila else w["text"].strip()
            filas.append((y, fila))
        return filas


# ─────────────────────────────────────────────
#  Procesador principal
# ─────────────────────────────────────────────

class ProcesadorPakar:

    def __init__(self, config: dict, base_dir: str):
        self.logger    = setup_logger()
        self.config    = config
        self.proveedor = config.get("proveedor", "Pakar").strip()
        self.pdf_path  = os.path.join(base_dir, config.get("pdf_input", ""))
        self.tabla     = _seleccionar_tabla_incrementos(config)

        self.logger.info("═" * 45)
        self.logger.info(f"🏭 Proveedor:       {self.proveedor}")
        self.logger.info(f"📄 PDF de entrada:  {self.pdf_path}")
        self.logger.info(f"🛢️  Salida:          {SALIDA_PAKAR_PATH}")
        self.logger.info(f"📅 Temporada:       {config.get('temporada', '')}")
        self.logger.info(
            f"💲 Tabla incrementos: {'PREMIUM' if config.get('marcar_premium', False) else 'ESTÁNDAR'}"
        )

    def ejecutar(self):
        if not os.path.isfile(self.pdf_path):
            self.logger.error(f"❌ PDF no encontrado: {self.pdf_path}")
            raise FileNotFoundError(self.pdf_path)

        self.logger.info("🚀 Iniciando extracción...")
        df = ExtractorPakar(self.config, self.logger).extraer(self.pdf_path)

        if df.empty:
            self.logger.warning("⚠️  No se extrajeron registros.")
            self.logger.error("🔴 EXTRACCIÓN FALLIDA")
            return

        df[["contado_completo", "contado_al_recibir", "precio_en_pagos"]] = pd.DataFrame(
            [_calcular_precios(ps, self.tabla) for ps in df["precio_socio"]],
            index=df.index, dtype=object,
        )

        # ── Estadísticas generales ────────────────────────────────────
        n            = len(df)
        u            = df["id"].nunique()
        sin_modelo   = int((df["modelo"] == "").sum())
        fuera_tabla  = int(df["precio_en_pagos"].isna().sum())

        self.logger.info("═" * 45)
        self.logger.info(f"   Registros extraídos  : {n}")
        self.logger.info(f"   IDs únicos           : {u}  {'(hay IDs repetidos)' if u < n else '(sin duplicados)'}")
        self.logger.info(f"   Rango precio socio   : ${df['precio_socio'].min()} – ${df['precio_socio'].max()}")
        if sin_modelo:
            self.logger.warning(f"   ⚠ {sin_modelo} registro(s) sin modelo")
        if fuera_tabla:
            self.logger.warning(f"   ⚠ {fuera_tabla} registro(s) fuera de los rangos de la tabla — quedan sin precio")
        self.logger.info("═" * 45)

        self._escribir_tabla(df)
        self._escribir_fase2(df)

        self.logger.info(f"[STAT] proveedor={self.proveedor}")
        self.logger.info(f"[STAT] registros={n}")

    def _escribir_tabla(self, df: pd.DataFrame):
        """fase_1/salida/tabla_pakar.xlsx — acumulativa, pestaña por proveedor."""
        os.makedirs(os.path.dirname(SALIDA_PAKAR_PATH), exist_ok=True)
        catalogo  = self.config.get("catalogo", "")
        temporada = self.config.get("temporada", "")
        fecha     = datetime.now().strftime("%Y-%m-%d")

        wb = abrir_o_crear_xlsx(SALIDA_PAKAR_PATH)
        ws = abrir_pestaña(wb, self.proveedor, COLUMNAS_STD)
        for r in df.itertuples(index=False):
            ws.append([
                r.id, catalogo, temporada, r.pag, r.marca, r.talla, r.modelo,
                r.contado_completo, r.contado_al_recibir, r.precio_en_pagos,
                fecha,
            ])
        estilizar_encabezado(ws)
        wb.save(SALIDA_PAKAR_PATH)
        self.logger.info(f"✅ {len(df)} registros → '{self.proveedor}' en {SALIDA_PAKAR_PATH}")

    def _escribir_fase2(self, df: pd.DataFrame):
        """fase_2/precios/<excel_output>.xlsx — la lista que consume la Fase 2."""
        os.makedirs(FASE2_PRECIOS_DIR, exist_ok=True)
        nombre = os.path.splitext(os.path.basename(self.config.get("excel_output", "salida.xlsx")))[0]
        path   = os.path.join(FASE2_PRECIOS_DIR, f"{nombre}.xlsx")

        wb = Workbook()
        ws = wb.active
        ws.title = "Precios"
        ws.append(["ID", "precio_venta"])
        for r in df.itertuples(index=False):
            ws.append([r.id, r.precio_en_pagos])
        wb.save(path)
        self.logger.info(f"✅ Excel (fase 2) generado: {path}")


# ─────────────────────────────────────────────
#  Punto de entrada
# ─────────────────────────────────────────────

if __name__ == "__main__":
    args        = parse_args()
    config_path = os.path.abspath(args.config)

    if not os.path.isfile(config_path):
        print(f"❌ Archivo de configuración no encontrado: {config_path}")
        sys.exit(1)

    with open(config_path, encoding="utf-8") as f:
        config = json.load(f)

    try:
        ProcesadorPakar(config, os.path.dirname(os.path.abspath(__file__))).ejecutar()
    except Exception as e:
        logging.getLogger("extraer_pakar").error(f"🔥 Error crítico: {e}", exc_info=True)
        sys.exit(1)
