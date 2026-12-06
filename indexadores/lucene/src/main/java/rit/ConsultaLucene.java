package rit;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.BitSet;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Stream;
import org.apache.lucene.index.DirectoryReader;
import org.apache.lucene.index.MultiTerms;
import org.apache.lucene.index.PostingsEnum;
import org.apache.lucene.index.Term;
import org.apache.lucene.store.FSDirectory;
import org.apache.lucene.util.BytesRef;

public final class ConsultaLucene {
    private static final Pattern CODIGO = Pattern.compile(
            "(?:CVE-[0-9]{4}-[0-9]{4,}|(?:CWE|CAPEC)-[0-9]+)", Pattern.CASE_INSENSITIVE);

    public static void main(String[] argumentos) throws IOException {
        if (argumentos.length < 2) {
            throw new IllegalArgumentException(
                    "Uso: ConsultaLucene <directorio-indice> [--pagina N] <termino>... | --tokens-archivo <ruta>");
        }

        Path ruta = Path.of(argumentos[0]);
        var tokens = Arrays.asList(argumentos).subList(1, argumentos.length);
        int pagina = 1;
        if ("--pagina".equals(tokens.getFirst())) {
            if (tokens.size() < 3) {
                throw new IllegalArgumentException("--pagina requiere un número y una consulta");
            }
            try {
                pagina = Integer.parseInt(tokens.get(1));
            } catch (NumberFormatException error) {
                throw new IllegalArgumentException("La página debe ser un entero positivo", error);
            }
            if (pagina < 1) {
                throw new IllegalArgumentException("La página debe ser un entero positivo");
            }
            tokens = tokens.subList(2, tokens.size());
        }
        if ("--tokens-archivo".equals(tokens.getFirst())) {
            if (tokens.size() != 2) {
                throw new IllegalArgumentException("--tokens-archivo requiere una ruta");
            }
            tokens = Files.readAllLines(Path.of(tokens.get(1)));
        }
        try (var directorio = FSDirectory.open(ruta);
             var lector = DirectoryReader.open(directorio)) {
            var frecuencias = new LinkedHashMap<String, Integer>();
            var codigos = new LinkedHashSet<String>();
            for (String termino : tokens) {
                if (termino.isBlank()) {
                    throw new IllegalArgumentException("Un término de la consulta no puede estar vacío.");
                }
                if (CODIGO.matcher(termino).matches()) {
                    codigos.add(termino.toUpperCase(Locale.ROOT));
                } else {
                    frecuencias.merge(termino, 1, Integer::sum);
                }
            }

            System.out.println("Documentos en el índice: " + lector.numDocs());
            frecuencias.forEach((termino, tf) -> System.out.println(termino + "\t" + tf));
            BitSet admitidos = codigos.isEmpty() ? null : filtrarCodigos(lector, codigos);
            if (!codigos.isEmpty() && frecuencias.isEmpty()) {
                mostrarExactos(lector, codigos, admitidos, pagina);
            } else {
                mostrarVectorConsulta(lector, ruta, frecuencias, pagina, admitidos);
            }
        }
    }

    private static void mostrarVectorConsulta(DirectoryReader lector, Path ruta,
                                              LinkedHashMap<String, Integer> frecuencias, int pagina, BitSet admitidos)
            throws IOException {
        var pesos = new LinkedHashMap<String, Double>();
        double sumaCuadrados = 0.0;
        int totalDocumentos = lector.numDocs();
        for (var entrada : frecuencias.entrySet()) {
            String termino = entrada.getKey();
            int df = lector.docFreq(new Term(ConstructorLucene.CONTENIDO, termino));
            if (df == 0) {
                continue;
            }
            double idf = ConstructorLucene.calcularIdf(totalDocumentos, df);
            double peso = entrada.getValue() * idf;
            pesos.put(termino, peso);
            sumaCuadrados += peso * peso;
        }

        if (pesos.isEmpty()) {
            System.out.println("Ningún término está en el vocabulario. Reformule la consulta.");
            return;
        }

        double norma = Math.sqrt(sumaCuadrados);
        System.out.println("Norma L2 de la consulta: " + norma);
        System.out.println("Término\tPeso normalizado");
        pesos.forEach((termino, peso) -> System.out.println(termino + "\t" + (peso / norma)));
        mostrarResultados(lector, ruta, pesos, norma, pagina, admitidos);
    }

    private record Resultado(long id, double coseno) {}

    private static void mostrarResultados(DirectoryReader lector, Path ruta, LinkedHashMap<String, Double> pesos,
                                          double normaConsulta, int pagina, BitSet admitidos) throws IOException {
        var productos = new HashMap<Integer, Double>();
        var terminos = MultiTerms.getTerms(lector, ConstructorLucene.CONTENIDO).iterator();
        for (var entrada : pesos.entrySet()) {
            terminos.seekExact(new BytesRef(entrada.getKey()));
            double idf = ConstructorLucene.calcularIdf(lector.numDocs(), terminos.docFreq());
            double pesoConsulta = entrada.getValue() / normaConsulta;
            var apariciones = terminos.postings(null, PostingsEnum.FREQS);
            for (int doc = apariciones.nextDoc(); doc != PostingsEnum.NO_MORE_DOCS; doc = apariciones.nextDoc()) {
                if (admitidos != null && !admitidos.get(doc)) {
                    continue;
                }
                double pesoDocumento = apariciones.freq() * idf;
                productos.merge(doc, pesoConsulta * pesoDocumento, Double::sum);
            }
        }

        var normas = leerNormas(ruta.resolve("normas.tsv"));
        var campos = lector.storedFields();
        var resultados = new ArrayList<Resultado>();
        for (var entrada : productos.entrySet()) {
            long id = campos.document(entrada.getKey()).getField("doc_id").numericValue().longValue();
            Double normaDocumento = normas.get(id);
            if (normaDocumento == null || !Double.isFinite(normaDocumento) || normaDocumento <= 0.0) {
                throw new IOException("Norma L2 ausente o inválida para doc_id " + id);
            }
            resultados.add(new Resultado(id, entrada.getValue() / normaDocumento));
        }

        resultados.sort(Comparator.comparingDouble(Resultado::coseno).reversed().thenComparingLong(Resultado::id));
        System.out.println("doc_id\tcoseno");
        pagina(resultados, pagina).forEach(r -> System.out.println(r.id() + "\t" + r.coseno()));
    }

    private static <T> Stream<T> pagina(List<T> resultados, int pagina) {
        long inicio = (pagina - 1L) * 10;
        return resultados.stream().limit(50).skip(inicio).limit(10);
    }

    private static BitSet filtrarCodigos(DirectoryReader lector, Set<String> codigos) throws IOException {
        var admitidos = new BitSet(lector.maxDoc());
        admitidos.set(0, lector.maxDoc());
        for (String codigo : codigos) {
            var coincidencias = new BitSet(lector.maxDoc());
            var apariciones = MultiTerms.getTermPostingsEnum(
                    lector, ConstructorLucene.CODIGO, new BytesRef(codigo), PostingsEnum.NONE);
            if (apariciones != null) {
                for (int doc = apariciones.nextDoc(); doc != PostingsEnum.NO_MORE_DOCS; doc = apariciones.nextDoc()) {
                    coincidencias.set(doc);
                }
            }
            admitidos.and(coincidencias);
            if (admitidos.isEmpty()) {
                break;
            }
        }
        return admitidos;
    }

    private record Exacto(long id, boolean ficha) {}

    private static void mostrarExactos(DirectoryReader lector, Set<String> codigos, BitSet admitidos, int pagina)
            throws IOException {
        var resultados = new ArrayList<Exacto>();
        var campos = lector.storedFields();
        for (int doc = admitidos.nextSetBit(0); doc >= 0; doc = admitidos.nextSetBit(doc + 1)) {
            var registro = campos.document(doc);
            long id = registro.getField("doc_id").numericValue().longValue();
            boolean ficha = Arrays.stream(registro.getValues(ConstructorLucene.CODIGO_FICHA)).anyMatch(codigos::contains);
            resultados.add(new Exacto(id, ficha));
        }
        resultados.sort(Comparator.comparing(Exacto::ficha).reversed().thenComparingLong(Exacto::id));
        System.out.println("doc_id\ttipo_coincidencia");
        pagina(resultados, pagina).forEach(
                r -> System.out.println(r.id() + "\t" + (r.ficha() ? "ficha" : "mencion")));
    }

    private static HashMap<Long, Double> leerNormas(Path ruta) throws IOException {
        var normas = new HashMap<Long, Double>();
        try (var lector = Files.newBufferedReader(ruta)) {
            if (!"doc_id\tnorma_l2".equals(lector.readLine())) {
                throw new IOException("Encabezado inválido en " + ruta);
            }
            String linea;
            while ((linea = lector.readLine()) != null) {
                String[] columnas = linea.split("\t", -1);
                if (columnas.length != 2) {
                    throw new IOException("Fila inválida en " + ruta + ": " + linea);
                }
                try {
                    long id = Long.parseLong(columnas[0]);
                    double norma = Double.parseDouble(columnas[1]);
                    if (normas.putIfAbsent(id, norma) != null) {
                        throw new IOException("Norma duplicada para doc_id " + id);
                    }
                } catch (NumberFormatException error) {
                    throw new IOException("Fila inválida en " + ruta + ": " + linea, error);
                }
            }
        }
        return normas;
    }
}
