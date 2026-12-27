# Actulizar extracción e implementación de precios de Proveedores

## Target

Transparentar, limpiar y optimizar la asignación de precios de los productos de nuestros proveedores.

## Antecedentes

Hasta ahora la ingenieria de aplicación de precios se encuentra en:

- `fase_1/extraer_price.py`
- `fase_1/extraer_pakar.py`

A partir de lo que encuentres, hallazgos y contenido significativo vas a crear: `fase_1/docs/PRECIOS.md` para documentar el proceso de extracción y aplicación de preios.

### Proveedores

Este proyecto contempla 4 proveedores: Price Shoes, Pakar, Cklass, Otro.

#### Price Shoes

La variable `claves` que se deduce de `def extraer_claves` es de la cual partimos. Se encuentra oculta en `/home/sonia/boutique_zepeda/pto_montaje/proveedores/Price_Shoes/lista_precios/<categoria>/*.pdf` en el campo `Claves`. `fase_1/extraer_price.py` ya contiene las reglas para extraerla.

Dicho lo anterior `precio_proveedor` si existe pero no se como esta declarada. Con ella se construye `TABLA_INCREMENTOS` y `TABLA_INCREMENTOS_IMPORTADOS`. Los incrementos se aplican sobre esa variable y se reflejan en `fase_1/salida/tabla_price.xlsx`. En `PRECIOS.md` quiero una tabla similar a la siguiente:

| variable (extraer_price.py) | tabla_price.xls |
|-----------------------------|-----------------|
| precio_proveedor (nombre correcto) | oculta   |
| precio_proveedor * (1 + %_1°_incremento ) | conta_antes   | 
| precio_proveedor * (1 + %_2°_incremento ) | conta_despues | 
| precio_proveedor * (1 + %_3°_incremento ) | precio_venta  | 


