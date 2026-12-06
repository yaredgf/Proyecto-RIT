# Medir los tres perfiles de Lucene

La medición recibe una instantánea común, el archivo de WordNet 3.0 y un directorio nuevo. El programa ejecuta un calentamiento por perfil y tres rondas medidas. Las rondas rotan el orden de los perfiles para que cada perfil ocupe una vez cada posición.

```bash
python3 indexadores/medir_lucene.py \
  /ruta/instantanea/inventario.jsonl \
  /ruta/WordNet-3.0.tar.gz \
  /ruta/mediciones-lucene
```

Se requiere Python 3.11 o posterior, Linux con `/proc`, Maven y Java 21. Use la misma instantánea, equipo y condiciones al medir el índice propio. Cada corrida conserva su configuración, su índice y su registro de construcción. La carpeta de salida contiene `mediciones.json`.

## Código por líneas

| Líneas de medir_lucene.py | Qué hacen |
| --- | --- |
| 1–10 | Describen el programa e importan herramientas para argumentos, configuración, procesos, rutas, estadísticas y tiempo. |
| 12–13 | Localizan el constructor y fijan la espera de 50 ms entre muestras. |
| 16–20 | Inicializan una lista de procesos pendientes y preparan la ruta Linux de cada proceso. |
| 21–35 | Leen `VmRSS`, suman la memoria residente y agregan los hijos de las tareas. Si un proceso termina durante el muestreo, continúan con los demás. |
| 37–46 | Crean un directorio por corrida y escriben un INI con la misma entrada y una salida nueva. |
| 48–52 | Preparan la carpeta temporal y los acumuladores de tiempo, memoria y espacio. |
| 53–63 | Ejecutan el constructor, guardan su salida, toman muestras y detienen la medición cuando termina. Si falla, indican el registro donde se puede ver el error. |
| 65–74 | Cuentan términos y pares término-documento. Sumar los DF equivale a contar una vez cada par. Cuentan documentos sin términos por sus normas iguales a cero. |
| 75–81 | Devuelven tiempo, memoria, tamaño final, espacio temporal y estadísticas del índice. |
| 84–93 | Suman los tamaños de los archivos intermedios. Toleran que el constructor retire o publique un temporal durante una muestra. |
| 96–102 | Crean el destino y cuentan representantes y duplicados del inventario. |
| 104–108 | Ejecutan el calentamiento y las rondas medidas en orden ABC, BCA y CAB. |
| 109–119 | Calculan mediana, mínimo y máximo por perfil sin el calentamiento. Guardan las muestras y su resumen. |
| 122–128 | Leen los argumentos y ejecutan la medición con rutas absolutas. |

[medir_lucene.py](../../indexadores/medir_lucene.py)

## Interpretación

El tiempo incluye iniciar Python, normalizar, invocar Maven y completar el índice. Conviene tener las dependencias descargadas antes de medir. La suma de RSS de Python y sus descendientes es una aproximación que puede contar memoria compartida más de una vez. Tanto el pico de memoria como el de espacio temporal son máximos **observados por muestreo**, de modo que un pico muy breve podría quedar entre dos muestras. El tamaño final suma los bytes de los archivos de Lucene y de sus datos de ponderación.

## Prueba del procedimiento

Se ejecutaron las doce construcciones sobre la misma instantánea de un documento de prueba en inglés, con Java 21 y las dependencias de Maven en caché. Se verificó el orden de las rondas y que cada una registrara tamaño final y muestras de memoria y espacio temporal.

| Perfil | Mediana, segundos | Intervalo observado, segundos | Bytes del índice | Vocabulario |
| --- | ---: | ---: | ---: | ---: |
| A | 1,481 | 1,479–1,483 | 2 886 | 14 |
| B | 1,631 | 1,584–1,632 | 2 714 | 11 |
| C | 1,584 | 1,583–1,636 | 2 714 | 11 |

Este documento de prueba carece de expresiones del tesauro, por lo que B y C produjeron el mismo vocabulario. Los tiempos incluyen el arranque de los programas. La comparación final se hará con la colección completa.

## Corrida provisional con los textos locales

El 6 de diciembre de 2026, PostgreSQL tenía cero filas en `documentos` y `versiones`. La corrida local tomó los 2 570 archivos `.txt` de `IntegracionLibrerias/datos/texto/`. Se ordenaron por nombre y se numeraron desde 1. Se calculó SHA-256 de cada archivo y se conservó el primer representante de cada huella. La instantánea contenía **2 478 textos únicos**, con **57 041 647 bytes**. Su inventario tuvo SHA-256 `d09b7f45fd1ffac7b9a0b322772073eda319e45aff0cef3f47fe78516d0bb092`.

Los IDs de esta corrida son provisionales. Al faltar el catálogo, la selección incluye los textos locales disponibles y carece de vigencia verificada, procedencia y registros de fichas y menciones. Las cifras sirven para verificar el procesamiento a una escala mayor. La comparación oficial requiere una instantánea catalogada que ambos indexadores puedan consumir.

Equipo de prueba con Intel Core i5-12450H, Linux x86-64, Python 3.14.10, Maven 3.10.0, Java 21.0.13.1, Lucene 10.5.2 y WordNet 3.0. Se ejecutaron las doce construcciones de la metodología. La tabla resume las tres rondas medidas de cada perfil.

| Perfil | Mediana (s) | Mín.–máx. (s) | Índice (bytes) | Vocabulario | Pares término-documento | Pico RSS (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 11.59 | 11.53–11.63 | 8692476 | 91388 | 1525704 | 798.0 |
| B | 32.63 | 32.54–33.70 | 7975097 | 86194 | 1240872 | 693.6 |
| C | 35.90 | 35.19–36.77 | 7974997 | 86194 | 1240516 | 675.3 |

Las doce construcciones contienen los 2 478 IDs del inventario. `CheckIndex` verificó sin problemas un índice de cada perfil. La consulta temática `linux security update` devolvió diez resultados con coseno positivo en cada perfil. Esta corrida valida construcción, integridad y consulta a partir de textos locales. La validación de fichas, menciones y versiones sobre la colección real depende del catálogo.

## Validación con metadatos recuperados

Se reconstruyó una instantánea local mediante los archivos HTML y las bitácoras existentes. Para aceptar una asociación entre un texto y un registro del arañador se exigió una única coincidencia de URL y una diferencia máxima de dos segundos entre la escritura del texto y el registro. La URL provino de la etiqueta canónica, de `og:url` o, en fichas CWE y CAPEC, de un encabezado que identifica un código único y su catálogo. También se excluyeron las versiones que coincidían con más de un archivo. El ID de documento se recuperó del nombre del archivo y el ID de versión se tomó de la bitácora. Las menciones se volvieron a extraer del texto.

| Resultado de recuperación | Total |
| --- | ---: |
| Archivos locales | 2 570 |
| Archivos cotejados | 1 988 |
| Archivos sin asociación inequívoca | 582 |
| Textos únicos en la instantánea recuperada | 1 934 |
| Fichas identificadas entre los textos únicos | 467 |
| Textos únicos con menciones | 934 |
| Bytes de los textos únicos | 26 358 821 |

La instantánea y sus archivos de validación están en `IntegracionLibrerias/datos/lucene-recuperado.cLgRIq/`, fuera de Git. El SHA-256 de su inventario es `39b19136205e982c0b055877362a38122baea6fed1b95f6fa9b3200337a68891`. La carpeta contiene el procedimiento local de recuperación y el JSON de la corrida provisional de rendimiento. PostgreSQL quedó intacto. La recuperación sirve para probar fichas y menciones reales con evidencia local. Las estadísticas de rendimiento anteriores corresponden a la instantánea más amplia de 2 478 textos únicos.

La entrega oficial requiere recuperar el catálogo completo y contrastar ambos indexadores sobre una misma instantánea catalogada. El volumen provisional con todos los textos locales es de 57 041 647 bytes, frente a la meta de 10 GB.

### Resultado de la comprobación

Los directorios `indice-A`, `indice-B` e `indice-C` contienen los 1 934 IDs esperados. `CheckIndex` pasó en los tres. La consulta exacta `CWE-22` devolvió la ficha 2407 primero, seguida por menciones en orden de ID. En la primera página de `CWE-22 weakness`, los diez resultados de cada perfil tenían el código y coseno positivo. Se contrastaron las listas exactas de IDs con el inventario recuperado. Los resultados se conservan en `validacion.json` y en los registros de consulta. Los INI de la carpeta usan la copia local de WordNet incluida allí.

Se completó la validación técnica de Lucene con los datos disponibles. Quedan pendientes la medición con el catálogo completo, la verificación del volumen objetivo y la comparación con el índice binario sobre la misma instantánea.

## Diagnóstico del catálogo de PostgreSQL

El volumen activo `proyecto-rit_postgres_data` se creó el 23 de noviembre de 2026 a las 15:17 en Costa Rica. Las bitácoras y los archivos recuperados corresponden al 2 de octubre. Al revisar el volumen activo, `sitios`, `ciclos`, `documentos` y `versiones` tenían cero filas. El SQL de inicialización crea las tablas. Los textos y las bitácoras se guardan en carpetas montadas independientes del volumen y permanecieron disponibles. Las fechas y los conteos son coherentes con un volumen nuevo al que nunca se importó el catálogo anterior. No se encontró un respaldo en las rutas revisadas.

Se completó una nueva recopilación de 60 segundos para comprobar el camino completo desde PostgreSQL. Los datos de octubre y la reconstrucción local se conservaron. La instantánea de esta corrida corresponde al catálogo nuevo y contiene los textos vigentes de esa recopilación.


## Corrida de extremo a extremo con el catálogo activo

PostgreSQL quedó con 10 sitios, 1 ciclo completado, 2 237 URLs registradas, 92 versiones y 417 menciones. El exportador verificó y deduplicó los textos. La instantánea resultante tiene **90 documentos únicos y 970 432 bytes** de texto, con SHA-256 del inventario `2d9c21e260bf4d4cd7ef651af541eecefd82d53c0967b99a691029a83a5939ba`.

| Perfil | Mediana (s) | Mín.–máx. (s) | Índice (bytes) | Vocabulario |
| --- | ---: | ---: | ---: | ---: |
| A | 1.84 | 1.79–1.84 | 773072 | 10873 |
| B | 2.30 | 2.29–2.34 | 656460 | 9240 |
| C | 2.39 | 2.39–2.40 | 656417 | 9239 |

Se verificó que las doce construcciones contienen los 90 IDs del inventario y que `CheckIndex` pasa en un índice por perfil. En los tres perfiles, `CWE-95` devolvió primero la ficha 640 y después tres menciones. La consulta mixta `CWE-95 attack weakness vulnerability security` devolvió cuatro documentos con el código y coseno positivo por perfil.

La instantánea compartible, los índices y los registros se guardaron bajo `IntegracionLibrerias/datos/lucene-catalogado.053Mv3/`. El archivo `instantanea-compartida.tar.gz` contiene el inventario y los textos para que el índice binario pueda reproducir la prueba. Se revisaron las ramas del remoto y todavía no se encontró una rama del índice binario. La comparación entre implementaciones sigue pendiente, al igual que la recolección de 10 GB de texto vigente único.

## Cierre de la validación de Lucene

La verificación se ejecutó sobre los 90 documentos exportados del PostgreSQL activo. Usó el normalizador del proyecto para reproducir la entrada de cada perfil y un cálculo separado en Python para contrastar DF, IDF, normas L2 y cosenos. Comparó el vocabulario y los valores de cada una de las doce construcciones. Lucene `CheckIndex` también pasó para las doce.

| Comprobación | A | B | C |
| --- | ---: | ---: | ---: |
| Índices íntegros con DF, IDF y normas coincidentes | 4 de 4 | 4 de 4 | 4 de 4 |
| Documentos verificados por índice | 90 | 90 | 90 |
| Términos verificados por índice | 10 873 | 9 240 | 9 239 |
| Primera ficha en consulta exacta `CWE-95` | 640 | 640 | 640 |
| Resultados temáticos verificados, páginas 1 y 2 | 10 y 10 | 10 y 10 | 10 y 10 |
| Resultados mixtos verificados, `CWE-95 attack weakness vulnerability security` | 4 | 4 | 4 |

La prueba temática usó `security vulnerability attack`. Se contrastaron los puntajes y el corte de cada página. También se comprobó que una consulta fuera del vocabulario pide reformular. El script de verificación, los registros y `validacion-final-lucene.json` quedaron en la carpeta local `lucene-catalogado.053Mv3`.

La implementación de Lucene queda completa y validada con esta instantánea. La prueba de extremo a extremo alcanzó 970 432 bytes de texto, por lo que el comportamiento con 10 GB sigue sin medirse.
