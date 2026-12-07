"""Lematización conservadora basada en los índices de WordNet 3.0."""
import hashlib
import tarfile

SHA256_WORDNET = "640db279c949a88f61f851dd54ebbb22d003f8b90b85267042ef85a3781d3a52"
REGLAS = {
    "noun": (("s", ""), ("ses", "s"), ("ves", "f"), ("xes", "x"), ("zes", "z"),
             ("ches", "ch"), ("shes", "sh"), ("men", "man"), ("ies", "y")),
    "verb": (("s", ""), ("ies", "y"), ("es", "e"), ("es", ""), ("ed", "e"),
             ("ed", ""), ("ing", "e"), ("ing", "")),
    "adj": (("er", ""), ("est", ""), ("er", "e"), ("est", "e")),
    "adv": (),
}


def cargar_wordnet(ruta):
    archivos = {}
    with ruta.open("rb") as entrada:
        if hashlib.file_digest(entrada, "sha256").hexdigest() != SHA256_WORDNET:
            raise ValueError(f"Se esperaba el archivo original WordNet 3.0: {ruta}")
        entrada.seek(0)
        with tarfile.open(fileobj=entrada, mode="r|gz") as paquete:
            for miembro in paquete:
                nombre = miembro.name.removeprefix("WordNet-3.0/dict/")
                if nombre in {f"index.{tipo}" for tipo in REGLAS} | {f"{tipo}.exc" for tipo in REGLAS}:
                    with paquete.extractfile(miembro) as archivo:
                        archivos[nombre] = archivo.read().decode("ascii").splitlines()

    datos = {}
    for tipo in REGLAS:
        indices = {linea.split()[0] for linea in archivos[f"index.{tipo}"] if linea and not linea[0].isspace()}
        excepciones = {}
        for linea in archivos[f"{tipo}.exc"]:
            forma, *lemas = linea.split()
            excepciones.setdefault(forma, set()).update(lemas)
        datos[tipo] = indices, excepciones
    return datos


def lematizar(termino, wordnet, revisados, protegidos):
    if termino in protegidos or not (termino.isascii() and termino.isalpha()):
        return termino
    if termino in revisados:
        return revisados[termino]

    candidatos = set()
    for tipo, (indices, excepciones) in wordnet.items():
        if termino in indices:
            candidatos.add(termino)
        variantes = excepciones.get(termino)
        if variantes is None:
            variantes = (
                termino[:-len(final)] + reemplazo
                for final, reemplazo in REGLAS[tipo]
                if termino.endswith(final)
            )
        candidatos.update(lema for lema in variantes if lema in indices)
    return candidatos.pop() if len(candidatos) == 1 else termino
