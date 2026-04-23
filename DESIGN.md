Este documento describe como esta estructurado el pipeline actual, como se maneja la calidad de datos.

---

## 1. Modelo de datos y arquitectura

### Fuentes (entradas)

| Fuente | Ruta | En memoria |
|--------|---------|------------|
| Entrevistas | `data/<batch>/interview_transcripts.json` | `list[dict]` (objetos JSON con metadata + `transcript`, opcional `product_areas_discussed`) |
| Notas de sesion | `data/<batch>/session_notes.csv` | `pandas.DataFrame` (una fila por nota) |
| Backlog | `data/<batch>/product_backlog.json` | `list[dict]` (features con `product_area`, `title`, `status`, `priority`, ...) |

Los batches son carpetas bajo `data/` (`batch_1`, `batch_2`). El sistema carga ambos batches, concatena entrevistas y backlog, y concatena las notas limpias.

### Campos derivados

- **Entrevistas:** cada item recibe `classified_areas: list[str]` — areas de producto normalizadas usadas para conteo y reportes.
- **Notas:** despues de limpiar, cada fila recibe `classified_areas` de la misma forma.
- **Taxonomia:** la union de todas las areas vistas en entrevistas y notas clasificadas, ordenada (`build_taxonomy`). La clasificación `unknown` se conserva para diagnostico pero se **excluye** de los reportes por area.

### Salidas

- **`product_intelligence_reports.json`:** mapa `product_area -> report`, donde cada reporte incluye volumenes (entrevistas / notas / total), conteos de sentimiento desde notas, ejemplos de temas / pain points / feature requests (limitados a cinco strings cada uno), segmento de backlog (title / status / priority), y **gaps**.

### Distribucion de codigo

Las responsabilidades se separan en clases pequeñas dentro de `src/` para que el flujo sea facil de seguir sin agregar complejidad de despliegue:

- **`ResearchBatchLoader`** — Para el proceso de los batch; mantiene rutas y parseo JSON/CSV en un solo lugar.
- **`SessionNotesCleaner`** — Normaliza los datos (nombres de columnas, tipos en `note_type`, fechas, tags faltantes).
- **`TaxonomyClassifier`** — Incluye listado de palabras para su clasificación
- **`IntelligenceReportBuilder`** — Encargado del resultado final (clasificar filas / entrevistas) y en generar la data en un formato del JSON.
- **`process_data.main()`** — Proceso principal encargado de procesar los datos.

La clasificacion se centraliza en `taxonomy_classifier.py` y es consumida directamente por el constructor de reportes.

---

## 2. Calidad de datos 

### Notas tabulares (`session_notes.csv`)

- **Nombres de columnas:** se hace `strip` y lowercase para que el codigo sea sensible de mayusculas/minusculas.
- **`note_type`:** se normaliza a lowercase; reemplazos explicitos para tipos y variantes comunes (`insigth` -> `insight`, `pain point` / `pain-point` -> `pain_point`) para que el agrupamiento en temas / pain points / feature requests sea estable.
- **`created_at`:** se parsea con `errors="coerce"` para que strings invalidos queden como `NaT` en vez de romper el pipeline.
- **`product_area_tag`:** los faltantes se rellenan con `unknown`, luego lowercase/strip para que "empty" y "Unknown" se comporten de forma consistente.

### Entrevistas 

- Cuando **`product_areas_discussed`** existe y no esta vacio, **confiamos en los tags del researcher** tras normalizacion.
- Cuando falta o viene vacio, hacemos **fallback a reglas por keywords** sobre el `transcript`.

### Backlog y nombres de area

- Los strings de `product_area` pasan por el mismo **mapa de normalizacion / alias** que los tags de research, para alinear el backlog con las areas derivadas de investigacion cuando sea posible. Las etiquetas no reconocidas mapean a `unknown`.

## 3. Enfoque de IA / ML

### Lo que usamos hoy

**Matching deterministico por keyword / substring** sobre una taxonomia fija de producto (`TaxonomyClassifier.TAXONOMY`). Para cada area, hay una lista de keywords; si alguna keyword aparece como substring del texto normalizado, esa area se activa. Si no hay match, el artefacto se etiqueta como **`unknown`**.

Esto **no** es un modelo entrenado y **no** es una llamada a LLM.

### Por que esta eleccion

- **Explicabilidad:** cada etiqueta se puede rastrear a una regla.
- **Velocidad:** procesar batches con cientos de notas y decenas de entrevistas es practicamente instantaneo en una laptop.

## 4. Limitaciones conocidas y siguientes pasos

### Limitaciones de producto / research

- **Falsos positivos por substring:** por ejemplo, palabras cortas pueden aparecer dentro de palabras no relacionadas segun el vocabulario (mitigacion: limites de palabra o match).
- **Ambiguedad y solapamiento:** "dashboard" aparece tanto en `reporting` como en `mobile` en la lista de keywords; en esa pasada gana la primera area que haga match segun el orden de iteracion (el enfoque multi-label se puede mejorar).
- **Clasificación `unknown`:** un volumen alto de `unknown` indica taxonomia o reglas incompletas; hoy se muestra en el print de taxonomia unificada pero no se expande una seccion dedicada en el reporte.


## Resumen

El pipeline prioriza **claridad y mantenibilidad**: clases pequeñas, normalizacion explicita y un clasificador por reglas acorde a la escala del ejercicio. La principal brecha frente a un sistema ideal de produccion es el **procesamiento incremental** y un **NLP mas rico**; ambos son extensiones directas una vez estabilizados los agregados base y la forma del reporte.
