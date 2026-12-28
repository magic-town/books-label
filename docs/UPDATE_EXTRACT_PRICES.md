# Actualizar extracción e implementación de precios de Proveedores

## Target

Transparentar, limpiar y optimizar la asignación de precios de los productos de nuestros proveedores.

## RED

La digitilización de Boutique Zepeda y en este caso los precios se llevan a cabo en un par de computadoras:

- `sonia@envy`
- `gabriel@actuary`

Ambas conectadas por ssh sin contraseña, en este documente se hace referencia a las particularidades en el flujo de trabajo.

## Antecedentes

Hasta ahora la ingenieria de aplicación de precios se encuentra en:

- @fase_1/extraer_price.py
- @fase_1/extraer_pakar.py

A partir de lo que encuentres, hallazgos y contenido significativo vas a crear: @fase_1/docs/PRECIOS.md para documentar el proceso de extracción y aplicación de precios. La estructura del documento no esta definida, tu la vas a deducir una vez que los cambios pasen las pruebas y el flujo sea el deseado.

### Proveedores

Este proyecto contempla 4 proveedores: Price Shoes, Pakar, Cklass, Otro.

#### Price Shoes

La variable `claves` que se deduce de `def extraer_claves()` de la cual partimos, se encuentra oculta en `fase_1/lista_cruda/*.pdf` del campo `Claves`.

Para deducir `contado_antes`, `contado_despues`, `precio_venta` de `fase_1/salida/tabla_price.xlsx` no se ocupa algo más que la extracción de `claves` ya hecha con la función comentada.

**Nueva regla**: La `TABLA_INCREMENTOS` Y `TABLA_INCREMENTOS_IMPORTADOS` están clonadas en @/home/sonia/boutique_zepeda/calculadora_precios_proveedores.ods y @/home/gabriel/puerto-sonia/calculadora_precios_proveedores.ods al día de hoy estan alineadas salvo detalles de diseño. La regla es que cada que CLAUDE CODE note un cambio en git respecto de @fase_1/extraer_price.py y en particular de las tablas comentadas, debe de sugerir el cambio en los ficheros locales de la red.

#### Pakar

La variable `precio_socio` se deduce de `CLAVES` de los ficheros @fase_1/lista_cruda/*.pdf

A diferencia de Price Shoes, en Pakar para el cálculo de `contado_completo`, `contado_al_recibir` y `precio_en_pagos` no se parte de `precio_socio` si no de `precio_base`. Esta situación se modifica y se detalla más adelante en la sección de cambios.

**Nueva regla**: Es la misma de Price Shoes. Pakar tiene una implementacion de cálculo de precios en las calculadoras locales en `sonia` y `gabriel`, en los mismpo ficheros antes comentados-

#### Cklass

La ingenieria para el cálculo de precios de este proveedor esta pendiente, toda la trazabilidad no es posible implementarla. Queda en status "Pendiente". Aún así es garantía que para la próxima temporada Primavera-Verano 2027 se pretende implementarla, por lo que los espacios asignados en el proyecto se conservan.

#### Otros

Solo existe en @fase_2/config/configurador.html no tiene mayor implicación, se conserva para el caso que exista un proveedor nuevo.

## Cambios en `books-labels`

### Price Shoes

#### Precios

Se conserva el mismo flujo, cuando se necesite hacer algún cambio de precios, se hace manualmente en `TABLA_INCREMENTOS` Y `TABLA_INCREMENTOS_IMPORTADOS` para que se refleje en los porcentajes aplicados a `contado_antes`, `contado_despues`, `precio_venta` como ya funciona actualmente. El cambio debe verse reflejado en las calculadoras locales ya comnetadas, **no** es una tarea propia del pipeline de books-label (CHECKLIST.md). En esta iteración se hará la implementación en local, pero insito que su documentación no es propia de este proyecto, es una auxiliar externo.

#### Extracción para `tabla_price.xlsx`

Extracción actual:

```python
COLUMNAS_STD = [
    "id", "catalogo", "temp", "pag", "marca", "corrida",
    "contado_antes", "contado_despues", "precio_venta",
    "fecha",
]
```

Se agregan 2 campos, el primero se extrae directamente de `fase_1/lista_cruda/*.pdf`. El campo `Modelo` se extrae del pdf y se agrega a @fase_1/salida/tabla_price.xlsx como `modelo`

El segundo campo se agrega a mano en @fase_1/config/config_price.json como `version` quedando de la siguiente manera:

```json
"catalogo": "Ofertas Licencias",
"temporada": "OI26",
"version": "1ra enero"
```

Estracción nueva en @fase_1/salida/tabla_price.xlsx es:

```python
COLUMNAS_STD = [
    "id", "catalogo", "temp", "pag", "marca", "corrida", 
    "modelo", "contado_antes", "contado_despues", "precio_venta", "version"
    "fecha",
]
```

### Pakar

#### Precios

Aqui hay que separar lo que vive en `books-label` y lo que vive en las calculadoras locales @/home/sonia/boutique_zepeda/calculadora_precios_proveedores.ods y @/home/gabriel/puerto-sonia/calculadora_precios_proveedores.ods, en adelante me referire a ellas como `calculadoras locales` . Por que el ajuste correcto no lo tengo claro, te comparto la necesidad a implementar y tu decides el flujo y la corrección.

Las tablas actuales `TABLA_INCREMENTOS_ESTANDAR` y `TABLA_INCREMENTOS_PREMIUM` parten de `precio_base` y desde ahi tengo conflictos, lo correcto es que partiera de `precio_socio` pero vamos por partes.

Revise @fase_1/extraer_pakar.py y no encuentro si `precio_base = 2 PAGO` que se encuentra en @fase_1/lista_cr1uda/*.pdf o es `precio_base = precio_socio * (1 + .4)` por que ambos precios coinciden, no exactamente, pero la diferencia es pequeña.

Entonces tengo 2 escenarios, para etiquetar los catalogos en `books-label` quiero partir de un porcentaje aplicado a `precio_socio` equivalente a Price Shoes, pero en las calculadoras locales conservar el calculo a partir de un `precio_base` pero que este ahora dependa de los ajustes que haga a `precio_socio`.

**¿Que tabla definitiva debe existir?**. Para @fase_1/extraer_pakar.py se elimina `precio_base` como punto de referencia y se sustituye por `precio_socio` extrayendose de la misma manera que ya se hace, del campo `CLAVE` de @fase_1/lista_cruda/*.pdf y quedando oculto en @fase_1/salida/tabla_pakar.xlsx, el script lo reescribes de manera limpia, optima y correcta alineado el flujo del proyecto.

**Incrementos en tablas**. Aplica los mismos incrementos que hoy existen, es decir, si consideramos que `precio_base = 2 Pago`. Entonces por ejemplo:

```pyhton
TABLA_INCREMENTOS_ESTANDAR = [
    RangoIncremento(0,    199,  0.01, 0.06, 0.18),
```

Cambiaria a:

```pyhton
TABLA_INCREMENTOS_ESTANDAR = [
    RangoIncremento(0,    199,  0.40, 0.48, 0.65),
```

**Calculadoras locales**

Contado Completo = Tercera columna de las TABLAS de @fase_1/extraer_pakar.py
Contado al recibir = el porcentaje que incrementa `precio_socio` en la cuarta columna pero aplicado sobre contado completo, es decir, como estaba antes.

El punto sutil es que en el input de la calculadora local, el cuadro de texto donde uno ingresa el precio, el usuario **no va a capturar** el precio socio, **lo que captura es** el `contado_completo` que corresponde a la tercera columna de las TABLAS en @fase_1/extraer_pakar.py

En otras palabras, el usuario ingresa `2 PAGO` en la caja de texto numerico y la calculadora devuelve el equivalente a los precios de sus tablas de @fase_1/extraer_pakar.py para los tres campos: `Contado Completo`, `Contado al Recibir`, `Precio en Pago`.

**Ejemplo puntual ya con redondeo**

**En books-labels**

precio_socio = $100
contado_completo = $140 
contado al recibir = $148 
precio_en_pago = $165

**En calculadora local**

Ingresa precio: $140
Contado completo: $140
Contado al recibir: $148
Precio en pagos: $165

Es el mismo producto con el mismo precio socio, solo que la calculadora partia de `contado_completo=2 PAGO` ahora cambia a lo que este declarado en la tercera columna de las TABLAS que corresponde a `contado_completo` de @fase_1/salida/tabla_pakar.xlsx

#### Extracción para `tabla_pakar.xlsx`

Se agrega el campo `MODELO` de @fase_1/lista_cruda/*.pdf como `modelo` en @fase_1/salida/tabla_pakar.xlsx

Los rotulos en la nueva tabla @fase_1/salida/tabla_pakar.xlsx quedan:

```python
COLUMNAS_STD = ["id", "catalogo", "temp", "pag", "marca", "talla", "modelo"
                "contado_completo", "contado_al_recibir", "precio_en_pagos", "fecha"]
```

La variable `version` no existe para este proveedor.

### Cklass, Otros

Sin cambios.


