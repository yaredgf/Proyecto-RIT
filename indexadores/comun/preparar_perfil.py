"""Selecciona la transformación léxica que comparten documentos y consultas."""
import json

from .lemas_wordnet import cargar_wordnet, lematizar
from .perfil_a import NOMBRES, normalizar, reglas
from .stopwords import NEGACIONES, cargar_stopwords, filtrar_stopwords
from .tesauro import aplicar_tesauro, cargar_tesauro


def preparar_perfil(perfil, nombres, archivo_ini, opciones):
    if perfil == "A":
        return list
    if perfil not in {"B", "C"}:
        raise ValueError(f"Perfil aún no disponible: {perfil}. Use A, B o C.")

    ruta_wordnet = (archivo_ini.parent / opciones["wordnet"]).resolve()
    wordnet = cargar_wordnet(ruta_wordnet)
    revisados = json.loads(NOMBRES.with_name("lemas-revisados.json").read_text(encoding="utf-8"))
    stopwords = cargar_stopwords()
    protegidos = NEGACIONES | frozenset(nombres.values())

    def lemas(terminos):
        return (lematizar(termino, wordnet, revisados, protegidos) for termino in terminos)

    equivalencias = {}
    if perfil == "C":
        patron = reglas(nombres)
        equivalencias = cargar_tesauro(
            NOMBRES.with_name("tesauro.tsv"),
            lambda variante: lemas(normalizar(variante, nombres, patron)),
        )
    longitudes = sorted({len(clave) for clave in equivalencias}, reverse=True)
    protegidos_filtro = protegidos | frozenset(equivalencias.values())

    def transformar(terminos):
        salida = lemas(terminos)
        if equivalencias:
            salida = aplicar_tesauro(salida, equivalencias, longitudes)
        return list(filtrar_stopwords(salida, stopwords, protegidos_filtro))

    return transformar
