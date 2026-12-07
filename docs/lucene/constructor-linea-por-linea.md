# Constructor Lucene · lectura por líneas

Guía de la versión actual de [ConstructorLucene.java](../../indexadores/lucene/src/main/java/rit/ConstructorLucene.java). Las líneas en blanco separan bloques. Las llaves de cierre aparecen junto a la explicación del bloque que cierran.

Seguiremos una única línea de entrada:

```json
{"doc_id":42,"version_id":7,"tokens":["patch","patch","linux"]}
```

El normalizador preparará esta lista a partir de texto inglés. El constructor lee el arreglo JSON, crea una lista Java y entrega cada elemento a Lucene. Después recorre las listas de apariciones del índice para calcular los pesos.

## Líneas 1–39 · Configuración

| Línea | Explicación |
| --- | --- |
| 1 | Declara el paquete `rit`. El nombre completo de la clase es `rit.ConstructorLucene`. |
| 3 | Importa `JsonFactory`, fábrica de lectores y escritores JSON. |
| 4 | Importa `JsonParser`, que avanza por los elementos de una línea JSON. |
| 5 | Importa `JsonToken`, que distingue objetos, campos, números, cadenas y arreglos. |
| 6 | Importa `IOException` para errores de lectura, escritura y validación de entrada. |
| 7 | Importa `Files` para crear, leer, mover y borrar archivos. |
| 8 | Importa `Path` para representar rutas. |
| 9 | Importa `StandardCopyOption` para solicitar la publicación atómica. |
| 10 | Importa `ArrayList`, la lista que crecerá al leer el arreglo JSON. |
| 11 | Importa `Comparator` para ordenar las rutas durante la limpieza. |
| 12 | Importa `List`, el tipo de la lista de términos. |
| 14 | Importa `TokenStream`, la interfaz que Lucene consume para obtener términos. |
| 15 | Importa el atributo con los caracteres del término actual. |
| 16 | Importa el registro `Document` de Lucene. |
| 17 | Importa `Field`, que usaremos para añadir el contenido indexable. |
| 18 | Importa `FieldType`, que define cómo se indexa el contenido. |
| 19 | Importa `StoredField`, que guarda valores recuperables por documento. |
| 21 | Importa `DirectoryReader` para reabrir el índice escrito. |
| 22 | Importa `IndexOptions` para elegir qué información conservar por término. |
| 23 | Importa `IndexWriter`, que incorpora documentos al índice. |
| 24 | Importa `IndexWriterConfig`, que configura ese escritor. |
| 25 | Importa `MultiTerms`, que expone términos a través de los segmentos. |
| 26 | Importa `PostingsEnum` para recorrer documentos y frecuencias. |
| 27 | Importa `FSDirectory`, el directorio de Lucene en el sistema de archivos. |
| 29 | Declara la clase principal como `final`, sin subclases. |
| 30 | Crea una fábrica JSON reutilizable. |
| 31 | Fija `contenido` como nombre del campo indexado y lo comparte con la consulta dentro del paquete. |
| 34 | Crea la configuración de ese campo. |
| 36 | Abre el bloque estático, que se ejecuta al inicializar la clase. |
| 37 | Indica que el campo se indexa como un flujo de términos. |
| 38 | Conserva los documentos y las frecuencias mediante `DOCS_AND_FREQS`. |
| 39 | Omite las normas internas de Lucene. La norma L2 acordada se escribe en `normas.tsv`. |
| 40–41 | Congela el tipo de campo y cierra el bloque estático. |
| 43 | Define el registro con ID de documento, ID de versión y términos. Sus métodos `docId()`, `versionId()` y `tokens()` recuperan esos valores. |

## Líneas 41–65 · La lista se convierte en un flujo

| Línea | Explicación |
| --- | --- |
| 46 | Declara la clase interna que extiende `TokenStream`. |
| 47 | Guarda la referencia a la lista Java. |
| 48 | Registra el atributo que Lucene leerá en cada llamada. |
| 49 | Declara el cursor del siguiente elemento. |
| 51–53 | El constructor recibe la lista y la asigna a `this.tokens`. |
| 55–59 | Sobrescribe `reset()`. Llama al método padre en la 52 y reinicia el cursor en la 53. |
| 61–62 | Sobrescribe `incrementToken()`, que Lucene llama para pedir el siguiente término. |
| 63–65 | Si el cursor llegó al tamaño de la lista, devuelve `false`. |
| 66 | Limpia el atributo que se usó para el término anterior. |
| 67 | Lee `tokens.get(siguiente)`, escribe ese término en el atributo y avanza el cursor con `++`. |
| 68–70 | Devuelve `true` y cierra el método y la clase interna. |

En el ejemplo, el cursor empieza en 0. Tres llamadas devuelven `true` y escriben `patch`, `patch` y `linux`. La cuarta encuentra el cursor en 3 y devuelve `false`.

## Líneas 67–123 · Construcción y publicación

| Línea | Explicación |
| --- | --- |
| 72–76 | `main` exige dos argumentos. Si falta alguno o sobra, escribe el uso y sale con código 2. |
| 77–78 | Convierte los argumentos a rutas y llama a `construir`. La ruta de salida se vuelve absoluta y se normaliza. |
| 80–83 | Abre el método de construcción y rechaza un destino que ya existe. |
| 84 | Crea una carpeta temporal junto al destino final. |
| 85–86 | Inicia el trabajo y abre el directorio temporal como `FSDirectory`. |
| 87 | Abre la entrada UTF-8 con un lector de texto. |
| 88 | Crea el escritor de Lucene. Los recursos de los bloques `try (...)` se cierran automáticamente. |
| 89–91 | Inicializa el último ID en −1, el número de línea en 0 y declara la variable para el texto leído. |
| 92–93 | Lee una línea. En el ejemplo, el contador sube a 1. El bucle termina cuando la lectura devuelve `null`. |
| 94–95 | Abre el bloque de validación y convierte la línea en una `Entrada` con el método de la 125. |
| 96–99 | Comprueba que el ID sea mayor que el anterior y luego actualiza el valor anterior a 42. |
| 100 | Crea el `Document` vacío de Lucene. |
| 101 | Añade el ID estable 42 como campo almacenado. |
| 102 | Añade la versión 7 como campo almacenado. |
| 103 | Crea el campo `contenido` con `TokensNormalizados` y el tipo definido al inicio. |
| 112 | Entrega el documento al escritor. Lucene consume el flujo descrito en las líneas 41–65. |
| 113–116 | Ante un error de entrada, conserva la causa, añade el número de línea y sale del bucle por excepción. |
| 117–120 | Rechaza un archivo con cero líneas y cierra el escritor y el lector. |
| 121–124 | Abre el índice escrito, llama a `guardarPesos` y cierra el lector y el directorio. |
| 125 | Mueve el directorio temporal completo al destino con `ATOMIC_MOVE`. |
| 126–130 | Si hubo un error, enumera las rutas de la carpeta temporal y las elimina con los descendientes primero. |
| 131–136 | Si falla la limpieza, adjunta ese error al original, relanza el original y cierra el método. |

## Líneas 125–167 · Lectura del JSON

| Línea | Explicación |
| --- | --- |
| 138–140 | Abre un parser sobre la línea y exige que el primer elemento sea `{`. |
| 141–143 | Inicializa los dos IDs en −1 y la lista en `null`, lo que permite detectar campos faltantes. |
| 146–149 | Avanza por los nombres de campos, lee el tipo del valor y elige el caso correspondiente. |
| 150–153 | Valida un entero para `doc_id` y obtiene el valor 42 como `long`. |
| 154–157 | Valida un entero para `version_id` y obtiene el valor 7 como `long`. |
| 158–160 | Envían `tokens`, `menciones` y `codigos_ficha` a `leerLista`. |
| 161–163 | Ignora valores de campos desconocidos, incluidos arreglos u objetos anidados, y cierra el recorrido de campos. |
| 164–165 | Exige que se cierre el objeto y termine la línea JSON. |
| 166 | Comprueba que ambos IDs sean no negativos y que la lista esté presente. Un arreglo vacío es válido. |
| 167–169 | Devuelve la entrada con sus términos y códigos y cierra el parser. |
| 171–181 | Lee el arreglo, verifica que cada elemento sea texto no vacío, conserva repeticiones y devuelve la lista. |
| 183–187 | Define `exigir`. Si la condición es falsa, lanza una excepción con el mensaje recibido. |

## Líneas 189–228 · IDF y normas L2

| Línea | Explicación |
| --- | --- |
| 189 | Abre el método que lee el índice y escribe los archivos de pesos. |
| 190 | Obtiene N, aquí 1. |
| 191 | Crea una casilla de acumulación por documento interno. Aquí empieza como `[0.0]`. |
| 192 | Obtiene el vocabulario del campo `contenido`. |
| 193 | Abre `idf.jsonl` con un escritor JSON. |
| 194 | Desactiva el separador automático. Cada registro recibirá un salto de línea explícito. |
| 195–197 | Si hay términos, obtiene el iterador y avanza por el vocabulario. En el ejemplo procesa `linux` y después `patch`. |
| 198 | Obtiene DF. Ambos términos tienen DF 1 porque aparecen en el mismo y único documento. |
| 199 | Llama a `calcularIdf`, que calcula `1 + ln((N + 1) / (DF + 1))`. Aquí ambos IDF valen 1. |
| 200 | Abre un objeto JSON en la salida. |
| 201 | Escribe el término decodificado en UTF-8. |
| 202 | Escribe el DF. |
| 203 | Escribe el IDF. |
| 204 | Cierra el objeto JSON. |
| 205 | Escribe un salto de línea. |
| 207 | Obtiene la lista de apariciones del término actual con frecuencias. |
| 208 | Recorre los documentos internos de esa lista hasta que Lucene indica el final. |
| 209 | Multiplica TF por IDF. Para `linux` resulta 1 y para `patch` resulta 2. |
| 210 | Suma el cuadrado del peso a la casilla del documento interno 0. La casilla pasa de 0 a 1 y luego a 5. |
| 211–214 | Cierran los recorridos y el escritor de IDF. |
| 215 | Obtiene el mecanismo de lectura de campos almacenados. |
| 216 | Abre `normas.tsv`. |
| 217 | Escribe el encabezado con columnas separadas por tabulaciones. |
| 218 | Recorre los documentos internos. El documento único tiene número interno 0. |
| 219 | Lee el campo almacenado `doc_id` y recupera el ID estable 42. |
| 220 | Escribe 42 junto a la raíz de su acumulador, aproximadamente 2,236. |
| 221–223 | Cierran el bucle, el archivo de normas y el método. |
| 225–227 | Calculan el IDF en un método común para construcción y consulta. |
| 228 | Cierra la clase. |

La salida contiene el índice invertido, dos filas en `idf.jsonl` y una fila de datos en `normas.tsv`. El número interno 0 sirve para acceder al acumulador durante esta ejecución. La norma se guarda junto al ID estable 42 para recuperarla después. [Matemáticas](matematicas.md) · [Plan de implementación](diseno.md)
