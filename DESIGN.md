# Diseño del pipeline

Este documento cuenta **qué hace** el proyecto, **por qué** se tomaron ciertas decisiones y **qué limitaciones** tiene.

---

## 1. Qué datos entran y qué sale

### Entradas

Todo vive en carpetas bajo `data/`. Cada carpeta de batch (por ejemplo `batch_1`, `batch_2`) debe traer tres cosas:

- **Entrevistas:** un archivo JSON con conversaciones y datos básicos de cada entrevista.
- **Notas de sesión:** un CSV con lo que anotaron los investigadores durante o después de las sesiones.
- **Backlog:** un JSON con features o iniciativas del producto (título, estado, prioridad, área, etc.).

El programa **descubre solo** las carpetas que traen esos tres archivos con el nombre esperado.

### Qué se genera al final

Un solo archivo: **`product_intelligence_reports.json`**.

Ahí, por cada **área de producto** (facturación, reportes, login, etc.), tienes un resumen con:

- Cuánto se habló de esa área en **entrevistas** y en **notas**.
- Cómo se reparte el **tono** (positivo, negativo, neutral, mixto) según lo que anotaron en las notas.
- Algunos **temas**, **dolores** y **pedidos de funcionalidad** tomados de las notas (solo unos cuantos ejemplos por área).
- Qué ítems del **backlog** caen en esa área.
- **Gaps:** señales de investigación en esa área pero **sin** ítems de backlog asociados (una forma rápida de ver “ruido de usuario sin trabajo planificado”).

---

## 2. Cómo está repartido el código (a grandes rasgos)

En la carpeta `src/` hay varias piezas pequeñas, cada una con un rol claro:

- **Cargar batches:** lee los archivos de cada carpeta de batch.
- **Limpiar notas:** arregla detalles típicos de datos “sucios” (mayúsculas, espacios, fechas raras, tipos de nota mal escritos).
- **Clasificar por área:** decide a qué área de producto pertenece un texto o una etiqueta.
- **Armar el reporte:** junta conteos, ejemplos y backlog por área.
- **Proceso principal:** orquesta todo, guarda el JSON y puede correr en modo **completo** o **incremental** (más abajo).

La idea es que sea **fácil de seguir** y de cambiar a futuro, sin montar una infraestructura enorme.

---

## 3. Calidad de datos

### Notas en CSV

La gente escribe distinto: a veces “Insight”, a veces “insigth”, a veces “pain point” con guiones o espacios.  
El limpiador **unifica** eso para que al agrupar por tipo de nota no se rompa todo.

Las fechas mal escritas **no tumban** el proceso: si una fecha no se entiende, queda vacía y se sigue.

Si falta el tag de área en una nota, se marca como **desconocido** y luego el clasificador intenta sacar el área del **texto** de la nota.

### Entrevistas

Si el investigador ya marcó en qué áreas se habló, **nos apoyamos en eso** (es rápido y respeta su criterio).

Si no viene marcado, el programa **busca palabras clave** en la transcripción para sugerir áreas. No “entiende” el lenguaje como una persona; solo detecta palabras que coinciden con listas que definimos.

### Backlog

Las áreas del backlog a veces vienen con nombres distintos para lo mismo.  
Se aplican **reglas simples de nombres** (mayúsculas, guiones, sinónimos obvios) para que coincidan con las mismas áreas que usamos en investigación.

---

## 4. “IA” en este proyecto

### Lo que hacemos hoy

En la práctica es un **clasificador por reglas**: listas de palabras asociadas a cada área de producto.  
Si el texto contiene alguna de esas palabras, se considera que habla de esa área. Si no encaja en nada, va a **desconocido**.

**No** entrenamos un modelo con datos históricos. **No** llamamos a un modelo grande de lenguaje (tipo ChatGPT). Es algo **transparente** y **simple**.

### Por qué nos sirve para este ejercicio

- Se puede **explicar** cómo se llegó a cada etiqueta.
- Corre **rápido** en una laptop normal.
- No depende de APIs externas ni de GPUs.

Un paso natural “versión 2” sería: **mantener reglas** para lo obvio y usar algo más potente **solo** cuando el resultado sea “desconocido” o poco claro.

---

## 5. Procesamiento incremental (batch nuevo sin rehacer el viejo)

Cómo lo resolvemos aquí, en palabras simples:

1. Hay un archivo pequeño **`.pipeline_state.json`** en la raíz del repo que guarda **qué carpetas de batch ya se procesaron**.
2. Si corres con **`--incremental`**, el programa **solo lee** los batches que **aún no** están en esa lista.
3. Los resultados nuevos se **mezclan** con el `product_intelligence_reports.json` que ya existía (sumando conteos, juntando sentimientos, evitando duplicar lo mismo del backlog cuando se puede).
4. Si corres con **`--all`**, se considera una corrida **completa**: se vuelven a procesar **todos** los batches que encuentre y se actualiza el estado con todos ellos.

**Importante:** el modo incremental solo tiene sentido si **primero** ya generaste un reporte (por ejemplo con `--all`, o una primera corrida completa) y **después** agregas una carpeta nueva de batch. Si siempre corres “todo completo” sin `--incremental`, volverás a leer y reclasificar todos los batches en cada ejecución.

Ejemplo de uso (desde la carpeta `src/`):

```bash
python process_data.py --all
python process_data.py --incremental
```

---

## 6. Limitaciones y qué mejoraría con más tiempo

### Limitaciones reales

- Las reglas por palabras pueden **equivocarse**: una palabra corta puede aparecer dentro de otra palabra sin relación.
- Si una misma palabra clave sirve para dos áreas, el orden de las reglas **influye** en el resultado.
- Mucho “desconocido” suele significar: **falta vocabulario** en las listas o el lenguaje del usuario no encaja en las categorías actuales.

### Mejoras naturales

- Mejorar las listas de palabras y usar límites de palabra completa donde haga falta.
- Añadir una capa “inteligente” solo para los casos difíciles (por ejemplo LLM o modelo entrenado).
- Más pruebas automáticas para no romper el formato del JSON al cambiar cosas.
- Explicar mejor en pantalla qué batches se procesaron y cuáles se saltaron.

---

## Resumen

El proyecto toma investigación dispersa (entrevistas, notas, backlog) y la **ordena por áreas de producto** con reglas claras. El reporte final ayuda a ver **volumen**, **tono**, **temas**, **dolores**, **pedidos**, **backlog** y **huecos**.

También incluye un modo **incremental** para que los batches nuevos se integren **sin re-leer ni re-clasificar** los batches viejos, siempre que uses la bandera adecuada y mantengas el archivo de estado.
