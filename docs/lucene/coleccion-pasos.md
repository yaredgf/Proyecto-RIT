# Colección real · Paso 1. Fijar el inventario

El índice de prueba recibía una lista de términos por documento. Para trabajar con la colección en inglés, primero fijamos qué versión y qué texto se usarán. El exportador lee el catálogo de PostgreSQL y publica un directorio con `inventario.jsonl` y `textos/`. Lucene y el índice propio podrán leer esa copia después, con el arañador detenido. El normalizador del perfil A convertirá estos textos a la lista de términos en el siguiente paso.

## Ejemplo con dos registros

Suponga que PostgreSQL señala dos documentos vigentes con el mismo texto UTF-8, `patch patch linux`. Uno es un aviso con ID 42 y el otro es una ficha con ID 84. El programa lee y verifica ambos textos. Como su SHA-256 coincide, guarda un solo archivo de texto. La ficha 84 aparece como representante en el inventario y el aviso 42 queda en `duplicados`, con sus propios datos de versión y procedencia.

## Código por líneas

| Línea | Qué hace |
| --- | --- |
| 1 | Describe el programa y aporta el texto de ayuda del comando. |
| 2 | Importa el lector de argumentos. |
| 3 | Importa las funciones de huellas criptográficas. |
| 4 | Importa la escritura de JSON. |
| 5 | Importa `Path` para las rutas. |
| 6 | Importa el directorio temporal que se limpia al salir. |
| 8 | Reutiliza la conexión del arañador. |
| 9 | Reutiliza la resolución de rutas del indexador anterior, incluidas las rutas históricas y las de Docker. |
| 12–14 | Abre la conexión y envía una sola consulta SQL. |
| 15 | Pide una fila por ID de documento. |
| 16–18 | Seleccionan el ID, la versión, la ruta, la huella y los metadatos de procedencia. |
| 19–24 | Recogen las menciones de esa versión y las ordenan por código. |
| 25–26 | Unen los documentos con sus versiones. |
| 27–28 | Conservan fichas y avisos o análisis aceptados por el arañador. |
| 29–30 | Eligen la versión más reciente por fecha de descarga y por ID de versión en caso de empate. Devuelven las filas. |
| 33–37 | Inicia la exportación y rechaza un destino existente o una colección vacía. |
| 39 | Crea un mapa cuyos grupos se identifican por SHA-256. |
| 40–43 | Crea el área temporal junto al destino y prepara el directorio de textos. |
| 45–46 | Recorre las filas y lee los bytes del texto de cada versión. |
| 47–49 | Calcula la huella y detiene la exportación si difiere de la registrada. |
| 50 | Verifica que los bytes se puedan leer como UTF-8. |
| 51–54 | Nombra el archivo con su SHA-256 y guarda una copia únicamente la primera vez que encuentra esa huella. |
| 55 | Agrega los metadatos al grupo y guarda una ruta relativa a la instantánea. |
| 57–61 | Elige como representante una ficha si la hay y luego el ID menor. Conserva las demás filas como duplicados. |
| 63–65 | Escribe una fila JSON por representante, en orden ascendente de ID. |
| 66 | Publica el directorio completo. Ante un fallo anterior, el temporal se limpia y el destino queda sin publicar. |
| 68 | Devuelve el número de textos únicos exportados. |
| 71–76 | Procesan el destino pedido, ejecutan la consulta y la exportación y muestran el total. |

[exportar_coleccion.py](../../indexadores/comun/exportar_coleccion.py)

## Ejecución

Desde la raíz, con PostgreSQL activo y el ciclo de arañado detenido, para que la retención de versiones no retire archivos mientras se copian:

```bash
salida=$(mktemp -d "$PWD/IntegracionLibrerias/datos/coleccion-p2.XXXXXX")
docker compose run --rm --no-deps -T \
  -v "$PWD/indexadores/comun/exportar_coleccion.py:/app/exportar_coleccion.py:ro" \
  crawler_librerias python /app/exportar_coleccion.py "/app/datos/${salida##*/}/coleccion"
```

La instantánea queda en `$salida/coleccion`. El programa cubre las versiones registradas en PostgreSQL. Los textos de Legacy sin registro requieren una importación previa al catálogo común.

## Validación observada

En Docker, la consulta a PostgreSQL se ejecutó y devolvió una colección vacía. Se confirmó que las tablas `documentos` y `versiones` tienen cero filas. Hay archivos locales en `datos/texto`. Para probar la copia se usaron dos de esos archivos con metadatos de prueba. Se verificaron las huellas, el orden de los IDs, la elección de una ficha como representante y el rechazo de una huella incorrecta sin publicar una instantánea parcial.

## Paso 2. Convertir el texto en términos del perfil A

La instantánea identifica el documento y su archivo original. El normalizador vuelve a comprobar la huella y prepara el JSONL que ya entiende el constructor de Lucene. Conserva las repeticiones, las stopwords inglesas y las flexiones de las palabras. Se usa un diccionario inicial de cinco alias, ampliable con la colección. Una secuencia numérica de tres o más componentes separados por puntos se trata como versión. Un número de uno o dos componentes también se conserva como versión si aparece inmediatamente después de un producto reconocido.

| Líneas de perfil_a.py | Qué hacen |
| --- | --- |
| 1–9 | Describen el comando e importan las herramientas para argumentos, huellas, JSON, expresiones regulares, Unicode, fechas, números decimales y rutas. |
| 11–18 | Numeran los meses ingleses desde enero = 1. Agregan abreviaturas de tres letras y preparan las alternativas del patrón. |
| 19–21 | Definen el formato de números ingleses, la forma de un término ordinario y la ruta del diccionario. |
| 24–27 | Construyen un patrón único. Los alias largos se prueban primero y las alternativas arrancan en un límite de palabra. |
| 28–30 | Dan prioridad a códigos, fechas ISO y fechas con mes inglés. |
| 31–34 | Reconocen un alias con versión opcional, una versión suelta, un número y, por último, un término ordinario. |
| 38–46 | Validan la fecha con el calendario. Aceptan el mes inglés antes o después del día y devuelven el formato ISO si la fecha existe. |
| 49–52 | Aplican NFKC, pliegue de mayúsculas y normalización de espacios. Recorren las coincidencias en su orden original. |
| 53–58 | Ante una fecha válida emiten un término con prefijo `fecha:`. Una fecha inválida se conserva como texto tokenizado. |
| 59–62 | Sustituyen el alias por el nombre canónico y emiten la versión contigua como término aparte. |
| 63–66 | Retiran comas de millar, convierten con `Decimal` y eliminan ceros decimales finales. |
| 67–68 | Emiten códigos, versiones sueltas y términos ordinarios. Cada coincidencia se emite, incluso si ya apareció. |
| 71–76 | Fijan la raíz de la instantánea, compilan las reglas una vez y leen una fila JSON por vuelta. |
| 77–83 | Resuelven la ruta dentro de la instantánea, leen el texto original y comprueban su SHA-256. |
| 84–88 | Conservan el ID y la versión. Decodifican UTF-8 y materializan solo la lista de términos del documento actual. |
| 101–103 | En el modo de inventario, escriben un objeto JSON por documento en la salida estándar. |

[Normalizador](../../indexadores/comun/perfil_a.py) · [Diccionario inicial](../../config/indexacion/nombres.json)

### Ejemplo probado

El inventario apuntó al texto `On November 24, 2026, MS Windows 11 patched CVE-2024-1234 on 1,250.50 systems. Ubuntu 22.04.3 did not fail. Windows 08.0.`. El programa emitió:

```json
{"doc_id":42,"version_id":7,"tokens":["on","fecha:2026-11-24","microsoft_windows","11","patched","cve-2024-1234","on","1250.5","systems","ubuntu","22.04.3","did","not","fail","microsoft_windows","08.0"]}
```

Lucene construyó el índice de esta fila con Java 21. En el vocabulario se comprobaron la fecha, el identificador y la versión `08.0`. También se verificaron el mes inglés abreviado, el número negativo y los casos de fecha ambigua e inválida. La prueba usó una instantánea de un documento preparado para el ejemplo.

Desde la raíz, con una instantánea ya exportada:

```bash
prueba=$(mktemp -d)
python3 indexadores/comun/perfil_a.py "$salida/coleccion/inventario.jsonl" > "$prueba/tokens.jsonl" &&
  mvn -q -f indexadores/lucene/pom.xml compile exec:java \
    -Dexec.args="$prueba/tokens.jsonl $prueba/indice"
```

El paso 4 conecta la construcción con el INI. Falta ejecutar el proceso contra el inventario completo.

## Paso 3. Usar el perfil A en la consulta

Python aplica a la consulta el mismo diccionario y la misma función que aplicó a los documentos. Escribe un término por línea. Java puede leer ese archivo y usarlo para contar la TF y calcular el coseno.

| Archivo y líneas | Qué cambia |
| --- | --- |
| `perfil_a.py`, 91–92 | Abren el comando y preparan el lector de argumentos. |
| `perfil_a.py`, 93–95 | Exigen un origen. Puede ser un inventario o el texto de `--consulta`. |
| `perfil_a.py`, 96–97 | Leen los argumentos y cargan los alias compartidos. |
| `perfil_a.py`, 98–100 | Si se pasó una consulta, aplican `normalizar` y escriben cada término en una línea. |
| `perfil_a.py`, 101–103 | En el modo de inventario, conservan la salida JSONL para el constructor. |
| `ConsultaLucene.java`, 7 | Importa `Arrays` para ver los argumentos como una lista. |
| `ConsultaLucene.java`, 20–23 | Conservan la comprobación de argumentos y añaden al mensaje la opción de archivo. |
| `ConsultaLucene.java`, 26–27 | Separan la ruta del índice y comprueban si el primer argumento restante selecciona un archivo de términos. |
| `ConsultaLucene.java`, 28–32 | Exigen una ruta para esa opción y cargan sus líneas UTF-8. |
| `ConsultaLucene.java`, 36–41 | Cuentan la TF sobre la lista resultante, venga de argumentos directos o de un archivo. |

[Normalizador](../../indexadores/comun/perfil_a.py) · [Consulta Java](../../indexadores/lucene/src/main/java/rit/ConsultaLucene.java)

### Prueba desde texto en inglés

Con el índice de ejemplo del paso 2 en `$prueba/indice`:

```bash
python3 indexadores/comun/perfil_a.py --consulta '1,250.50 MS Windows' > "$prueba/consulta.txt" &&
  mvn -q -f indexadores/lucene/pom.xml compile exec:java \
    -Dexec.mainClass=rit.ConsultaLucene \
    -Dexec.args="$prueba/indice --tokens-archivo $prueba/consulta.txt"
```

Python generó `1250.5` y `microsoft_windows`. Con esos términos, Lucene recuperó el documento 42 con coseno `0.47434164902525683`. Se comprobó también que la salida JSONL en el modo de inventario sigue siendo idéntica. La elección del perfil aún se hace explícitamente al ejecutar el normalizador. El paso 4 conecta la selección por INI para la construcción.

## Paso 4. Construir el índice con un INI

El comando recibe el INI, normaliza la instantánea y ejecuta el constructor Java en una sola invocación. Las rutas relativas se leen desde el directorio del INI. Guarde este ejemplo como `lucene.ini` dentro de la instantánea, junto a `inventario.jsonl`:

```ini
[entrada]
inventario = inventario.jsonl

[normalizacion]
perfil = A

[salida]
directorio = indice-lucene-a
```

Desde la raíz del repositorio, ejecute con Python, Maven y Java 21:

```bash
python3 indexadores/construir_lucene.py /ruta/a/la/instantanea/lucene.ini
```

### Código por líneas

| Línea de construir_lucene.py | Qué hace |
| --- | --- |
| 1 | Describe el comando. |
| 2–7 | Importan el lector de argumentos, el lector INI, JSON, procesos, rutas y directorios temporales. |
| 9 | Reutiliza el diccionario de nombres y el lector de documentos del perfil A. |
| 11 | Localiza el POM de Lucene a partir de la ruta del programa. |
| 14–17 | Reciben la ruta del INI y leen su contenido UTF-8. La interpolación se desactiva para usar literalmente los valores. |
| 19–21 | Resuelven las rutas relativas al INI y leen el perfil solicitado. |
| 22–25 | Rechazan perfiles aún sin implementar y destinos que ya existen. |
| 27 | Carga los nombres del perfil A. |
| 28–30 | Crea una carpeta de trabajo temporal y abre el JSONL intermedio. |
| 31–32 | Normaliza cada documento y escribe su fila en el formato que recibe Java. |
| 34–41 | Ejecutan Maven con el perfil de compilación `construccion-ini`. Pasan las rutas como propiedades separadas. `check=True` propaga cualquier fallo del constructor y al salir se limpia el JSONL temporal. |
| 44–48 | Leen el argumento del comando y llaman a la construcción con la ruta absoluta del INI. |

En el POM, el perfil `construccion-ini` indica qué clase ejecutar y pasa cada ruta como un argumento independiente. Esto permite destinos con espacios. El constructor sigue publicando el directorio final solo cuando termina. [Programa](../../indexadores/construir_lucene.py) · [POM](../../indexadores/lucene/pom.xml)

### Validación observada

Con la instantánea pequeña del paso 2 y Java 21, el INI construyó un índice en un directorio cuyo nombre tenía espacios. Los archivos `idf.jsonl` y `normas.tsv` coincidieron byte por byte con los obtenidos ejecutando los pasos manualmente. Se comprobó también el rechazo de un destino existente y del perfil B, que aún está pendiente. El comando configura la construcción. La consulta mantiene la invocación del paso 3.
