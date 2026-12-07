# TheSearcher

## Integración del Proyecto II con Apache Lucene

**Informe técnico del Proyecto II · Creación del índice de búsqueda**

**Curso** · Recuperación de la Información Textual  
**Fecha** · 7 de diciembre de 2026
**Estudiantes** · Steadman Murillo y Yared Guido

---

## 1. Alcance

TheSearcher indexa textos en inglés sobre seguridad informática. La integración Lucene lee una instantánea de la colección, construye un índice por perfil de normalización y permite consultas temáticas, exactas por código y mixtas.

El exportador obtiene de PostgreSQL las versiones vigentes, sus rutas y sus menciones CVE, CWE y CAPEC. Verifica los bytes de cada texto con SHA-256 y agrupa duplicados. Cada índice se construye sobre el mismo inventario y conserva los identificadores estables de documento y versión. El constructor puede ejecutarse con el arañador y PostgreSQL detenidos cuando ya existe la instantánea. [Exportador](../../indexadores/comun/exportar_coleccion.py) · [Construcción por INI](coleccion-pasos.md)

## 2. Diseño y flujo completo

La integración tiene dos recorridos. La **construcción** transforma los documentos de una instantánea en un índice persistente. La **consulta** transforma lo que escribe el usuario y lo busca en un índice ya construido. Ambos recorridos aplican las mismas reglas de normalización del perfil seleccionado.

```mermaid
flowchart TD
    P["PostgreSQL y archivos de texto"] --> E["exportar_coleccion.py"]
    E --> I["Instantánea con inventario JSONL y textos únicos"]
    I --> B["construir_lucene.py lee el INI"]
    B --> N["Python aplica el perfil A, B o C"]
    N --> J["JSONL con ID, versión, términos y códigos"]
    J --> C["ConstructorLucene.java"]
    C --> X["Índice invertido, IDF y normas L2"]
    Q["Consulta en inglés"] --> R["Python aplica el mismo perfil"]
    R --> S["ConsultaLucene.java"]
    X --> S
    S --> Y["Resultados exactos o por coseno, paginados"]
```

*Figura 1. Flujo desde el catálogo de documentos hasta los resultados de búsqueda.*

| Etapa | Entrada | Operación y salida |
| --- | --- | --- |
| Exportación | Catálogo PostgreSQL y archivos de texto | Elige versiones vigentes, verifica huellas y agrupa duplicados. Publica `inventario.jsonl` y `textos/`. [Exportador](../../indexadores/comun/exportar_coleccion.py) |
| Preparación | Instantánea e INI con perfil y destino | Python verifica el texto y genera una fila JSONL por documento con `doc_id`, `version_id`, términos, menciones y códigos de ficha. [Programa de construcción](../../indexadores/construir_lucene.py) |
| Indexación | JSONL de documentos normalizados | Java entrega los términos a Lucene, guarda las apariciones y escribe `idf.jsonl` y `normas.tsv`. Publica el directorio al completar la construcción. [Constructor](../../indexadores/lucene/src/main/java/rit/ConstructorLucene.java) |
| Preparación de la consulta | Texto de consulta e INI del perfil indexado | El modo `--consulta` usa las mismas reglas que la preparación de documentos y emite un término por línea. [Ejemplo reproducible](coleccion-pasos.md#paso-3-usar-el-perfil-a-en-la-consulta) |
| Recuperación | Índice de Lucene, archivo de normas y términos de consulta | Java separa códigos y términos temáticos. Para los códigos usa coincidencia exacta. Con términos temáticos calcula cosenos y presenta hasta diez resultados por página. [Consulta paso a paso](consulta-pasos.md) |

### Decisiones de arquitectura

- **Instantánea fija.** Congelar los textos y sus IDs antes de construir permite repetir una corrida con los mismos documentos aunque el catálogo cambie.
- **Normalizador compartido.** Python aplica las reglas lingüísticas. Lucene recibe los términos ya preparados mediante un `TokenStream`. Así, una variante como `denial-of-service` puede producir el mismo término canónico en el documento y en la consulta.
- **Salida por perfil.** Cada construcción usa un directorio nuevo, con sus segmentos y sus propios pesos. Una consulta debe usar la configuración del perfil con el que se creó ese directorio.
- **Campos separados para códigos y texto.** Los códigos definen cuáles documentos pueden aparecer en una consulta mixta. El texto temático define cómo se ordenan esos resultados por coseno.

### Un documento de principio a fin

Si un texto contiene `MS Windows 11 patched CVE-2024-1234`, el perfil A prepara los términos `microsoft_windows`, `11`, `patched` y `cve-2024-1234`. Lucene indexa sus frecuencias. Si el inventario registra la mención del CVE, el constructor guarda también `CVE-2024-1234` en el campo exacto `codigo`. Una consulta con ese código y `Windows` filtra primero por el identificador y puntúa con el término normalizado `microsoft_windows`. [Políticas y ejemplos](coleccion-pasos.md) · [Matemática de la consulta](matematicas.md)

## 3. Políticas de normalización tomadas e implementadas

| Política | Implementación y efecto |
| --- | --- |
| Unicode y escritura | Aplica NFKC, pliegue de mayúsculas y espacios uniformes. El texto de la instantánea conserva su forma original. |
| Tokenización y códigos | Conserva repeticiones para calcular TF y reconoce CVE, CWE y CAPEC como unidades completas. En el campo temático usa minúsculas. En el campo de búsqueda exacta usa la forma canónica en mayúsculas. |
| Fechas | Reconoce fechas ISO completas y fechas con mes inglés escrito o abreviado. Valida el día en el calendario y emite términos como `fecha:2026-11-24`. Una fecha numérica ambigua como `11/12/2026` se conserva como texto tokenizado. |
| Números y versiones | Canoniza cantidades con aritmética decimal. `1,250.50` pasa a `1250.5`. Preserva versiones como `22.04.3` y las versiones contiguas a productos reconocidos, como `Windows 08.0`. |
| Nombres | Usa un diccionario de alias y prueba primero los más largos. `MS Windows` y `Microsoft Windows` pasan a `microsoft_windows`. |
| Lematización | WordNet 3.0 y el mapa de casos revisados convierten formas flexionadas a su lema cuando se puede resolver. `failed` pasa a `fail`. Una forma ambigua como `axes` se conserva. |
| Stopwords inglesas | Filtra la lista versionada. Conserva `no`, `not`, `nor`, códigos, nombres protegidos, fechas y números o versiones protegidos. |
| Tesauro técnico | Un TSV reúne variantes de una expresión. La coincidencia más larga tiene prioridad. `denial of service` y `denial-of-service` pasan a `denial_of_service`. Se aplica antes de filtrar stopwords para conservar el `of` durante la coincidencia. |

| Perfil | Secuencia aplicada a documentos y consultas |
| --- | --- |
| **A · Básico** | Normalización y tokenización básicas. Conserva las stopwords y las flexiones. |
| **B · Léxico** | Normalización básica → lematización → filtro de stopwords. |
| **C · Tesauro** | Normalización básica → lematización → tesauro → filtro de stopwords. |

[Reglas y pruebas por perfil](coleccion-pasos.md) · [Recursos léxicos](../../config/indexacion/) · [Lista inglesa](../../config/stopwords_en.txt) · [Documentación de Morphy](https://wordnet.princeton.edu/documentation/morphy7wn)

## 4. Estadísticas y validación de los índices

### Instantánea catalogada

La corrida del **6 de diciembre de 2026** utilizó el catálogo activo de PostgreSQL. Se completaron un calentamiento y tres corridas medidas por perfil, para un total de 12 construcciones. Las rondas medidas rotaron el orden de ejecución y usaron la misma instantánea. Equipo y entorno: Intel Core i5-12450H, Linux x86-64, Python 3.14.10, Java 21.0.13.1, Maven 3.10.0 y Lucene 10.5.2. [Bitácora de medición](mediciones.md)

| Indicador de la colección | Valor |
| --- | ---: |
| Sitios en el catálogo | 10 |
| URLs registradas, incluidas las pendientes y descartadas | 2 237 |
| Versiones de entrada | 92 |
| Textos únicos indexados | 90 |
| Versiones agrupadas como duplicados | 2 |
| Fichas en la instantánea | 16 |
| Avisos y análisis en la instantánea | 74 |
| Documentos de la instantánea con menciones | 42 |
| Menciones registradas | 417 |
| Bytes de texto único UTF-8 | 970 432 |

**SHA-256 del inventario** · `2d9c21e260bf4d4cd7ef651af541eecefd82d53c0967b99a691029a83a5939ba`

### Resultados por perfil

| Indicador | A | B | C |
| --- | ---: | ---: | ---: |
| Documentos indexados | 90 | 90 | 90 |
| Documentos sin términos | 0 | 0 | 0 |
| Vocabulario temático | 10 873 | 9 240 | 9 239 |
| Pares término-documento | 45 275 | 36 233 | 36 225 |
| Tamaño final del directorio, bytes | 773 072 | 656 460 | 656 417 |
| Tamaño respecto al texto único | 79,66 % | 67,65 % | 67,64 % |
| Mediana de construcción, s | 1,84 | 2,30 | 2,39 |
| Mínimo–máximo de construcción, s | 1,79–1,84 | 2,29–2,34 | 2,39–2,40 |
| Pico RSS muestreado, MiB | 291,0 | 313,7 | 295,7 |
| Pico de espacio temporal muestreado, bytes | 1 907 646 | 1 706 525 | 1 700 461 |
| Construcciones con integridad y ponderación verificadas | 4 de 4 | 4 de 4 | 4 de 4 |

El tamaño final incluye los archivos nativos y los archivos de ponderación. Cada par término-documento cuenta una vez aunque el término se repita. Los tiempos incluyen el arranque de Python y Maven, la normalización y la construcción. Memoria y espacio temporal se muestrearon cada 50 ms. La suma de RSS puede contabilizar memoria compartida en más de un proceso. [Método de medición y comprobaciones](mediciones.md)

### Validación funcional y alcance

- Las doce construcciones pasaron `CheckIndex`. Se contrastaron el vocabulario, DF, IDF y las normas L2 mediante un cálculo separado en Python.
- La consulta temática `security vulnerability attack` devolvió diez resultados en cada una de las dos primeras páginas de cada perfil. Se comprobaron sus puntajes y cortes de página.
- La consulta exacta `CWE-95` devolvió la ficha **640** primero, seguida de tres menciones, en los tres perfiles. La consulta mixta `CWE-95 attack weakness vulnerability security` produjo cuatro resultados con el código requerido y coseno positivo por perfil.
- Una consulta fuera del vocabulario produjo la solicitud de reformulación. [Cierre de la validación](mediciones.md#cierre-de-la-validación-de-lucene)

También se midieron 2 478 textos locales únicos, con 57 041 647 bytes. Las medianas fueron 11,59 s para A, 32,63 s para B y 35,90 s para C. Esa prueba usó IDs provisionales por falta de metadatos completos. El requisito de 10 GB de texto vigente único queda sin verificar. [Corrida provisional](mediciones.md#corrida-provisional-con-los-textos-locales)

## 5. Estructura interna del índice

Cada perfil ocupa un directorio. Lucene organiza su índice en **segmentos**. En la primera ronda medida del perfil C, `CheckIndex` identificó un segmento compuesto, `_0`, con 90 documentos y códec `Lucene104`.

```mermaid
flowchart TD
    I["Directorio del perfil C"] --> S["segments_1"]
    S --> M["_0.si · información del segmento"]
    M --> E["_0.cfe · tabla de entradas"]
    E --> F["_0.cfs · contenido del segmento"]
    F --> V["Diccionario y listas de apariciones"]
    F --> D["Campos almacenados"]
    I --> P["idf.jsonl · DF e IDF por término"]
    I --> N["normas.tsv · norma L2 por documento"]
```

| Archivo observado | Bytes | Función |
| --- | ---: | --- |
| `segments_1` | 155 | Punto de confirmación que identifica los segmentos del índice. |
| `_0.si` | 324 | Metadatos del segmento, incluido el códec y el número de documentos. |
| `_0.cfe` | 315 | Tabla de entradas del archivo compuesto. Permite localizar cada componente dentro de `_0.cfs`. |
| `_0.cfs` | 147 299 | Archivo binario compuesto que agrupa los componentes del segmento, entre ellos el diccionario de términos, las listas de apariciones y los campos almacenados. |
| `idf.jsonl` | 506 308 | Archivo UTF-8 del proyecto con una fila JSON por término y los campos `termino`, `df` e `idf`. |
| `normas.tsv` | 2 016 | Archivo UTF-8 del proyecto con columnas `doc_id` y `norma_l2`, separadas por tabulaciones. |
| `write.lock` | 0 | Archivo que Lucene usa para coordinar el acceso de escritores. |
| **Total** | **656 417** | Suma de los archivos del directorio de la ronda inspeccionada. |

[Formatos de archivo de Lucene 10.5.2](https://lucene.apache.org/core/10_5_2/core/org/apache/lucene/codecs/lucene104/package-summary.html) · [Formato compuesto de Lucene](https://lucene.apache.org/core/10_4_0/core/org/apache/lucene/codecs/lucene90/Lucene90CompoundFormat.html)

*Figura 2. Archivos del segmento compuesto y datos de ponderación.*

### Campos y recuperación

| Campo | Representación | Uso |
| --- | --- | --- |
| `contenido` | Secuencia de términos ya normalizados con `DOCS_AND_FREQS`. | Por cada término, Lucene conserva los documentos que lo contienen y la TF correspondiente. Se omiten las posiciones y las normas nativas del campo. |
| `codigo` | Campo exacto con códigos completos en mayúsculas. | Recupera fichas y menciones. En una consulta con varios códigos se intersectan sus listas de apariciones. |
| `doc_id` y `version_id` | Campos numéricos almacenados. | Identifican el documento y la versión originales. El número interno de Lucene sirve para recorrer las listas de esa generación. |
| `codigo_ficha` | Campo almacenado con los identificadores propios de la ficha. | Da prioridad a la ficha correspondiente en una consulta exacta. |

La ponderación emplea `IDF = 1 + ln((N + 1)/(DF + 1))` y `peso = TF × IDF`. Se acumulan los cuadrados de los pesos para guardar la norma L2 de cada documento. La consulta calcula su propia norma con los mismos IDF. El coseno se obtiene recorriendo las apariciones de los términos compartidos y sumando los productos de los pesos normalizados. [Constructor por líneas](constructor-linea-por-linea.md) · [Consulta por pasos](consulta-pasos.md) · [Fundamentos de recuperación de información](https://nlp.stanford.edu/IR-book/html/htmledition/irbook.html)

### Inspección reproducible

El siguiente comando muestra los primeros bytes del archivo compuesto de la ronda inspeccionada. La cabecera observada contiene `Lucene90CompoundData`, que identifica el formato del contenedor compuesto empleado por el segmento.

```bash
base=IntegracionLibrerias/datos/lucene-catalogado.053Mv3
od -Ax -tx1z -N 48 "$base/mediciones/1-C/indice/_0.cfs"
```

El registro de `CheckIndex` queda en `$base/mediciones/1-C/integridad-final.log`. La instantánea, los índices y los registros se conservan en datos locales fuera de Git. Este informe recoge sus resultados para poder revisar el diseño y las pruebas desde el repositorio. [Mediciones](mediciones.md)

## 6. Comandos para probar Apache Lucene

```bash
(
  set -e
  export JAVA_HOME=/usr/lib/jvm/java-21-openjdk
  export PATH="$JAVA_HOME/bin:$PATH"

  base="$PWD/IntegracionLibrerias/datos/lucene-catalogado.053Mv3"
  prueba=$(mktemp -d)

  test -f "$base/instantanea/inventario.jsonl"
  test -f "$base/WordNet-3.0.tar.gz"

  cat > "$prueba/lucene.ini" <<EOF_INI
[entrada]
inventario = $base/instantanea/inventario.jsonl

[normalizacion]
perfil = C
wordnet = $base/WordNet-3.0.tar.gz

[salida]
directorio = indice
EOF_INI

  python3 indexadores/construir_lucene.py "$prueba/lucene.ini"
  ls -lh "$prueba/indice"
  head -n 3 "$prueba/indice/idf.jsonl" "$prueba/indice/normas.tsv"

  consultar() {
    python3 indexadores/construir_lucene.py "$prueba/lucene.ini"       --consulta "$1" > "$prueba/consulta.txt" &&
    mvn -q -f indexadores/lucene/pom.xml exec:java       -Dexec.mainClass=rit.ConsultaLucene       -Dexec.args="$prueba/indice --pagina ${2:-1} --tokens-archivo $prueba/consulta.txt"
  }

  consultar 'security vulnerability attack' 1
  consultar 'security vulnerability attack' 2
  consultar 'CWE-95'
  consultar 'CWE-95 attack weakness vulnerability security'
)
```
