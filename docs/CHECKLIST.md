# ✨ Guía de Etiquetado — Boutique Zepeda

## 🗺️ Flujo de Publicación de Catálogos

<div align="center">
  <img src="../imagenes/asset_repo/cover_fases.webp"
       alt="Las tres fases: extraer precios, etiquetar el catálogo y publicar al cliente"
       width="85%"/>
</div>

<br>

| Fase | Empiezas con | Terminas con |
|---|---|---|
| [📋 Fase 1 — Extraer los precios](#-fase-1--extraer-los-precios) | Lista de precios del proveedor (PDF) | `fase_2/precios/<lista_catalogo_temp>.xlsx` |
| [🏷️ Fase 2 — Etiquetar el catálogo](#️-fase-2--etiquetar-el-catálogo) | Catálogo del proveedor + lista de la fase 1 | `fase_2/salidas/<catalogo_temp>.pdf` |
| [📲 Fase 3 — Publicar al cliente](#-fase-3--publicar-al-cliente) | Catálogo etiquetado en su versión final | Catálogo disponible en el sitio web |

> En los comandos, cambia todo lo que está entre `< >` por el nombre real, sin escribir los símbolos `< >`.

---

## Antes de iniciar

🔄 Sincroniza los cambios entre las dos máquinas desde cualquier terminal:

```bash
sube_cambios
```

---

<div align="center">
  <img src="../imagenes/asset_repo/cover_fase1.webp"
       alt="Fase 1 — Extracción de listas de precios"
       width="85%"/>
</div>

## 📋 FASE 1 — Extraer los precios

> **Objetivo:** convertir la lista de precios del proveedor en una tabla con los precios de nuestra tienda.

### Descargar los archivos del proveedor

- [ ] Descargar el _catálogo_ y la _lista de precios_:

  + **Price Shoes**: 👉 https://www.priceshoes.com/ → 📥 Descargar
  + **Pakar**: 📱 app móvil → compartir a WhatsApp → 📥 Descargar
  + **Cklass**: se consiguen por combo, con una sola lista de precios para todos los catálogos.

- [ ] Guardarlos en la carpeta del proveedor, 📁 `~/boutique_zepeda/pto_montaje/proveedores/<Proveedor>/`:

  | Archivo | Carpeta |
  |---|---|
  | Catálogo original | `cat_originales/<temporada>/` |
  | Lista de precios | `lista_precios/<temporada>/` |

<div align="center">
<img src="../imagenes/asset_repo/download00.webp"
     alt="Descarga de catálogos y listas de precios"
     width="85%"/>
</div>

### Preparar los archivos

- [ ] Validar en pantalla 🖥️ que el catálogo y la lista coincidan en `ID`, `páginas` y precio.
- [ ] Copiar la lista a la fase 1 y el catálogo a la fase 2:

```bash
cd ~/boutique_zepeda/pto_montaje/proveedores/<Proveedor>
cp lista_precios/<temporada>/<lista_catalogo_temp>.pdf ~/books-label/fase_1/lista_cruda/
cp cat_originales/<temporada>/<catalogo_temp>.pdf ~/books-label/fase_2/libros/
```

<div align="center">
<img src="../imagenes/asset_repo/download.webp"
     alt="Copia de archivos de boutique_zepeda a books-label"
     width="85%"/>
</div>

### Abrir el proyecto

- [ ] Abrir la carpeta `books-label` en **VSC** y desplegar `fase_1`. Conviene trabajar una fase a la vez:

```
VSC > File > Open Folder > books-label > Open > fase_1
```

<div align="center">
<img src="../imagenes/asset_repo/structure.webp"
     alt="Estructura de carpetas de books-label"
     width="75%"/>
</div>

- [ ] Activar el entorno virtual (`venv`). Para mostrar u ocultar la terminal usa `Ctrl + J`:

```bash
source venv_catalogo/bin/activate
```

- [ ] Comprobar que `fase_1/lista_cruda/<lista_catalogo_temp>.pdf` existe y `venv` está activado.

<br>

<div align="center">
<img src="../imagenes/asset_repo/init_vsc.webp"
     alt="VSC con la lista cargada y el entorno virtual activado"
     width="75%"/>
</div>

### Configurar el JSON

- [ ] Elegir el archivo JSON del proveedor en `fase_1/config/`: `config_price.json` o `config_pakar.json`.

<br>

<div align="center">
<img src="../imagenes/asset_repo/fase_1.webp"
     alt="Archivos de configuración de la fase 1"
     width="85%"/>
</div>

<br>

- [ ] Capturar los parámetros:

<br>

| Parámetro | Qué escribir |
|---|---|
| `catalogo` | Nombre del catálogo |
| `temporada` | Temporada, por ejemplo `OI26` |
| `version` | Solo Price Shoes: versión de la lista, por ejemplo `1ra enero` |
| `pdf_input` | `lista_cruda/<lista_catalogo_temp>.pdf` |
| `excel_output` | `precios/<lista_catalogo_temp>.xlsx` |
| `marcar_importados` | Solo Price Shoes: `true` si el catálogo es de importados; si no, `false` |
| `marcar_premium` | Solo Pakar: `true` si el catálogo es premium; si no, `false` |

<br>

<div align="center">
<img src="../imagenes/asset_repo/fichero_json.webp"
     alt="Parámetros del archivo JSON"
     width="85%"/>
</div>

### Ejecutar la extracción

- [ ] Cerrar `tabla_<proveedor>.xlsx` si está abierta.
- [ ] Ejecutar el programa 🐍 del proveedor:

<br>

**🔵 Price Shoes**

```bash
python3 fase_1/extraer_price.py --config fase_1/config/config_price.json
```

**🟡 Pakar**

```bash
python3 fase_1/extraer_pakar.py --config fase_1/config/config_pakar.json
```

> [!WARNING]
> Si la ejecución se interrumpe o termina a medias, la siguiente puede duplicar registros en
> `tabla_<proveedor>.xlsx`. Antes de repetirla, elimina los registros de la ejecución incompleta
> ([ver cómo](#eliminar-registros-de-la-tabla)).

¿Apareció un 🚨 **ERROR**? Ve a [Si la extracción da error](#-si-la-extracción-da-error).

### Validar el resultado

- [ ] Maximizar la terminal y revisar las métricas. Este es el punto crítico: aquí se sabe si los precios están completos.

<div align="center">
<img src="../imagenes/asset_repo/desviacion.webp"
     alt="Métricas de la extracción en la terminal"
     width="100%"/>
</div>

- [ ] Revisar si hay algún **⚠️ Warning**. Si lo hay, comparar esa página con la lista del proveedor.

> **¿Qué es `desviacion_alerta`?**
>
> El programa no sabe cuántos registros tiene en realidad la lista del proveedor. Lo que hace es
> leer el texto de cada página y acomodarlo según las columnas que le indicamos: `Pag`, `ID`, `Claves`, etc.
>
> Para detectar páginas mal leídas, cuenta los registros de cada una y los compara con el promedio.
> Si una página se aleja demasiado, muestra un **⚠️ Warning**. El parámetro `desviacion_alerta` define
> cuánto es "demasiado": se usan valores como `0.5`, `1.0`, `1.5` o `2.0`, y mientras más bajo sea,
> más sensible es la alerta.
>
> Un Warning no siempre es un error: la última página de una lista, por ejemplo, suele traer menos productos.

### Archivos que se generan

| Archivo | Para qué sirve |
|---|---|
| `fase_2/precios/<lista_catalogo_temp>.xlsx` | Lista de precios que usa la fase 2 |
| `fase_1/salida/tabla_<proveedor>.xlsx` | Historial de precios del proveedor, para consultas |

- [ ] Comprobar que se generó `fase_2/precios/<lista_catalogo_temp>.xlsx`. Con esto **termina la fase 1** 😉.

### ⚡ Consultar la tabla de precios

Las tablas `tabla_price.xlsx` y `tabla_pakar.xlsx` son los precios aplicados a nuestros productos, es información sensible, manéjala como tal.

<div align="center">
<img src="../imagenes/asset_repo/excel.webp"
     alt="Tabla de precios del proveedor"
     width="85%"/>
</div>

Para buscar un `ID`:

  + `Ctrl + Shift + L` → aplicar filtros a los encabezados
  + `Alt + ⬇` → abrir el filtro y buscar el `ID`

> Cierra la tabla antes de la siguiente extracción, para no perder información.

#### Eliminar registros de la tabla

Sirve para quitar duplicados o corregir un error.

1. Colócate en la celda donde inician los registros que vas a eliminar. En este ejemplo son los de `Perfumes00`, que empiezan en `A179`:

     <div align="center">
     <img src="../imagenes/asset_repo/A171.webp"
          alt="Celda donde inician los registros"
          width="70%"/>
     </div>

2. Presiona `Shift + Barra espaciadora` para seleccionar la fila completa:

     <div align="center">
     <img src="../imagenes/asset_repo/fila.webp"
          alt="Fila completa seleccionada"
          width="70%"/>
     </div>

3. Sin soltar `Shift`, selecciona el resto de las filas. Deben verse seleccionadas completas:

     <div align="center">
     <img src="../imagenes/asset_repo/seleccion.webp"
          alt="Todas las filas seleccionadas"
          width="70%"/>
     </div>

4. Presiona `Ctrl + -` (Control y la tecla menos) para eliminarlas, y guarda el archivo.

### 🚨 Si la extracción da error

Algunas listas de Price Shoes o Pakar no siguen el formato habitual: cambian los rótulos, la alineación o las columnas. En esos casos el programa muestra `ERROR`:

<div align="center">
<img src="../imagenes/asset_repo/ERROR.webp"
     alt="Mensaje de error en la extracción"
     width="85%"/>
</div>

Por ahora no hay un procedimiento alterno: el anterior daba precios equivocados y se eliminó. Si te pasa:

1. No borres el PDF de `fase_1/lista_cruda/`.
2. Toma una captura del mensaje completo de la terminal.
3. Avisa a Gabriel. Esa lista es la que hace falta para resolverlo 👉 [Propuesta de contingencia](./PROPUESTA_CONTINGENCIA.md)

---

<div align="center">
<img src="../imagenes/asset_repo/fase_2_cover.webp"
     alt="Fase 2 — Etiquetar el catálogo"
     width="95%"/>
</div>

## 🏷️ FASE 2 — Etiquetar el catálogo

> **Objetivo:** ejecutar el programa y obtener semáforo verde en el catálogo completo.

### Revisar los archivos de entrada

- [ ] En **VSC**, desplegar `fase_2` y comprobar que estén los dos archivos:

| Archivo | De dónde viene |
|---|---|
| `fase_2/precios/<lista_catalogo_temp>.xlsx` | Se generó en la fase 1 |
| `fase_2/libros/<catalogo_temp>.pdf` | Se copió al preparar los archivos de la fase 1 |

<br>

<div align="center">
<img src="../imagenes/asset_repo/fase_2.webp"
     alt="Catálogo y lista de precios en la fase 2"
     width="100%"/>
</div>

<br>

- [ ] Si falta el catálogo, cópialo:

```bash
cp ~/boutique_zepeda/pto_montaje/proveedores/<Proveedor>/cat_originales/<temporada>/<catalogo_temp>.pdf ~/books-label/fase_2/libros/
```

- [ ] Comprobar en la terminal (`Ctrl + J`) que el entorno virtual `venv_catalogo` está activado. Si no lo está activalo con:

```bash
source venv_catalogo/bin/activate
```

### Preparar la configuración

- [ ] Copiar `fase_2/config/config_base.json` con `Ctrl + C` → `Ctrl + V`, desde **VSC** o **Dolphin**.
- [ ] Renombrar la copia con `F2`: `<config_catalogo_temp>.json`
- [ ] Abrir el configurador con doble clic 🖱️:

```
~/books-label/fase_2/config/configurador.html
```

- [ ] Elegir el proveedor del catálogo.

<br>

<div align="center">
<img src="../imagenes/asset_repo/proveedores00.webp"
     alt="Selección del proveedor en el configurador"
     width="100%"/>
</div>

<br>

- [ ] Capturar los archivos de entrada y el de salida.

<br>

<div align="center">
<img src="../imagenes/asset_repo/configurador.webp"
     alt="Archivos de entrada y salida en el configurador"
     width="85%"/>
</div>

<br>

- [ ] Elegir la publicidad del proveedor con el panel de botones.

<div align="center">
<img src="../imagenes/asset_repo/publicidad.webp"
     alt="Panel de publicidad del configurador"
     width="85%"/>
</div>

- [ ] Ajustar, si hace falta, el tamaño y la opacidad del logo o el tamaño del precio.
- [ ] Presionar `Copiar JSON`, en la barra superior, y pegar el resultado en `<config_catalogo_temp>.json`, en VSC.

---

### Etapa 1 de pruebas — Logo y etiquetas

> **Objetivo:** que el logo quede en la parte superior de la portada, alineado con los demás elementos,
> y que el precio aparezca cerca del ID del producto, visible y lo menos encimado posible.

- [ ] Activar el modo prueba con **21 páginas**.
- [ ] Mantener las carátulas en `false` durante esta etapa.
- [ ] Comprobar que el color de la etiqueta sea 🔵 **azul**:

```json
"etiqueta_color_rgb": [0, 0, 1],
```

- [ ] Ejecutar el programa 👇

```bash
python3 fase_2/catalogo_base.py --config fase_2/config/<config_catalogo_temp>.json
```

- [ ] Abrir `fase_2/salidas/<catalogo_temp>.pdf` y verificar que los cambios se vean bien.
- [ ] Si hay que mover algo, ajustar el JSON y volver a ejecutar. En esta etapa es más rápido editarlo directamente en **VSC**.

#### 🚨 Si el catálogo sale en blanco y negro

- [ ] Convertir el catálogo original con el comando de tu máquina. Primero va el que sale en blanco y negro; después, el nombre del nuevo:

**`sonia@envy`**

```bash
pakar_convertir ~/books-label/fase_2/libros/<catalogo_temp>.pdf ~/books-label/fase_2/libros/<catalogo_temp_rgb>.pdf
```

**`gabriel@actuary`**

```bash
pakar_convertir ~/boutique-zepeda/books-label/fase_2/libros/<catalogo_temp>.pdf ~/boutique-zepeda/books-label/fase_2/libros/<catalogo_temp_rgb>.pdf
```

- [ ] Cambiar `pdf_input` en el JSON por `libros/<catalogo_temp_rgb>.pdf` y volver a ejecutar.

---

### Etapa 2 de pruebas — Optimización de lectura

> **Objetivo:** encontrar la combinación de parámetros que detecta más IDs.

- [ ] Mantener activo el modo prueba, con **20 a 30 páginas**.
- [ ] Desactivar la doble pasada durante esta etapa.
- [ ] Probar las combinaciones siguientes; con estas seis es suficiente:

| # | DPI | PSM | Cuándo usarla |
|---|:---:|:---:|---|
| 1 | 200 | 6 | Punto de partida: catálogo limpio |
| 2 | 200 | 11 | IDs dispersos o página completa |
| 3 | 200 | 4 | Catálogo en columnas de texto |
| 4 | 250 | 6 | PDF de baja resolución |
| 5 | 250 | 11 | IDs dispersos con más resolución |
| 6 | 300 | 11 | Máxima resolución: catálogo muy degradado |

- [ ] Anotar el número de **Etiquetas** que muestra la terminal en cada prueba. Ese es el dato clave, no el porcentaje.

**Última prueba antes de aplicar la doble pasada**

- [ ] Con la mejor combinación de `dpi` y `psm`, probar a subir `contraste` y `nitidez`. No garantiza una mejora:

| Parámetro | Valor inicial | Valor de prueba |
|---|:---:|:---:|
| `contraste` | 2.5 | 3.0 |
| `nitidez` | 2.0 | 2.5 |

---

### Etiquetado final

> **Objetivo:** procesar el catálogo completo con la configuración ganadora.

- [ ] Colocar las carátulas en su posición definitiva:

```json
"presentaciones": [
    {"path": "../imagenes/logos/portada_01.pdf", "posicion": 2},
    {"path": "../imagenes/logos/portada_02.pdf", "posicion": 3},
    {"path": "../imagenes/logos/portada_03.pdf", "posicion": 4},
    {"path": "../imagenes/logos/portada_04.pdf", "posicion": 5},
    {"path": "../imagenes/logos/portada_05.pdf", "posicion": -1}
]
```

> `2` = segunda página · `-1` = última página · `false` = desactivada

- [ ] Desactivar el modo prueba y activar la doble pasada:

```json
"paginas_prueba": false,
"ocr_doble_pasada": true
```

- [ ] Ejecutar el programa:

```bash
python3 fase_2/catalogo_base.py --config fase_2/config/<config_catalogo_temp>.json
```

### Leer el semáforo

| Resultado | Acción |
|-----------|--------|
| 🟢 **VERDE** — 85 % o más | Revisar el PDF visualmente; está listo para publicar |
| 🟡 **AMARILLO** — 65 % a 84 % | Se puede publicar si ya se probaron todas las combinaciones |
| 🔴 **ROJO** — menos de 65 % | No publicar; revisarlo con Gabriel |

- [ ] Con el catálogo revisado y aprobado, **termina la fase 2** 🎉.

---

<div align="center">
  <img src="../imagenes/asset_repo/cover_fase3.webp"
       alt="Fase 3 — Publicar al cliente"
       width="85%"/>
</div>

## 📲 FASE 3 — Publicar al cliente

> **Objetivo:** que el cliente encuentre el catálogo en nuestro sitio y lo descargue con un clic.
>
> 🌐 **Sitio oficial:** https://boutique-zepeda.vercel.app/catalogos

Esta fase sube el PDF a internet, comprueba que el enlace funcione y actualiza la tarjeta del catálogo en el sitio. No mueve ni borra tus archivos.

### Guardar la versión final

`fase_2/salidas/` contiene las pruebas y las versiones finales. Solo se publica la versión final.

- [ ] Mover el PDF final a la carpeta de su proveedor y temporada:

```bash
mv ~/books-label/fase_2/salidas/<catalogo_temp>.pdf ~/boutique_zepeda/pto_montaje/proveedores/<Proveedor>/cat_precios/<temporada>/
```

> [!NOTE]
> La carpeta importa: de ahí el programa toma el proveedor y la temporada.
> Por ejemplo: `Price_Shoes/cat_precios/oi26/`, `Price_Shoes/cat_precios/importados/` o `Pakar/cat_precios/premium/oi26/`.
> En el sitio, la temporada es la subcategoría donde aparece el catálogo.

<br>

<div align="center">
<img src="../imagenes/asset_repo/cat-final.webp"
     alt="Boutique Zepeda — Taller de Etiquetado"
     width="95%"/>
</div>

<br>

### Publicar el catálogo

- [ ] Traer la última versión del sitio:

```bash
git -C ~/GitHub/boutique-zepeda-site pull
```

- [ ] Ejecutar el programa:

```bash
cd ~/books-label
python3 fase_3/publicar.py ~/boutique_zepeda/pto_montaje/proveedores/<Proveedor>/cat_precios/<temporada>/<catalogo_temp>.pdf
```

- [ ] Responder las preguntas. `Enter` acepta lo que aparece entre corchetes `[ ]`:

| Pregunta | Qué responder |
|---|---|
| **Proveedor** | El número de la lista |
| **Temporada** | El número de la lista. Si la portada del catálogo dice otra, manda la portada |
| **Categoría** | El nombre que verá el cliente, por ejemplo `Botas` |

> Para reemplazar un catálogo que ya está en el sitio, elige su misma temporada y escribe la categoría tal como aparece en pantalla.
> La misma categoría en otra temporada es otra tarjeta: la anterior no se quita sola.
> Si escribes un nombre nuevo, se crea otra tarjeta.

- [ ] Revisar el resumen y responder `s` para publicar.
- [ ] Esperar el mensaje **✅ Catálogo subido y tarjeta actualizada**. Los catálogos pesados tardan varios minutos; no cierres la terminal.

¿Hay más catálogos? Repite estos pasos con cada uno y continúa cuando termines con todos.

### Actualizar el sitio

El PDF ya está en internet, pero el cliente verá el cambio hasta que se actualice el sitio:

```bash
cd ~/GitHub/boutique-zepeda-site
git add CATALOGOS
git commit -m "Catálogos: <proveedor> <categoría>"
git push
```

- [ ] Esperar un par de minutos y abrir 👉 https://boutique-zepeda.vercel.app/catalogos
- [ ] Comprobar que la tarjeta esté en su temporada y muestre la portada y la categoría correctas.
- [ ] Presionar **Descargar PDF** y abrir el archivo, de preferencia desde el celular.

### Otras tareas

| Quiero… | Cómo |
|---|---|
| Ver qué haría el programa, sin publicar | Agregar `--simular` al final del comando |
| Corregir un catálogo ya publicado | Publicarlo otra vez con la misma categoría y temporada. El PDF se reemplaza y el enlace no cambia |
| Cambiar la portada por la primera página del PDF | Agregar `--portada` al final del comando |
| Agregar una temporada nueva | Copiar una línea de `temporadas` en `fase_3/config/config_publicar.json` y editarla. Avisar a Gabriel para darle su lugar en el sitio |

### 🚨 Si algo falla al publicar

| Mensaje | Qué hacer |
|---|---|
| `Falta gh` o `gh no tiene una sesión válida` | Repetir [Preparar la máquina](../fase_2/docs/SETUP.md#preparar-la-máquina-para-la-fase-3-solo-la-primera-vez) |
| `Este PDF no está en cat_precios/` | Mover el PDF final a su carpeta y volver a ejecutar |
| `El sitio tiene cambios en GitHub sin bajar` | Ejecutar el comando `git … pull` que aparece en pantalla |
| `Falló la subida` o `El enlace no quedó bien` | Revisar el internet y repetir el mismo comando |
| `no tiene permiso de escritura` | Avisar a Gabriel |

### Compartir en WhatsApp Business

El enlace siempre es el mismo, así que el artículo se crea una sola vez por catálogo.

- [ ] Capturar 10 recortes del catálogo con **Flameshot** y guardarlos como `1.png`, `2.png`, …, `10.png`.
- [ ] En **WhatsApp Business Desktop**: `Herramientas > Catálogo > Añadir artículo nuevo`
- [ ] Cargar las 10 capturas y completar los campos:

  - **Nombre:** nombre del catálogo o proveedor
  - **Descripción:**
    ```
    Da clic en el enlace 👇, elige tu catálogo y presiona Descargar PDF. ✅ Revisa tu carpeta de descargas.
    ```
  - **Enlace:** `https://boutique-zepeda.vercel.app/catalogos`

- [ ] Presionar **Guardar**. Con esto **termina la fase 3** 🚀.

> **WhatsApp Business en el celular**
>
> Si la aplicación de escritorio falla, usa el celular Android. Las imágenes enviadas están en:
> ```
> Almacenamiento interno > Android > media > com.whatsapp > WhatsApp > Media > WhatsApp Images > Sent
> ```

---

## 🆘 ¿Qué hago si el resultado no es el esperado?

```
¿La extracción, el semáforo o la publicación no salieron bien?
                          ↓
      Revisar la terminal: ¿el mensaje es claro?
            ↙                            ↘
           Sí                             No
           ↓                               ↓
   Corregir el JSON o el          Copiar el mensaje completo
   archivo y reintentar           y compartirlo con Gabriel
```

> El proceso está diseñado para acompañarte en cada paso.
> Cualquier duda es válida: consultar siempre es la decisión correcta.

---

## 🔄 Al terminar el día

Ejecuta `sube_cambios` **antes de empezar** y **al terminar**, desde **Tilix** o la terminal de VSC:

```bash
sube_cambios
```

| Mensaje | Qué significa |
|---|---|
| ✅ `Sync completado` | Todo está guardado y compartido |
| 📌 `Conflicto en … se conserva la versión de envy` | Las dos máquinas cambiaron el mismo archivo. Ya quedó resuelto; no hay que hacer nada |
| ❌ `Sin conexión con GitHub` | Revisar el internet y volver a ejecutarlo |
| ❌ `GitHub no aceptó la subida` | Los cambios siguen guardados en la máquina. Avisar a Gabriel |

> `sube_cambios` solo sincroniza `books-label`. El sitio web se actualiza con los pasos de la fase 3.

---

*Última revisión: diciembre de 2026 · books-label*
