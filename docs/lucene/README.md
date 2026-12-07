# Lucene · Proyecto II

La colección del proyecto está en inglés. El arañador activo aporta textos de HTML y PDF. El constructor de Lucene ya funciona con documentos previamente normalizados en JSONL y calcula los datos necesarios para la búsqueda temática por coseno.

| Documento | Contenido |
| --- | --- |
| [Informe Integración-ProyectoII](Integracion-ProyectoII.md) | Portada, diseño, flujo, normalización, estadísticas y estructura del índice |
| [Diseño y plan de implementación](diseno.md) | Contrato común, decisiones, alcance de cada paso y pruebas de aceptación |
| [Matemáticas con un ejemplo](matematicas.md) | TF, DF, IDF, norma L2, consulta y puntaje de coseno |
| [Constructor línea por línea](constructor-linea-por-linea.md) | Recorrido desde una fila JSONL hasta la publicación del índice |
| [Consulta paso a paso](consulta-pasos.md) | Apertura del índice, conteo de TF, cálculo de IDF y normalización de la consulta, con código por líneas y pruebas |
| [Colección real paso a paso](coleccion-pasos.md) | Exportación del inventario y copia verificada de textos en inglés |
| [Medición de los tres perfiles](mediciones.md) | Comando, método de medición y explicación del código por líneas |
| [Ejecución del módulo](../../indexadores/lucene/README.md) | Comando con Java y Maven |
| [Decisiones compartidas](../decisiones-tomadas.md) | Reglas que comparten Lucene y el índice binario propio |

## Bitácora

| Avance | Estado y comprobación |
| --- | --- |
| Constructor de Lucene | Implementado. Se probó con entradas válidas, una fila sin términos, una entrada inválida y un destino existente. |
| Cálculo TF-IDF | Implementado. El corpus de tres documentos se ejecutó con Maven y produjo los DF, IDF y normas esperados. |
| Consulta temática · Paso 1 | Implementado y probado con Java 21 y Maven. El índice abre y la consulta `patch patch linux` devuelve las TF 2 y 1. Cada contador se obtiene desde los argumentos de la consulta. |
| Consulta temática · Paso 2 | Implementado y probado con Java 21 y Maven. Los pesos normalizados coinciden con el cálculo manual. El paso 3 usa el vector para recuperar documentos. |
| Consulta temática · Paso 3 | Implementado y probado con Java 21 y Maven. Los tres puntajes del corpus coinciden con la fórmula y los empates usan ID ascendente. |
| Consulta temática · Paso 4 | Paginación probada con 52 coincidencias, orden por ID y máximo de 50 resultados. |
| Consulta por códigos · Paso 5 | Probadas coincidencia exacta, prioridad de ficha y consulta mixta con intersección de códigos. |
| Inventario | Exportador implementado. Congela los textos vigentes y registra los duplicados. |
| Normalizador común · Perfil A | Probado con una instantánea de un texto en inglés. Lucene construyó el índice a partir de su JSONL. Los perfiles B y C también cuentan con pruebas pequeñas. |
| Consulta en inglés · Perfil A | Probada desde el texto de la consulta hasta el resultado de Lucene, usando la misma normalización de los documentos. |
| Construcción mediante INI | Probada con Java 21. El índice del perfil A coincide con la salida de los pasos manuales. |
| Perfil B · Stopwords | Filtro implementado y probado con texto inglés. La cadena completa está integrada en el paso 6. |
| Perfil B · Lematización | Construcción y consulta probadas con WordNet 3.0, Java 21 y Maven. Una consulta con `fail` recuperó un documento con `failed`. |
| Perfil C · Tesauro | Construcción y consulta probadas con variantes inglesas y coincidencia más larga. |
| Corridas sobre los tres perfiles | Doce construcciones verificadas con 2 478 textos locales únicos. También se verificaron los tres índices sobre 1 934 textos con metadatos recuperados, incluidas las búsquedas exacta y mixta. Se completó además una corrida desde el PostgreSQL activo con 90 textos únicos que ya están empaquetados para una comparación reproducible. La comparación con el binario y la verificación de los 10 GB quedan pendientes. |

Cada avance de código tendrá una entrada en esta bitácora con su objetivo, el enlace a la explicación por líneas, el comando de prueba, el resultado esperado y el resultado observado. Si un cambio desplaza líneas, se actualizará la guía correspondiente.

La implementación de Lucene quedó completa. La validación final comprobó las doce construcciones de la instantánea de PostgreSQL y las consultas de los perfiles A, B y C. [Detalle de la validación](mediciones.md#cierre-de-la-validación-de-lucene)
