# books-label

**Etiquetado automático de catálogos de proveedores — Boutique Zepeda**

<div align="center">
  <img src="./imagenes/asset_repo/cover_fases.webp"
       alt="Boutique Zepeda — Taller de Etiquetado"
       width="85%"/>
</div>

---

## ¿Qué hace?

La boutique revende productos de proveedores que publican sus catálogos en PDF sin nuestros precios. `books-label` toma la lista de precios del proveedor, calcula el precio de venta de la boutique y lo estampa sobre cada producto del catálogo. El resultado es un PDF listo para enviar al cliente.

Hoy el flujo completo funciona y se usa con **Price Shoes** y **Pakar**. Cklass está pendiente.

El proceso está dividido en tres fases independientes:

| Fase | Qué hace | Entrada | Salida | Estado |
|------|----------|---------|--------|--------|
| **1 · Extracción** | Lee la lista de precios del proveedor y aplica la tabla de incrementos de la boutique | PDF de lista de precios | `fase_1/salida/tabla_<proveedor>.xlsx` (histórico) y `fase_2/precios/<lista>.xlsx` | ✅ Price Shoes · ✅ Pakar · ⏳ Cklass |
| **2 · Etiquetado** | Detecta los ID de producto por OCR y escribe el precio junto a cada uno | Catálogo PDF + Excel de la fase 1 | `fase_2/salidas/<catalogo>.pdf` | ✅ Price Shoes · ✅ Pakar · ⏳ Cklass |
| **3 · Distribución** | Lleva el catálogo etiquetado al cliente | PDF etiquetado | Descarga en el [sitio web](https://boutique-zepeda.vercel.app/catalogos) | ✅ En uso |

---

## Equipo

| Persona | Rol |
|---------|-----|
| **Sonia** | Operación: descarga, extracción, etiquetado y publicación. Trabaja con paneles HTML, archivos JSON y la ejecución de los scripts, sin editar código. |
| **Gabriel** | Desarrollo, arquitectura y mantenimiento técnico. |

La guía paso a paso para operar el sistema es [`docs/CHECKLIST.md`](docs/CHECKLIST.md).

---

## Instalación

Probado en Ubuntu 24.04 y Debian 12. Detalle completo en [`fase_2/docs/SETUP.md`](fase_2/docs/SETUP.md).

```bash
# Dependencias del sistema
sudo apt install tesseract-ocr tesseract-ocr-spa poppler-utils ghostscript python3-venv

# Entorno Python
python3 -m venv venv_catalogo
source venv_catalogo/bin/activate
pip install -r requirements.txt
```

> ⚠️ La máquina de operación tiene un CPU sin AVX2. El motor OCR es Tesseract a propósito: **no** usar PyTorch, EasyOCR ni librerías que requieran AVX2.

`.vscode/settings.json` ya apunta al intérprete de `venv_catalogo`, así que la terminal integrada de VS Code lo activa sola.

---

## Uso

Todos los comandos se ejecutan desde la raíz del repositorio con el entorno activado. Cada script recibe un archivo JSON con su configuración; **los parámetros de negocio viven en el JSON, no en el código**.

### Fase 1 — Extraer la lista de precios

1. Copiar el PDF de la lista a `fase_1/lista_cruda/`.
2. Editar el JSON del proveedor (`catalogo`, `temporada`, `pdf_input`, `excel_output`, `marcar_importados`, …).
3. Ejecutar:

```bash
python3 fase_1/extraer_price.py --config fase_1/config/config_price.json   # Price Shoes
python3 fase_1/extraer_pakar.py --config fase_1/config/config_pakar.json   # Pakar
```

Al terminar, la consola muestra los registros por página, el promedio y la desviación estándar. Si una página se aleja del promedio más de `desviacion_alerta` desviaciones estándar, aparece un **⚠️ Warning**: es la señal de que la extracción de esa página puede estar incompleta.

La salida `tabla_<proveedor>.xlsx` es **acumulativa**: cada corrida agrega filas. Si una corrida se interrumpe, hay que borrar sus filas antes de repetirla para no duplicar registros. El archivo debe estar cerrado mientras corre el script.

Si el formato de una lista impide la extracción automática, todavía no hay un procedimiento alterno. La propuesta está suspendida provisionalmente hasta tener una lista atípica con la cual probarla: [`docs/PROPUESTA_CONTINGENCIA.md`](docs/PROPUESTA_CONTINGENCIA.md).

### Fase 2 — Etiquetar el catálogo

1. Copiar el catálogo a `fase_2/libros/`. El Excel en `fase_2/precios/` ya lo dejó la fase 1.
2. Duplicar `fase_2/config/config_base.json` con el nombre del catálogo.
3. Abrir `fase_2/config/configurador.html` en el navegador, elegir el proveedor, ajustar logo, etiqueta y parámetros de OCR, y pegar el JSON generado en la copia.
4. Ejecutar:

```bash
python3 fase_2/catalogo_base.py --config fase_2/config/<config_catalogo>.json
```

Para ajustar posiciones y parámetros conviene trabajar primero con `"paginas_prueba": 21` y `"ocr_doble_pasada": false`, y procesar el catálogo completo solo con la configuración final.

Al terminar, el script reporta la tasa de etiquetado con un semáforo:

| Semáforo | Tasa | Qué hacer |
|----------|------|-----------|
| 🟢 Verde | ≥ 85 % | Revisar el PDF y publicar |
| 🟡 Amarillo | 65 – 84 % | Publicar si ya se probaron las combinaciones de `dpi`/`psm` |
| 🔴 Rojo | < 65 % | No publicar; revisarlo con Gabriel |

---

## Cómo funciona

**Fase 1** lee el PDF de la lista con `pdfplumber` por posición de columnas: el encabezado (`Pag`, `ID`, `Claves`, …) calibra en qué coordenada X cae cada columna. Decodifica automáticamente la codificación propietaria de algunos PDFs de Price Shoes. Con la clave de precio del proveedor busca el rango en la tabla de incrementos definida en cada extractor y calcula el precio de contado y el precio de venta (detalle en [`fase_1/docs/PRECIOS.md`](fase_1/docs/PRECIOS.md)).

**Fase 2** procesa el catálogo página por página (detalle en [`fase_2/docs/ARQUITECTURA.md`](fase_2/docs/ARQUITECTURA.md)):

```
PDF del proveedor + Excel de precios
  → aplanar formularios PDF (Ghostscript), si los hay
  → por página: rasterizar (pdf2image) → contraste y nitidez (Pillow)
       → OCR con Tesseract  [+ segunda pasada con imagen invertida, opcional]
       → reconstruir IDs partidos en varios tokens
       → buscar precio: coincidencia exacta → ventana deslizante
       → dibujar el precio junto al ID (ReportLab) y fusionarlo sobre la página (PyPDF2)
  → insertar carátulas y logo
  → normalizar el PDF final (Ghostscript)
```

El formato de ID depende del proveedor y se elige con `id_proveedor` en el JSON:

| `id_proveedor` | Proveedor | Formato de ID |
|----------------|-----------|---------------|
| `PS` | Price Shoes | Solo dígitos, longitud configurable (tolera el prefijo `ID`) |
| `Pakar` | Pakar | `NNN-NNN` |
| `Cklass` | Cklass (⏳ pendiente) | `NNN-NN` y variantes |
| `Otro` | Cualquier otro | Alfanumérico, longitud configurable |

---

## Estructura

```text
.
├── fase_1/
│   ├── extraer_price.py · extraer_pakar.py · comun.py
│   ├── docs/              PRECIOS
│   ├── config/            configs por proveedor (+ archivo/ con respaldos y el panel de campos)
│   ├── lista_cruda/       PDFs de listas de precios (no versionados)
│   └── salida/            tabla_price.xlsx · tabla_pakar.xlsx (históricos, versionados)
├── fase_2/
│   ├── catalogo_base.py
│   ├── config/            config_base.json · configurador.html
│   ├── libros/            catálogos de entrada (no versionados)
│   ├── precios/           Excel generado por la fase 1
│   ├── salidas/           catálogos etiquetados (no versionados)
│   └── docs/              ARQUITECTURA · SETUP · SYSTEM_DEPENDENCIES
├── fase_3/
│   ├── publicar.py
│   └── config/            config_publicar.json
├── docs/                  CHECKLIST · MANTENIMIENTO · GIT-ESENCIAL · …
├── imagenes/              logos, carátulas y capturas de la documentación
├── sync.sh
└── requirements.txt
```

Las carpetas `archivo/` guardan configs y listas ya usadas. Los archivos de trabajo que ya cumplieron su ciclo se respaldan fuera del repositorio, en `~/boutique_zepeda/pto_montaje/`, como se describe en [`docs/MANTENIMIENTO.md`](docs/MANTENIMIENTO.md).

---

## Distribución (Fase 3)

El canal oficial es el sitio: **https://boutique-zepeda.vercel.app/catalogos**. Intervienen tres repositorios:

| Repositorio | Papel |
|---|---|
| `books-label` | Taller: etiqueta los catálogos y los publica |
| [`bz-catalogos`](https://github.com/magic-town/bz-catalogos) | Almacén: los PDF, en un release por temporada. No hace falta clonarlo |
| [`boutique-zepeda-site`](https://github.com/magic-town/boutique-zepeda-site) | Vitrina: portadas y `CATALOGOS/catalogos.json` |

```bash
python3 fase_3/publicar.py <catalogo_final.pdf>             # --simular para ver qué haría
```

El script sube el PDF, comprueba el enlace y actualiza la tarjeta del sitio. El proveedor y la temporada salen de la ruta (`<Proveedor>/cat_precios/<temporada>/`). Después hay que hacer commit y push del sitio. Necesita `gh` con sesión iniciada en una cuenta con escritura en `bz-catalogos`, además de `pdftoppm` y `cwebp` (`sudo apt install gh webp`).

---

## Sincronización entre máquinas

Sonia (`envy`) y Gabriel (`actuary`) trabajan sobre el mismo repositorio desde máquinas distintas, conectadas por un túnel de Tailscale siempre abierto, sin contraseña en ninguno de los dos sentidos:

| Máquina | Usuario | Ruta del repo | Entrar desde la otra |
|---|---|---|---|
| `envy` | `sonia` | `~/books-label` | `ssh sonia@envy` |
| `actuary` | `gabriel` | `~/boutique-zepeda/books-label` | `ssh gabriel@actuary` |

Antes de empezar y al terminar el día, en cualquiera de las dos:

```bash
sube_cambios
```

Es un alias de `sync.sh` definido en el `~/.bashrc` de cada máquina; solo cambia la ruta:

```bash
alias sube_cambios='cd ~/books-label && bash sync.sh'                    # envy
alias sube_cambios='cd ~/boutique-zepeda/books-label && bash sync.sh'    # actuary
```

Las dos máquinas entran a GitHub por SSH (`git@github.com:magic-town/books-label.git`) con la misma clave, que GitHub reconoce como `gabrielfernando01`, colaborador del repositorio de `magic-town`. `sync.sh` solo sincroniza este repositorio; el sitio se sube aparte.

El script hace commit de todo lo local (con el nombre de la máquina y la fecha), integra `origin/main` y hace push a `main`. Si las dos máquinas cambiaron lo mismo (conflicto), se conserva automáticamente la versión de Sonia (`envy`), en cualquier archivo, y el sync sigue. La otra versión no se pierde: queda en el historial, y el commit de sync dice qué archivos se resolvieron así y en qué commit está lo descartado (`git log --grep 'conflictos a favor'`). Solo se detiene si no hay conexión con GitHub.

Para evitar conflictos en las tablas de Fase 1, quien extraiga debe correr `sube_cambios` justo antes y justo después de la extracción.

---

*books-label · Boutique Zepeda · Angangueo, Michoacán · 2026*
