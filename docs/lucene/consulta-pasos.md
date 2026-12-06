# Consulta Lucene · Implementación paso a paso

## Paso 1. Contar la TF de la consulta

El constructor crea el índice a partir de documentos que ya traen sus términos en JSONL. La consulta abre ese índice y recibe sus propios términos, también previamente normalizados. La TF de la consulta se cuenta sobre los argumentos del comando. La TF de un documento quedó registrada en sus listas de apariciones al construir el índice.

### Código por líneas

Siga el recorrido en [ConsultaLucene.java](../../indexadores/lucene/src/main/java/rit/ConsultaLucene.java). Las líneas en blanco separan bloques.

| Línea | Qué hace |
| --- | --- |
| 1 | Declara el paquete `rit`. El nombre que Maven ejecuta es `rit.ConsultaLucene`. |
| 3 | Importa `IOException` para informar fallos al abrir o leer el índice. |
| 5 | Importa `Path` para representar la ruta del índice. |
| 11 | Importa `LinkedHashMap` para guardar un contador por término en su orden de primera aparición. |
| 18 | Importa `DirectoryReader`, el lector del índice Lucene. |
| 22 | Importa `FSDirectory` para acceder al directorio en disco. |
| 25 | Declara la clase que ejecuta este paso. |
| 29 | Declara `main`, que recibe los argumentos del comando y puede propagar errores de entrada o salida. |
| 30–33 | Exige como mínimo la ruta y un término. Si solo llega la ruta, muestra el mensaje de uso mediante una excepción. |
| 58 | Convierte el argumento 0 en la ruta del índice. |
| 59 | Abre el directorio de Lucene. |
| 60 | Abre el lector del índice existente. El bloque cerrará el lector y después el directorio. |
| 62 | Crea el mapa vacío. Cada clave es un término y su valor es la TF en la consulta. |
| 63 | Recorre los términos preparados en la línea 37 o leídos del archivo en la 57. |
| 64 | Cada vuelta recibe el término actual del bucle. |
| 64–66 | Rechaza términos vacíos o formados solo por espacios. |
| 71 | `merge` guarda 1 si el término aparece por primera vez. Si ya está presente, `Integer::sum` suma 1 al contador actual. |
| 72 | Termina el bucle al consumir todos los argumentos. |
| 74 | Muestra cuántos documentos contiene el índice. Ese valor será N al calcular el IDF. |
| 75 | Recorre los pares término y TF y escribe cada par separado por una tabulación. |
| 82–83 | Cierran los recursos y el método principal. |

Con `patch patch linux`, la primera llamada a `merge` inserta `patch=1`, la segunda lo cambia a `patch=2` y la tercera inserta `linux=1`. Este paso aún no comprueba si cada término existe en el vocabulario.

### Prueba reproducible

Desde la raíz del proyecto, con Maven y Java 21:

```bash
prueba=$(mktemp -d)
printf '%s\n' '{"doc_id":1,"version_id":1,"tokens":["patch","patch","linux"]}' > "$prueba/tokens.jsonl"

mvn -q -f indexadores/lucene/pom.xml compile exec:java \
  -Dexec.args="$prueba/tokens.jsonl $prueba/indice"

mvn -q -f indexadores/lucene/pom.xml exec:java \
  -Dexec.mainClass=rit.ConsultaLucene \
  -Dexec.args="$prueba/indice patch patch linux"
```

El primer comando Maven usa el constructor por defecto. El segundo selecciona la clase de consulta mediante `-Dexec.mainClass`. Para permitir ambas invocaciones, el POM define la clase predeterminada como propiedad.

Resultado observado con Java 21 y Maven, aparte del aviso de rendimiento de Lucene:

```text
Documentos en el índice: 1
patch   2
linux   1
```

También se comprobó que invocar la consulta con solo la ruta devuelve un error de uso. El [paso 2](#paso-2-preparar-el-vector) añade la resolución del IDF y la normalización del vector. En el código actual, su salida aparece después de estas líneas de diagnóstico. [Plan](diseno.md) · [Matemáticas](matematicas.md)

## Paso 2. Preparar el vector

El paso 1 cuenta las repeticiones de la consulta. El paso 2 pregunta a Lucene cuántos documentos contienen cada término, calcula su peso TF-IDF y divide por la norma L2 de la consulta. La entrada sigue siendo una lista de términos ya normalizados en inglés.

### Líneas añadidas

| Línea | Qué hace |
| --- | --- |
| 21 | Importa `Term`. Un `Term` identifica una palabra dentro de un campo del índice. |
| 81 | Llama al nuevo método después de obtener las TF de la consulta. |
| 85–86 | Declara el método y recibe el lector abierto y las frecuencias. Puede propagar errores de lectura. |
| 86 | Crea un mapa para guardar los pesos TF-IDF antes de normalizar. |
| 87 | Inicializa el acumulador de cuadrados en cero. |
| 88 | Obtiene N, el total de documentos del índice. |
| 89 | Recorre cada par término y frecuencia de la consulta. |
| 90 | Extrae el término de la vuelta actual. |
| 91 | Pregunta por el DF del término en el campo `contenido`. |
| 92–94 | Si el DF es cero, avanza al término siguiente. |
| 95 | Calcula el IDF con la fórmula acordada. |
| 96 | Multiplica la TF de la consulta por el IDF del índice. |
| 97 | Guarda el peso para dividirlo después por la norma común. |
| 98–99 | Suma el cuadrado del peso y termina la vuelta. |
| 102–105 | Si todos los términos quedaron fuera del vocabulario, pide reformular y termina antes de dividir. |
| 107 | Toma la raíz cuadrada de la suma y obtiene la norma L2. |
| 108–109 | Imprime la norma y el encabezado de los pesos. |
| 110 | Divide cada peso entre la norma e imprime el resultado. |
| 111–112 | El método termina en la línea 112. La clase continúa con el paso 3. |

[ConsultaLucene.java](../../indexadores/lucene/src/main/java/rit/ConsultaLucene.java)

### Prueba

Construya el índice pequeño del [paso 1](#paso-1-contar-la-tf-de-la-consulta) y ejecute la misma clase pasando `patch linux linux`:

```bash
mvn -q -f indexadores/lucene/pom.xml compile exec:java \
  -Dexec.mainClass=rit.ConsultaLucene \
  -Dexec.args="$prueba/indice patch linux linux"
```

En el índice de un documento, ambos términos tienen DF 1 e IDF 1. Los pesos sin normalizar son 1 y 2. La línea 99 acumula 1 y luego 5. La línea 107 obtiene la raíz de 5. La línea 110 produce `patch = 0.4472135954999579` y `linux = 0.8944271909999159`. Verifiqué con Java 21 y Maven que coinciden con `1/sqrt(5)` y `2/sqrt(5)`. Una consulta que solo contiene `unknown` produjo el mensaje de reformulación.

El [paso 3](#paso-3-puntuar-y-ordenar-documentos) usa estos pesos para sumar aportes y ordenar documentos. [Plan](diseno.md) · [Matemáticas](matematicas.md)

## Paso 3. Puntuar y ordenar documentos

Dividimos en dos momentos. Primero sumamos `pesoConsultaNormalizado × TFDocumento × IDF` por cada término que el documento comparte con la consulta. Luego dividimos la suma por la norma del documento. Podemos hacer esa división al final porque todos los aportes de un documento usan la misma norma.

### Código por líneas

| Línea de ConsultaLucene.java | Qué hace |
| --- | --- |
| 4, 6–10 | Importan la lectura de archivos, la lista de resultados, el comparador y el mapa de acumulación. |
| 19–20, 23 | Importan el acceso al vocabulario, el recorrido de apariciones y la representación en bytes de un término. |
| 81, 85 | Pasan la ruta del índice al método que prepara el vector para que la puntuación pueda abrir sus normas. |
| 91, 95 | Reutilizan el nombre de campo y el cálculo de IDF del constructor. |
| 111 | Envía los pesos y la norma de la consulta al método que puntúa. |
| 114 | Agrupa el ID estable y el puntaje de un resultado. |
| 116–117 | Declara el método y sus entradas. |
| 118 | Crea el acumulador por número interno de documento. |
| 119 | Abre el iterador de términos del campo indexado. |
| 120–121 | Recorre los términos útiles de la consulta y se posiciona sobre cada uno en Lucene. |
| 122 | Calcula el IDF a partir del DF que devuelve Lucene. |
| 123 | Divide el peso del término en la consulta por su norma. |
| 124 | Obtiene la lista de apariciones del término con sus frecuencias. |
| 125 | Avanza por los documentos de esa lista hasta que se acaba. |
| 129 | Calcula el peso del término en el documento con su TF e IDF. |
| 130–132 | Suma el producto al acumulador del documento y cierra ambos recorridos. |
| 134–136 | Carga las normas, prepara la lectura de campos almacenados y crea la lista de resultados. |
| 137–139 | Por cada documento con aporte, recupera el ID estable y busca su norma. |
| 140–142 | Señala un índice incompleto si falta una norma válida para un documento con coincidencias. |
| 143–144 | Divide el producto acumulado por la norma y agrega el resultado. |
| 146 | Ordena por coseno descendente y luego por ID ascendente. |
| 147–195 | Imprime el encabezado y hasta 50 resultados, y cierra el método. |
| 197–202 | Abre el método de lectura de normas y verifica el encabezado del TSV. |
| 203–208 | Lee cada línea, separa las dos columnas por tabulaciones y comprueba su cantidad. |
| 209–214 | Convierte el ID y la norma, los guarda y detecta IDs duplicados. |
| 215–219 | Convierte un valor numérico ilegible en un error con el contexto de la fila y cierra el archivo. |
| 159–161 | Devuelve las normas y cierra el método y la clase. |

En el constructor, la línea 31 comparte el nombre `contenido` dentro del paquete. La línea 199 llama a `calcularIdf` y las 225–227 implementan la fórmula usada por ambos programas. [ConsultaLucene.java](../../indexadores/lucene/src/main/java/rit/ConsultaLucene.java) · [ConstructorLucene.java](../../indexadores/lucene/src/main/java/rit/ConstructorLucene.java)

### Prueba reproducible

```bash
prueba=$(mktemp -d)
cat > "$prueba/tokens.jsonl" <<'JSONL'
{"doc_id":42,"version_id":1,"tokens":["patch","patch","linux"]}
{"doc_id":84,"version_id":2,"tokens":["patch","windows"]}
{"doc_id":99,"version_id":3,"tokens":["linux","linux","patch"]}
JSONL

mvn -q -f indexadores/lucene/pom.xml compile exec:java \
  -Dexec.args="$prueba/tokens.jsonl $prueba/indice"

mvn -q -f indexadores/lucene/pom.xml exec:java \
  -Dexec.mainClass=rit.ConsultaLucene \
  -Dexec.args="$prueba/indice patch linux unknown"
```

Resultado observado con Java 21. `unknown` se ignora al calcular el vector:

| ID estable | Coseno |
| --- | ---: |
| 146 | 0,9582646897980635 |
| 86 | 0,9432668510216812 |
| 131 | 0,3119172480155738 |

En el documento 84, la línea 107 acumula únicamente el aporte de `patch`. La línea 120 divide por la norma de `patch windows`. También se comprobó que, ante dos puntajes de 1, sale primero el ID menor y un documento sin términos queda fuera del resultado.

Este paso cubre la consulta temática con términos ya normalizados. El paso 4 añade la paginación y el paso 5 añade las consultas por códigos. [Plan](diseno.md)

## Paso 4. Paginar los resultados

Se ordena primero por coseno y por ID en caso de empate. La página solo determina qué parte de la clasificación se muestra.

| Línea de ConsultaLucene.java | Qué hace |
| --- | --- |
| 32 | Documenta `--pagina N` como opción antes de los términos o de `--tokens-archivo`. |
| 37 | Usa la primera página cuando el usuario omite la opción. |
| 38–41 | Detectan la opción y exigen número y consulta. |
| 42–46 | Convierten el número y muestran un error si no es un entero. |
| 47–49 | Rechazan la página cero y los números negativos. |
| 50–51 | Retiran la opción y su número de la lista que se usará para obtener los términos. |
| 75, 84–86, 111, 116–117 | Llevan la página elegida desde el comando hasta el método que presenta los resultados. |
| 146–147 | Ordenan los resultados e imprimen el encabezado. |
| 152 | Calcula cuántos resultados saltar. Con página 2, `(2 - 1) × 10 = 10`. El cálculo usa `long` para evitar desbordar un entero al multiplicar. |
| 153–154 | Toman como máximo los primeros 50 del orden global. |
| 155 | Saltan los resultados de las páginas anteriores. |
| 156–157 | Imprimen hasta diez filas de la página elegida. |

### Prueba observada

Se construyó un corpus de 52 documentos con ID del 1 al 52 y el mismo término `patch`. Todos empataron en coseno, por lo que el orden lo determinó el ID. La página predeterminada mostró 1–10, la página 2 mostró 11–20 y la 5 mostró 41–50. La página 6 salió vacía y la página 0 produjo el error de validación.

Para consultar la página 2 de un índice existente:

```bash
mvn -q -f indexadores/lucene/pom.xml compile exec:java \
  -Dexec.mainClass=rit.ConsultaLucene \
  -Dexec.args="$prueba/indice --pagina 2 patch"
```

La misma opción funciona con `--tokens-archivo` si se coloca antes de esa opción. [Código de consulta](../../indexadores/lucene/src/main/java/rit/ConsultaLucene.java)

## Paso 5. Buscar por códigos exactos y filtrar consultas mixtas

La consulta reconoce CVE, CWE y CAPEC por su forma completa y separa esos códigos de las palabras temáticas. Lucene mantiene un campo exacto para las menciones y para el código propio de cada ficha. Los índices anteriores a este cambio siguen sirviendo para consultas temáticas. Reconstruya el índice desde la instantánea para habilitar los códigos. Si necesita distinguir las fichas de sus menciones, vuelva a exportar el inventario para incluir `codigos_ficha`.

| Archivo y líneas | Qué hacen |
| --- | --- |
| `exportar_coleccion.py`, 19–30 | Recuperan las menciones de la versión vigente y los identificadores asociados a esa ficha en PostgreSQL. |
| `perfil_a.py`, 84–90 | Pasan ambas listas al JSONL junto a los términos. Un inventario anterior aporta listas vacías para los campos ausentes. |
| `ConstructorLucene.java`, 32–33, 43–44 | Definen los campos y agregan las listas al registro de entrada. |
| `ConstructorLucene.java`, 104–112 | Indexan códigos completos en mayúsculas con `StringField`. Almacenan aparte el código propio de la ficha para poder darle prioridad. |
| `ConstructorLucene.java`, 144–145, 158–160, 167 | Tratan las listas de códigos como opcionales, las procesan y construyen el registro. |
| `ConstructorLucene.java`, 171–181 | Validan y leen un arreglo de cadenas, tanto para los términos como para los códigos. |
| `ConsultaLucene.java`, 26–27, 61–71 | Reconocen el patrón y dividen la entrada entre un conjunto de códigos y un mapa de frecuencias temáticas. |
| `ConsultaLucene.java`, 75–80 | Obtienen los documentos admitidos y seleccionan la ruta de coincidencia exacta o la de coseno. |
| `ConsultaLucene.java`, 126–128 | En una consulta mixta, saltan el documento si falta alguno de los códigos. |
| `ConsultaLucene.java`, 151–154 | Reutilizan la paginación en ambos tipos de búsqueda. |
| `ConsultaLucene.java`, 156–173 | Abren la lista de apariciones de cada código y conservan la intersección. Si una lista está vacía, ningún documento cumple todos los códigos. |
| `ConsultaLucene.java`, 176–191 | Recuperan los IDs estables y los códigos propios de ficha. Ordenan las fichas correspondientes primero y luego aplican la página pedida. |

[Exportador](../../indexadores/comun/exportar_coleccion.py) · [Constructor](../../indexadores/lucene/src/main/java/rit/ConstructorLucene.java) · [Consulta](../../indexadores/lucene/src/main/java/rit/ConsultaLucene.java)

### Prueba observada

En un corpus de cuatro filas, los documentos 2 y 5 mencionaban `CVE-2024-1234`, la ficha era el documento 8 y el documento 10 solo contenía el código en el texto de prueba sin metadatos de mención. La búsqueda exacta devolvió 8, 2 y 5 en ese orden. Al consultar `CVE-2024-1234 CWE-79 patch`, solo quedó el documento 2, que tenía ambos códigos y un puntaje positivo. Con `CAPEC-100 patch` no hubo filas. La consulta temática `patch` siguió recuperando 2, 5 y 10. Se ejecutó con Java 21 y Maven.
