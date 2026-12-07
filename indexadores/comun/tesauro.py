"""Unifica expresiones equivalentes en el flujo de términos."""
import re


def cargar_tesauro(ruta, preparar):
    equivalencias = {}
    with ruta.open(encoding="utf-8") as archivo:
        for numero, linea in enumerate(archivo, 1):
            contenido = linea.strip()
            if not contenido or contenido.startswith("#"):
                continue
            columnas = contenido.split("\t")
            if len(columnas) != 2 or not re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", columnas[1]):
                raise ValueError(f"Equivalencia inválida en {ruta}:{numero}")
            variante, canonico = columnas
            clave = tuple(preparar(variante))
            if not clave or equivalencias.setdefault(clave, canonico) != canonico:
                raise ValueError(f"Variante vacía o contradictoria en {ruta}:{numero}")
    return equivalencias


def aplicar_tesauro(terminos, equivalencias, longitudes):
    terminos = list(terminos)
    posicion = 0
    while posicion < len(terminos):
        for longitud in longitudes:
            clave = tuple(terminos[posicion:posicion + longitud])
            if len(clave) == longitud and clave in equivalencias:
                yield equivalencias[clave]
                posicion += longitud
                break
        else:
            yield terminos[posicion]
            posicion += 1
