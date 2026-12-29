# PROPUESTA — listas de precios con formato atípico

> **Estado: suspendido provisionalmente** desde el 28 de diciembre de 2026.
> **Se retoma** cuando llegue una lista atípica real, es decir, una que `extraer_price.py` o `extraer_pakar.py` no logre leer. Nada de lo propuesto aquí se ha probado.

## El problema

A veces el proveedor manda una lista con otro formato y el script termina en `EXTRACCIÓN FALLIDA` o lee solo una parte. Las causas comunes son un cambio de formato, columnas o renglones movidos unos píxeles y portadas dentro del PDF.

Lo que falla es la **lectura del PDF**, no el cálculo. Si se obtienen estos campos, lo demás ya lo resuelve el código:

| | Price Shoes | Pakar |
|---|---|---|
| Indispensables (dan la etiqueta) | `ID`, `Claves` | `CÓDIGO`, `CLAVE` |
| Completan `tabla_<proveedor>.xlsx` | `Pag`, `Marca`, `Corrida`, `Modelo` | `PÁG.`, `MARCA`, `TALLA`, `MODELO` |

## Qué se necesita para retomarlo

- El PDF de la lista que falló.
- El JSON con el que se corrió.
- La captura o el texto completo de la terminal.

## Regla para cualquier solución

**El cálculo existe una sola vez, en los extractores.** La guía anterior, `EXTRAER_PRECIOS_SIN_SCRIPT.md`, caducó porque su hoja (`precios_tabla.ods`) tenía una copia propia, basada en `Sug_credito`, `2 PAGOS` y sumas fijas. Ninguna solución nueva copia tablas ni fórmulas; usa estas funciones:

| Paso | `extraer_price.py` | `extraer_pakar.py` |
|---|---|---|
| Clave → precio socio | `_extraer_claves` | `_extraer_precio_socio` |
| Elegir tabla | `_seleccionar_tabla_incrementos` | `_seleccionar_tabla_incrementos` |
| Precio socio → precios | `_calcular_derivados` | `_calcular_precios` |
| Escribir la tabla acumulativa | `escribir_tabla_price` | `ProcesadorPakar._escribir_tabla` |
| Escribir la lista de Fase 2 | `ProcesadorPrice._escribir_fase2` | `ProcesadorPakar._escribir_fase2` |

El precio socio es privado: no se escribe en ningún archivo.

## Solución 1: ajustar la lectura al formato atípico

Se comparte el PDF y se crea un `.py` para ese caso. El riesgo es acumular scripts únicos que nadie sabe para qué son y que, si copian las tablas, caducan igual que la hoja.

Para evitarlo, el ajuste se intenta en este orden y solo se avanza si el paso anterior no alcanza:

1. **Solo el JSON:** rótulos (`col_*`), `tolerancia_x`, `merge_y` (Price Shoes), `tol_col` y `tol_row` (Pakar), `encoding_offset`.
2. **Corregir el extractor del proveedor**, de forma que siga leyendo igual las demás listas.
3. **Un script aparte**, solo si la tabla tiene una estructura de verdad distinta:
   - Solo lee el PDF; el cálculo y la escritura los importa del extractor.
   - Se nombra por el formato, no por la lista.
   - Su encabezado dice qué lista lo originó, qué cambia y cómo reconocer ese formato.
   - Se anota en el registro del final.

## Solución 2: plantilla para Claude Code

Se parece a la guía anterior, con dos diferencias: se piden `Claves` y `CLAVE`, y Claude Code hace todo internamente, desde leer el PDF hasta calcular con las funciones de arriba y escribir las salidas. El resultado debe ser el mismo que daría el script.

Resuelve la lista del día, pero no corrige el extractor: si el formato se repite, también hace falta la solución 1.

### 🔵 Price Shoes (borrador)

```
Sigue la solución 2 de docs/PROPUESTA_CONTINGENCIA.md.
extraer_price.py no pudo leer esta lista:

PDF:         fase_1/lista_cruda/<lista>.pdf
Catálogo:    <Ofertas Licencias>
Temporada:   <OI26>
Versión:     <1ra enero>
Importados:  <sí / no>
Salida:      <lista_ofertas_licencias_oi26>.xlsx

Lee de cada producto: Pag, ID, Marca, Corrida, Claves y Modelo.
- ID: de 5 a 8 dígitos.
- Claves: tal como viene, por ejemplo 1PS399. No es Sug_contado ni Sug_credito.

Calcula con las funciones de extraer_price.py. No escribas el precio socio en ningún archivo.

Antes de escribir, dime cuántos productos hay y cuántos leíste por página, cuáles
quedaron dudosos, y muéstrame 10 con su precio de venta para compararlos con el PDF.
Espera mi confirmación para generar las dos salidas.
```

### 🟡 Pakar (borrador)

```
Sigue la solución 2 de docs/PROPUESTA_CONTINGENCIA.md.
extraer_pakar.py no pudo leer esta lista:

PDF:         fase_1/lista_cruda/<lista>.pdf
Catálogo:    <Kids>
Temporada:   <OI26>
Premium:     <sí / no>
Salida:      <lista_kids_oi26>.xlsx

Lee de cada producto: PÁG., CÓDIGO, MARCA, TALLA, CLAVE y MODELO.
- CÓDIGO: texto con formato 123-456.
- CLAVE: tal como viene, por ejemplo C104P9. No es 1 PAGO ni 2 PAGOS.
- Omite los productos que digan CANCELADO y dime cuántos fueron.

Calcula con las funciones de extraer_pakar.py. No escribas el precio socio en ningún archivo.

Antes de escribir, dime cuántos productos hay y cuántos leíste por página, cuáles
quedaron dudosos, y muéstrame 10 con su precio de venta para compararlos con el PDF.
Espera mi confirmación para generar las dos salidas.
```

## Qué espera hoy cada script

Es lo que hace el código, no un diagnóstico. Sirve para comparar contra la lista atípica cuando llegue.

| | Price Shoes | Pakar | Se ajusta en |
|---|---|---|---|
| Rótulos del encabezado | `Pag` e `ID` exactos y a la misma altura; `Claves` a ±15 px | `PÁG.`, con los demás rótulos a ±5 px de altura | Texto: `col_*`. Altura: código |
| Distancia de un dato a su columna | Hasta 15 px (`tolerancia_x`) | Hasta 18 px (`tol_col`) | JSON |
| Altura dentro de un renglón | Une lo que esté a 16 px o menos (`merge_y`, no viene en el JSON) | Une lo que esté a 1 px o menos (`tol_row`) | JSON |
| Formato de la clave | Une todos los dígitos que encuentre | Solo `C…P…` | Código |
| Codificación propia | La decodifica si la página trae `(cid:`, con desfase 29 | No decodifica (`encoding_offset` en 0) | JSON |
| Páginas antes del primer encabezado | Las omite | Las omite | — |
| PDF sin texto (imagen) | No lee nada | No lee nada | — |

`tolerancia_x` no significa lo mismo en los dos: en Price Shoes es la distancia entre dato y columna; en Pakar, la separación entre letras de una palabra.

Al revisar la terminal, tener en cuenta:

- En Price Shoes, `Faltan N registro(s)` puede no ser una falla: cuenta como ID los dos teléfonos que el proveedor pone arriba de cada página. En `lista_pijamas_oi26.pdf` (5 páginas) dice que faltan 10 y no falta ninguno. Solo preocupa si N no es el doble de las páginas.
- La cobertura de Price Shoes no incluye las páginas anteriores al primer encabezado, que aparecen como `encabezado NO encontrado — omitida`. Las páginas posteriores sin encabezado se leen con las columnas de la anterior.
- Pakar no informa cobertura, solo registros por página.
- Una lectura parcial sí escribe las dos salidas. Antes de repetir, hay que borrar sus filas de `tabla_<proveedor>.xlsx`.

## Cómo probar sin escribir en las salidas

No usar `--config` para pruebas: cada corrida con registros agrega filas a `tabla_<proveedor>.xlsx`. La clase que lee el PDF devuelve la tabla en memoria y no escribe nada:

```bash
# Desde la raíz del repo, con el venv activado
cd fase_1 && python3 - <<'EOF'
import json, logging
from extraer_price import ExtractorPS          # Pakar: from extraer_pakar import ExtractorPakar

log = logging.getLogger("prueba")
log.setLevel(logging.DEBUG)                    # DEBUG muestra dónde cayó cada columna
log.addHandler(logging.StreamHandler())

config = json.load(open("config/config_price.json", encoding="utf-8"))
df = ExtractorPS(config, log).extraer("lista_cruda/<lista>.pdf")
print(len(df), "leídos ·", df.attrs.get("ids_esperados_pdf"), "IDs en el PDF")
EOF
```

## Ruta al retomarlo

1. **Diagnosticar** con la lista atípica: qué campo no se lee, en qué páginas y por qué.
2. **Probar la solución 1**, en el orden indicado.
   *Listo cuando* la lista atípica se lee completa y las listas que ya se leían bien dan los mismos registros que antes.
3. **Probar la solución 2** con la misma lista. Para saber si es confiable, usarla también con una lista que el script sí lee y comparar por ID.
   *Listo cuando* los IDs y `precio_venta` son idénticos a los del script.
4. **Decidir con Gabriel** qué solución se usa y cuándo, quién usa la plantilla y si el script debe negarse a escribir una lectura incompleta.
5. **Cerrar:** llevar lo decidido a `docs/CHECKLIST.md` y `README.md`, quitar el estado de suspendido aquí y en `CLAUDE.md`, y anotar el caso en el registro.

## Registro de formatos atípicos

Cada caso resuelto se anota aquí, para saber qué ajuste existe y por qué.

| Fecha | Lista | Qué cambió | Solución | Dónde quedó |
|---|---|---|---|---|
| | *Sin casos todavía* | | | |
