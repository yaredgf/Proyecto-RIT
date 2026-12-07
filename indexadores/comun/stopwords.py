"""Filtra stopwords inglesas conservando negaciones y términos protegidos."""
from pathlib import Path

LISTA_INGLESA = Path(__file__).resolve().parents[2] / "config/stopwords_en.txt"
NEGACIONES = frozenset({"no", "not", "nor"})


def cargar_stopwords(ruta=LISTA_INGLESA):
    with ruta.open(encoding="utf-8") as entrada:
        palabras = {linea.strip().casefold() for linea in entrada}
    return frozenset(
        palabra for palabra in palabras
        if palabra and not palabra.startswith("#") and palabra not in NEGACIONES
    )


def filtrar_stopwords(terminos, stopwords, nombres_protegidos=()):
    nombres_protegidos = frozenset(nombres_protegidos)
    for termino in terminos:
        if (
            termino not in stopwords
            or termino in NEGACIONES
            or termino in nombres_protegidos
            or termino.startswith(("cve-", "cwe-", "capec-", "fecha:"))
            or termino.lstrip("+-")[:1].isdigit()
        ):
            yield termino
