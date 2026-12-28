# PRECIOS — de la lista del proveedor a la etiqueta

Cómo se obtiene y se aplica el precio de cada producto. Para operar el sistema, sigue `docs/CHECKLIST.md`.

## La idea

Los dos proveedores en producción funcionan igual:

```
precio socio  ×  (1 + incremento de la tabla)  →  redondeo a la decena
```

- El **precio socio** es lo que nos cuesta el producto. Viene oculto en la lista del proveedor, dentro de una clave.
- El **incremento** sale de una tabla por rangos de precio socio. Gabriel la ajusta a mano, con su criterio.
- El **redondeo** baja si la unidad es menor a 5 y sube si es 5 o más: 143 → 140, 165 → 170.

El precio socio es privado: el script lo usa para calcular y no lo escribe en ningún archivo.

## De dónde sale el precio socio

| Proveedor | Columna del PDF | Ejemplo | Precio socio |
|---|---|---|---|
| Price Shoes | `Claves` | `1PS399` | 1399 |
| Pakar | `CLAVE` | `C104P9` | 1049 |

En ambos casos se quitan las letras y se unen los dígitos.

## Los tres precios

Cada renglón de una tabla de incrementos tiene cinco columnas: `desde`, `hasta` y tres porcentajes.

| Columna de la tabla | Price Shoes | Pakar | Ejemplo Pakar Estándar, socio $99 |
|---|---|---|---|
| Tercera | `contado_antes` | `contado_completo` | 99 × 1.40 → **$140** |
| Cuarta | `contado_despues` | `contado_al_recibir` | 99 × 1.48 → **$150** |
| Quinta | `precio_venta` | `precio_en_pagos` | 99 × 1.65 → **$160** |

**La etiqueta que se imprime en el catálogo es la quinta columna.** Es la que se escribe en `fase_2/precios/<lista>.xlsx` como `precio_venta`.

## Las tablas

Viven en el código de cada extractor, y el JSON elige cuál se usa:

| Script | Tabla | Se usa cuando |
|---|---|---|
| `extraer_price.py` | `TABLA_INCREMENTOS` | `"marcar_importados": false` |
| `extraer_price.py` | `TABLA_INCREMENTOS_IMPORTADOS` | `"marcar_importados": true` |
| `extraer_pakar.py` | `TABLA_INCREMENTOS_ESTANDAR` | `"marcar_premium": false` |
| `extraer_pakar.py` | `TABLA_INCREMENTOS_PREMIUM` | `"marcar_premium": true` |

### Cambiar un incremento

1. Edita el porcentaje en la tabla. `0.40` es 40 % sobre el precio socio.
2. Vuelve a extraer la lista para que los precios nuevos lleguen a la Fase 2. Antes, borra de `tabla_<proveedor>.xlsx` los registros de ese catálogo para no duplicarlos.
3. Repite el cambio en las calculadoras locales de las dos máquinas.

Si agregas o quitas un rango, no dejes huecos: un producto fuera de todos los rangos queda sin precio, y el script lo avisa.

## Salidas

`fase_1/salida/tabla_price.xlsx`

```
id | catalogo | temp | pag | marca | corrida | modelo |
contado_antes | contado_despues | precio_venta | version | fecha
```

`fase_1/salida/tabla_pakar.xlsx`

```
id | catalogo | temp | pag | marca | talla | modelo |
contado_completo | contado_al_recibir | precio_en_pagos | fecha
```

- `version` se captura a mano en `config_price.json` (por ejemplo, `"1ra enero"`). Pakar no la usa.
- `marca` (Price Shoes) y `modelo` se leen por celda, con las líneas de la tabla del PDF; el detalle está en `fase_1/comun.py`.
- Si el archivo trae encabezados de un formato anterior, el script reacomoda las filas por nombre de columna antes de agregar las nuevas.

## Panel de campos

`fase_1/config/archivo/panel_extraer_campos.html` es un respaldo visual del JSON de Fase 1: muestra qué claves lleva cada proveedor, qué columna del PDF lee cada una y qué tabla de incrementos se elige.

Está en `archivo/` porque no forma parte del día a día: `config_price.json` y `config_pakar.json` se llenan a mano, como indica `docs/CHECKLIST.md`. El panel sirve para consultar el formato o para generar un JSON completo si alguno se daña.

Con los mismos datos, el panel debe dar el mismo JSON que esos dos archivos. Si se agrega o renombra una clave, hay que actualizarlo.

## Particularidades de Pakar

- **`2 PAGOS` ya no se usa.** Hasta diciembre de 2026 era la base del cálculo, con el nombre `precio_base`. Es el precio que sugiere Pakar: más o menos 40 % arriba del precio socio, y hasta 70 % en algunos accesorios. Nuestra tercera columna se le parece, pero la decide la tabla.
- **Varias tablas por página.** Al final de algunas listas viene "Última actualización de nuestros proveedores", con otro acomodo de columnas. El script se recalibra con cada encabezado `PÁG.` y solo lee las tablas que traen `CLAVE`.
- **Cancelados.** Los productos con `CANCELADO` en lugar de clave se omiten; el log dice cuántos fueron.

## Calculadoras locales

`calculadora_precios_proveedores.ods` es un auxiliar externo para consultar precios en la tienda y no forma parte del pipeline. Usa una copia de estas tablas, con los porcentajes en enteros (`40` = `0.40`).

| | Qué se teclea | Qué hace |
|---|---|---|
| Price Shoes | Precio socio | Aplica la tabla, igual que el script |
| Pakar | `contado_completo` | Devuelve ese mismo precio como Contado Completo, busca el precio socio que le corresponde en la tabla y calcula los otros dos |

En Pakar, el precio tecleado ya viene redondeado. Para recuperar el precio socio real, la calculadora busca solo precios terminados en 9, como el 96 % de los de Pakar. Así, su Precio en Pagos coincide con la etiqueta en 97–98 de cada 100 productos; en el resto varía $10, rara vez $20.

## Otros proveedores

- **Cklass:** pendiente. Se pretende implementar para la temporada Primavera-Verano 2027.
- **Otro:** solo existe en `fase_2/config/configurador.html`, reservado para un proveedor nuevo.
