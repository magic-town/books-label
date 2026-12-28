# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## Guía técnica (para Claude)

El proyecto, su documentación y sus mensajes de log están en español; mantener ese idioma en código, configs y docs.

### Comandos

Siempre desde la raíz del repo, con el venv activado (`.vscode/settings.json` ya lo apunta):

```bash
source venv_catalogo/bin/activate
pip install -r requirements.txt          # dependencias Python

# Fase 1 — extraer lista de precios del proveedor
python3 fase_1/extraer_price.py --config fase_1/config/config_price.json
python3 fase_1/extraer_pakar.py --config fase_1/config/config_pakar.json

# Fase 2 — etiquetar catálogo (usar una copia de config_base.json por catálogo)
python3 fase_2/catalogo_base.py --config fase_2/config/<config_catalogo>.json

# Fase 3 — publicar el PDF final en el sitio (--simular no sube ni escribe)
python3 fase_3/publicar.py <catalogo_final.pdf>
```

- Dependencias de sistema: `tesseract-ocr` (+`tesseract-ocr-spa`), `poppler-utils`, `ghostscript` (ver `fase_2/docs/SETUP.md`). El hardware de Sonia es un i5 Ivy Bridge sin AVX2: **no introducir PyTorch/EasyOCR** ni dependencias que requieran AVX2.
- No hay tests, linter ni build. La validación es por corrida real: en Fase 1, las métricas de registros por página y `desviacion_alerta`; en Fase 2, el semáforo de tasa de etiquetado (verde ≥85 %, amarillo 65–84 %, rojo <65 %). Para iterar rápido en Fase 2 usar `"paginas_prueba": N` y `"ocr_doble_pasada": false`.
- Los comandos del "Inicio rápido" de `README.md` (`scripts/`, `configs/`) están desactualizados; las rutas vigentes son `fase_1/` y `fase_2/`. La guía operativa real es `docs/CHECKLIST.md`.
- `sync.sh` hace `git add -A` y commit, luego `git fetch` + `git merge` de `origin/main` y `git push origin main`. Cualquier conflicto se resuelve con la versión de la máquina de Sonia (`SONIA_HOST=envy`) sin detenerse, porque Sonia no resuelve conflictos; lo descartado queda en el commit que nombra el mensaje `conflictos a favor de envy`. No ejecutarlo sin que el usuario lo pida.

### Dos máquinas

El repo se trabaja en paralelo desde dos máquinas, unidas por un túnel de Tailscale siempre abierto y sin contraseña en ambos sentidos:

| Máquina | Usuario | Ruta del repo | Entrar desde la otra |
|---|---|---|---|
| `envy` | `sonia` | `~/books-label` | `ssh sonia@envy` |
| `actuary` | `gabriel` | `~/boutique-zepeda/books-label` | `ssh gabriel@actuary` |

- **Cruzar el túnel:** si el usuario dice que `sonia` o `gabriel` tiene un problema, entrar por SSH a esa máquina a revisarlo, sin pedir permiso para cruzar. Comprobar antes con `hostname` en cuál se está.
- **GitHub:** ambas usan la misma clave SSH, que GitHub reconoce como `gabrielfernando01`, colaborador de `magic-town/books-label`. Ver ese nombre al autenticar es lo correcto. El repo es público: no escribir en él IP, claves ni correos personales.
- **Commit y push, en cualquiera de las dos:** preguntar antes de hacer commit, avisar cuando esté hecho e invitar al push, que normalmente hace el usuario.
- **`sube_cambios`** es el alias de `sync.sh` en el `~/.bashrc` de cada máquina (solo cambia la ruta). Hace commit de todo **y** push: autorizar un commit no autoriza correrlo.
- **Punto delicado:** las dos máquinas pueden pisarse en `fase_1/salida/*.xlsx`, que son binarios y no se pueden fusionar. `sync.sh` ya lo contempla (gana `envy`); conservar ese criterio. Quien extraiga corre `sube_cambios` justo antes y justo después.

### Arquitectura

Pipeline en fases, cada una un script autónomo dirigido por un JSON (`--config`); los valores de negocio viven en el JSON, no en el código.

**Fase 1** (`fase_1/extraer_<proveedor>.py`): un script por proveedor, misma forma (`Extractor<X>` lee el PDF con `pdfplumber` por coordenadas de columnas calibradas desde el encabezado → `Procesador<X>` orquesta y escribe). `fase_1/comun.py` tiene la lectura por celda (`marca`, `modelo`) y la escritura acumulativa en xlsx. Los precios son precio socio (oculto en `Claves`/`CLAVE`) × una tabla de incrementos que Gabriel ajusta a mano. Las tablas están en el código de cada extractor: Price Shoes `TABLA_INCREMENTOS` / `TABLA_INCREMENTOS_IMPORTADOS` (flag `marcar_importados`) y Pakar `TABLA_INCREMENTOS_ESTANDAR` / `TABLA_INCREMENTOS_PREMIUM` (flag `marcar_premium`). Detalle en `fase_1/docs/PRECIOS.md`. Produce dos salidas:
- `fase_1/salida/tabla_<proveedor>.xlsx` — acumulativa (append por corrida, pestaña por proveedor). Una corrida parcial seguida de una exitosa genera duplicados.
- `fase_2/precios/<nombre>.xlsx` — la lista que consume Fase 2 (el nombre sale de `excel_output`).

Ambas rutas se derivan de la ubicación del script (`REPO_DIR`), así que funcionan sin importar dónde esté clonado el repo. `pdf_input` del JSON se resuelve relativo a `fase_1/`; de `excel_output` solo se usa el nombre del archivo.

**Calculadoras locales** (auxiliar externo, fuera del pipeline y de `docs/CHECKLIST.md`): `calculadora_precios_proveedores.ods` lleva copiadas esas cuatro tablas en su macro, con los porcentajes en enteros (`0.40` → `40`). Está en `/home/gabriel/puerto-sonia/` (`actuary`) y `/home/sonia/boutique_zepeda/` (`envy`).
- **Regla:** si git muestra un cambio en las tablas de `extraer_price.py` o `extraer_pakar.py`, sugerir el mismo cambio en las dos calculadoras y esperar autorización antes de escribir.
- Las tablas están en `InitTablas`, dentro de `Basic/Standard/Module1.xml` del `.ods`, que es un zip. Reemplazar solo ese archivo: el diseño de cada calculadora es distinto y no se toca. Antes, comprobar que no esté abierta (`.~lock.*`) y dejar un respaldo.
- En Price se teclea el precio socio; en Pakar, el `contado_completo`.

**Fase 2** (`fase_2/catalogo_base.py`): clase única `EtiquetadorCatalogo`; `marcar()` es la única entrada pública. Todas las rutas del JSON (`pdf_input`, `excel_input`, `pdf_output`, `logo_path`, `presentaciones[].path`) se resuelven relativas a `fase_2/`. Por página: pdf2image → preprocesado Pillow → Tesseract (+ pasada invertida opcional, fusionada en `_fusionar_tokens`) → reconstrucción de tokens partidos → `_buscar_id` (exacto → ventana deslizante) → capa ReportLab fusionada con PyPDF2 → normalización con Ghostscript. Los logs solo van a consola. La variación por proveedor está concentrada en `_build_id_pattern`, `_extraer_id_candidato` y `_reconstruir_tokens` según `id_proveedor` (`PS`, `Pakar`, `Cklass`, `Otro`). Resumen técnico de ambas fases en `fase_2/docs/ARQUITECTURA.md`. En producción: Price Shoes y Pakar; Cklass está pendiente.

**Fase 3** (`fase_3/publicar.py`, solo biblioteca estándar): sube el PDF final a GitHub Releases de `magic-town/bz-catalogos` con `gh` y actualiza `CATALOGOS/catalogos.json` y la portada en el repo `boutique-zepeda-site`. Proveedor y temporada se deducen de la ruta `<Proveedor>/cat_precios/<temporada>/`; las equivalencias están en `fase_3/config/config_publicar.json` (`premium` e `importados` cuentan como temporada y usan el release `oi-2026`). Una tarjeta se identifica por proveedor + categoría + temporada. `fase_2/salidas/` mezcla pruebas y versiones finales: Sonia decide cuál es la final y la mueve a mano a `cat_precios/`, así que nada debe publicar ni limpiar `salidas/` automáticamente. `bz-catalogos` es público: nunca subir ahí originales ni listas de precios del proveedor.

**Paneles HTML** (`fase_2/config/configurador.html`, `fase_1/config/archivo/panel_extraer_campos.html`): Sonia los usa para generar el JSON y lo pega en el config. Si se agrega o renombra una clave del JSON, actualizar también el configurador y `docs/CHECKLIST.md`.

**Imágenes de documentación**: van en `imagenes/asset_repo/` como `.webp`. Si aparece un `.png` nuevo ahí, convertirlo con `cwebp -q 85` (o `-lossless` si sale más pesado), borrar el `.png` y actualizar la extensión en todos los `.md`/`.html` que lo citen. Las imágenes que ningún archivo cite se borran. Excepción: los logos de `imagenes/logos/`, que Fase 2 estampa como PNG con transparencia.

**Datos**: PDFs y `diagnosticos/` están en `.gitignore`; `fase_1/salida/tabla_*.xlsx` sí se versiona a propósito (se comparte entre máquinas vía `sync.sh`); los subdirectorios `archivo/` son el respaldo manual de configs y listas ya usadas (ver `MANTENIMIENTO_CLEANING` abajo y `docs/MANTENIMIENTO.md`).

### Próxima tarea: `fase_1/config/archivo/panel_extraer_campos.html`

Debe ser la plantilla actualizada del JSON que usa la Fase 1. Hoy genera el formato anterior. Borrar esta sección al terminar.

- **Problema:** no escribe `marcar_premium` ni `marcar_importados`. Sin esa clave, el script usa la tabla estándar o la nacional sin avisar, y un catálogo premium o de importados sale con precios equivocados.
- **Sobra:** `col_precio` (`Sug_credito`, `2 PAGOS`) y la tarjeta "Precio base"; los scripts ya no los leen.
- **Falta en Price Shoes:** `version`, `marcar_importados`, `col_marca`, `col_corrida`, `col_claves`, `col_modelo`.
- **Falta en Pakar:** `marcar_premium`, `tol_row`, `col_marca`, `col_talla`, `col_modelo`, `col_clave`. Además, propone `tol_col` 12 y el config vigente usa 18.
- **Referencia:** `config_price.json` y `config_pakar.json`. Cklass y Otro se conservan sin cambios.
- **Decidir antes de editar:** si el panel sale de `archivo/`, que es para respaldos, a `fase_1/config/`; y si se agrega a `docs/CHECKLIST.md`, que hoy pide editar el JSON a mano.
- **Validar:** con los mismos datos, el JSON del panel debe tener las mismas claves y valores que los dos configs vigentes.

### Después: `docs/EXTRAER_PRECIOS_SIN_SCRIPT.md`

Es la guía manual para cuando `extraer_<proveedor>.py` da `ERROR`: un LLM saca las columnas del PDF y `precios_tabla.ods` calcula el precio. Se quedó con el método anterior; hay que pasarla al de `fase_1/docs/PRECIOS.md`, que ya está cerrado. Borrar esta sección al terminar.

- **Problema:** la hoja parte de `Sug_credito` (Price Shoes) y `2 PAGOS` (Pakar) y les suma pesos fijos por rango (hoja `precios`, columna `sumar`). Los scripts aplican un porcentaje al precio socio. Los precios no coinciden en ninguno de los dos proveedores: el ID `1340021` da $760 a mano y $690 con el script.
- **Archivo:** `~/boutique_zepeda/pto_montaje/books_label_backup/fase_2/precios/precios_tabla.ods`, en `envy`. La guía cita mal la ruta. `actuary` ve ese mismo archivo montado en `~/puerto-sonia/pto_montaje/`; no son dos copias. No tiene macros: es una hoja por catálogo, con fórmulas.
- **Cambiar en los prompts:** pedir `Claves` (Price Shoes: columna 8 en Ofertas Licencias, 10 en Escolar e Importados) y `CLAVE` (Pakar: columna 9), como texto.
- **Cambiar en la hoja:** obtener el precio socio quitando las letras de la clave (`1PS399` → 1399, `C104P9` → 1049) y aplicar la quinta columna de la tabla que corresponda, con redondeo a la decena. Fórmula candidata, sin probar: `VALUE(REGEX(C2;"[^0-9]";"";"g"))`.
- **Cambiar en la guía:** la ruta del archivo, los nombres de columnas y las capturas que muestran la hoja anterior.
- **Decidir con Gabriel antes de editar:** si la hoja da solo `precio_venta` o los tres precios; si se adapta `precios_tabla.ods` o se hace un archivo nuevo; y si el precio socio puede quedar visible ahí. La hoja sería otra copia de las tablas de incrementos, así que la regla de las calculadoras tendría que incluirla.
- **Validar:** con listas que el script sí lee, una de cada proveedor, el `precio_venta` de la hoja debe ser idéntico por ID al de `fase_2/precios/`.

---

# books-label — Alcance y visión del proyecto

**Versión 1.2 — Marzo 2026**

---

## 1. Propósito

`books-label` nace como una herramienta de automatización para `Boutique Zepeda`. El negocio opera con catálogos físicos y digitales de múltiples proveedores, y el proceso de etiquetado de precios propios sobre esos catálogos consumía horas de trabajo manual cada temporada.

El primer objetivo del proyecto fue claro: automatizar ese proceso. El segundo, más ambicioso, es convertir ese esfuerzo en la base de una transformación digital completa — llevando los productos al canal en línea y construyendo una presencia comercial moderna.

---

**MANTENIMINTO_CLEANING**

Una situación que no se ha logrado concretar es la automatización de los ficheros que ya se oucparon y que no debieran vivir más en el repositorio. Los ficheros `listas_precios.pdf`, `listas_preicos.xlsx`, `catalogo_sin_precios.pdf`, entre otros, ensucian la estructura del proyecto al convertirse en residuos basura. Esto no quiere decir se deban eliminar de inmediato, pero si solucionar donde pueden vivir como respaldo. Hacer un `copiar/pegar` sería la solución clara, pero al pretender una sistema automatizado estamos buscando una solución más limpia.

## 2. Alcance actual

El proyecto está estructurado en tres fases en distintos estados de madurez:

**Fase 1 — Extracción de datos del proveedor**
Módulo testeado y funcional. Esta sujeto a los formatos `pdf` de los proveedores, pero eso esta fuera de la capa de nuestro desarrollo. Si el proveedor edita sus listas de precios, nosotros ajustamos. Aún no esta definido `MANTENIMIENTO_CLEANING` para `../fase_1/lista_cruda/*`y la tabla unica `fase_1/salida/tabla_<proveedor>.xlsx`.

**Fase 2 — Etiquetado del catálogo**
Módulo funcional en producción. Toma el catálogo PDF del proveedor y la lista de precios validada, detecta los IDs de producto mediante OCR y estampa el precio de venta de la boutique sobre cada artículo. El resultado es un PDF listo para distribuir. Soporta actualmente Price Shoes, Pakar y Cklass en integración.

**Fase 3 — Distribución y canal de venta**
Módulo en uso. El canal oficial es el sitio web https://boutique-zepeda.vercel.app/catalogos: el cliente ve las portadas por proveedor y descarga el PDF. Los PDF se hospedan en los releases de `bz-catalogos`.

---

## 3. Hacia dónde va

La automatización que construye `books-label` no es un fin en sí mismo — es el primer paso de una transformación más amplia.

El pipeline completo, cuando esté validado, elimina la intervención manual en la preparación de catálogos y los pone disponibles en línea de forma inmediata. Eso libera tiempo del equipo, reduce errores y abre un canal de venta que no existía.

La plataforma web que se construya en Fase 3 no es una tienda en línea convencional — es un portal de presentación elegante que pone los productos frente al cliente con contexto, navegabilidad y una imagen de marca coherente. Para un negocio que hoy distribuye por mensajería instantánea, eso representa un salto cualitativo real.

La visión de largo plazo es que este modelo — automatización de catálogos más canal web — sea replicable. Lo que se construye para Novedades Zepeda es, en esencia, una plataforma que cualquier negocio con catálogos de proveedores podría adoptar. La transformación digital no requiere grandes presupuestos ni infraestructura compleja: requiere procesos bien diseñados, automatización progresiva y un equipo dispuesto a aprender.

---

## 4. Principios de construcción

El proyecto se construye con criterios deliberados:

**Automatización correcta antes que automatización rápida.** Cada módulo se valida con pruebas reales antes de escalar. La tasa de etiquetado, el formato de extracción y la experiencia del usuario en el canal final son métricas concretas, no supuestos.

**El analista como usuario real.** Sonia opera el sistema sin tocar código. Todo panel, configurador y guía está diseñado para que una persona sin perfil técnico pueda ejecutar el proceso completo de forma autónoma. Si algo requiere intervención de desarrollo, es una deficiencia del diseño, no del usuario.

**Arquitectura modular.** Cada fase es un módulo independiente con su propia configuración, inputs, outputs y documentación. Un nuevo proveedor, un nuevo canal de distribución o un nuevo colaborador pueden incorporarse sin reescribir lo que ya funciona.

**Documentación como parte del producto.** `CHECKLIST.md`, `README.md` y los paneles HTML no son complementos — son parte del sistema. Un proceso que no puede documentarse no puede mantenerse.

---

## 5. Estado del equipo

El proyecto lo desarrollan dos personas:

| Persona | Rol |
|---------|-----|
| Gabriel | Desarrollo, arquitectura y mantenimiento técnico |
| Sonia | Operación: extracción, etiquetado y distribución |

La escala del equipo es una restricción consciente, no una limitación. La arquitectura modular y la documentación operativa están diseñadas precisamente para que el sistema funcione con este equipo y pueda crecer sin depender de ninguna persona en particular.

---

## 6. Decisiones pendientes

| Tema | Estado |
|------|--------|
| Validación del pipeline Fase 1 → Fase 2 | En pruebas — n corridas necesarias antes de automatizar |
| Limpieza con comandos de `lista_cruda/`, `libros/` y `precios/` | Pendiente — irá en `fase_3/`; `salidas/` queda manual |
| Soporte Pakar y Cklass en Fase 2 | En integración |
| Nuevos proveedores | Declarables en `config_base.json` sin modificar el script |

---

*books-label · Novedades Zepeda · Angangueo, Michoacán · 2026*
