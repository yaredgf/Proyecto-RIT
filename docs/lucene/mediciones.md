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
