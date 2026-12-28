# ARQUITECTURA — books-label

Resumen técnico para quien vaya a modificar el código. El uso operativo está en `docs/CHECKLIST.md`.

## Flujo

```
fase_1/lista_cruda/<lista>.pdf
   │  fase_1/extraer_<proveedor>.py --config fase_1/config/config_<proveedor>.json
   ├─► fase_1/salida/tabla_<proveedor>.xlsx   histórico acumulativo (append por corrida)
   └─► fase_2/precios/<lista>.xlsx            columnas: ID | precio_venta
                       │
fase_2/libros/<catalogo>.pdf ─┤  fase_2/catalogo_base.py --config fase_2/config/<catalogo>.json
                       └─► fase_2/salidas/<catalogo>.pdf
```

Cada script es independiente, se ejecuta desde la raíz del repo y lee todos sus parámetros de un JSON. No hay tests: se valida con corridas reales (métricas por página en Fase 1, semáforo en Fase 2).

**En producción:** Price Shoes y Pakar. **Pendiente:** Cklass (el código de Fase 2 ya reconoce sus IDs, pero no hay extractor de Fase 1 ni se ha validado) y toda la Fase 3.

## Fase 1 — `extraer_price.py`, `extraer_pakar.py`

- Un script por proveedor con la misma forma: `Extractor<X>` lee el PDF con `pdfplumber` y asigna cada palabra a una columna según su coordenada X, calibrada con el encabezado. `Procesador<X>` orquesta y escribe las dos salidas.
- `comun.py` tiene lo que comparten: la lectura por celda (`modelo` en ambos y `marca` en Price Shoes), que usa las líneas de la tabla del PDF, y la escritura acumulativa en xlsx.
- Price Shoes: algunos PDFs usan una codificación propia de los dígitos; se detecta por página y se decodifica con `encoding_offset`.
- Los precios son precio socio × incremento por rango. Price Shoes usa `TABLA_INCREMENTOS` o `TABLA_INCREMENTOS_IMPORTADOS` (`marcar_importados`); Pakar, `TABLA_INCREMENTOS_ESTANDAR` o `TABLA_INCREMENTOS_PREMIUM` (`marcar_premium`). **Las tablas están en el código, no en el JSON.** Detalle en `fase_1/docs/PRECIOS.md`.
- Rutas: `pdf_input` es relativo a `fase_1/`. De `excel_output` solo se usa el nombre del archivo. Las salidas se derivan de `REPO_DIR` (la raíz del repo).
- Si una corrida se interrumpe y se repite, se duplican filas en `tabla_<proveedor>.xlsx`.

## Fase 2 — `catalogo_base.py`

Una clase, `EtiquetadorCatalogo`. El constructor carga el JSON y el Excel en `precios_dict` y verifica Tesseract. `marcar()` es la única entrada pública. Todas las rutas del JSON son relativas a `fase_2/`.

Antes de empezar, `_aplanar_pdf` revisa si el PDF tiene formularios (AcroForm) y, si los tiene, los aplana con Ghostscript en un PDF temporal. Sin ese paso, los colores pueden perderse al fusionar las capas.

Luego, por cada página (o solo las de `paginas_prueba`):
1. Rasterizar con `pdf2image` (`dpi`) y preprocesar con Pillow (`contraste`, `nitidez`, `ocr_grayscale`, `ocr_invertir`).
2. OCR con Tesseract (`psm`). Con `ocr_doble_pasada` se hace una segunda pasada sobre la imagen invertida, para IDs claros sobre fondo oscuro, y `_fusionar_tokens` une ambas.
3. `_reconstruir_tokens` une IDs que Tesseract partió en varios tokens.
4. `_extraer_id_candidato` aplica el patrón del proveedor y `_buscar_id` busca el precio: coincidencia exacta y, si no, ventana deslizante sobre el token. No hay coincidencia aproximada (*fuzzy*).
5. ReportLab dibuja el precio junto al ID en una capa que PyPDF2 fusiona sobre la página original. En la página 1 también se fusiona el logo (`logo_activo`).

Al terminar las páginas, `_insertar_presentaciones` inserta las carátulas (`presentaciones`), se guarda el PDF y `_normalizar_pdf` lo normaliza con Ghostscript (calidad `ebook` por defecto). El script reporta la tasa de etiquetado: 🟢 ≥ 85 %, 🟡 ≥ 65 %, 🔴 menor. Los logs solo van a la consola.

### Dónde vive la lógica de cada proveedor

Todo depende de `id_proveedor` y está en tres métodos: `_build_id_pattern`, `_extraer_id_candidato` y `_reconstruir_tokens`. Además, `_cargar_precios` lee para Cklass las columnas `modelo | precio_venta` en vez de `ID | precio_venta`.

| `id_proveedor` | Formato de ID |
|---|---|
| `PS` | Dígitos, `id_longitud_min`–`id_longitud_max`. Tolera el prefijo `ID`/`1D`. |
| `Pakar` | `NNN-NNN` |
| `Cklass` | `NNN-NN` y variantes (DUO, COMBO, SIX, `P…`, `D…`, PROMO) |
| `Otro` | Alfanumérico, longitud configurable |

Para agregar un proveedor, extiende esos métodos y agrega el proveedor al configurador.

## Al modificar

- Si agregas o renombras una clave del JSON, actualiza también `fase_2/config/configurador.html` (o el panel de Fase 1) y `docs/CHECKLIST.md`: Sonia genera los JSON con esos paneles.
- La máquina de operación no tiene AVX2: nada de PyTorch, EasyOCR ni dependencias similares.

## Dependencias

| Paquete | Para qué |
|---|---|
| `pdfplumber` | Fase 1: leer la lista de precios por coordenadas |
| `pandas`, `openpyxl` | Leer y escribir los Excel |
| `pdf2image` + `poppler-utils` | Fase 2: rasterizar páginas |
| `pytesseract` + `tesseract-ocr`, `tesseract-ocr-spa` | Fase 2: OCR |
| `Pillow` | Fase 2: preprocesado de imagen |
| `PyPDF2` | Fase 2: leer, fusionar y escribir páginas |
| `reportlab` | Fase 2: dibujar precios y logo |
| `ghostscript` | Fase 2: aplanar formularios y normalizar el PDF final |

Los paquetes de Python están en `requirements.txt` (versiones fijas); los del sistema se instalan con `apt` (ver `SETUP.md`).
