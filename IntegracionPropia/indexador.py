import threading
import time
import json
import os
from pathlib import Path

import datetime as dt



BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR.parents[1] / "config" / "settingsCrawler.json"
TESAURO_PATH = BASE_DIR / "tesauro.txt"
INDICE_URL_PATH = BASE_DIR / "indiceUrl.txt"
MUESTRA_PATH = BASE_DIR / "Texto/"


palabra = {}
descartes = ["https://","|","","the", "to", "of", "and", "a", "in", "is", "that", "for", "this", "with", "or", "by", "are", "as", "an", "be", "thread", "-", "on", "cloud", "from", "access", "not", "de", "it", "vulnerability", "mor", "can", "terms", "unit", "all", "your", "use", "level", "data", "source", "we", "used", "&", "will", "which", "these", "name", "but", "our", "value", "private", "at", "typic", "other", "has", "have"]

def ObtenerTesauro():
    with open(TESAURO_PATH, "r", encoding="utf-8") as f:
        contenido = f.read()
        tesauro = contenido.split("\n")
        return tesauro

def ObtenerArchivos ():
    # Obtiene la lista de archivos del indice de urls
    archivos = []
    with open(INDICE_URL_PATH, "r", encoding="utf-8") as f:
            contenido = f.read()
            lista = contenido.split("\n")
            for elemento in lista:
                archivos.append(elemento.split("||")[0]+".txt")
                 
    # Filtrar solo archivos (excluye carpetas)
    #archivos = [f for f in os.listdir(MUESTRA_PATH) if os.path.isfile(os.path.join(MUESTRA_PATH, f))]
    return archivos


def Binarizar(tesauro, texto):
    lista = [0 for i in range(len(tesauro) // 8)]

    for idx, palabra in enumerate(tesauro):
                if palabra in texto:
                    lista[idx // 8] += 2**(7-(idx % 8))
    return lista

def GenerarIndice(tesauro, archivos):
    # Esto es para hacer la lista de bytes, toda en 0
    lista = []
    for archivo in archivos:
        print("Trabajando en: "+archivo)
        try:
            with open(MUESTRA_PATH / archivo, "r", encoding="utf-8") as f:
                contenido = f.read()
                documento = Binarizar(tesauro, contenido)
                lista.extend(documento)   
        except:
            print("Error en: "+ archivo)

    # Guarda el indice
    with open(BASE_DIR / "indice.bin", "wb") as f:
        f.write(bytes(lista))



def main ():
    # Primero ocupa el tesauro
    tesauro = ObtenerTesauro()
    archivos = ObtenerArchivos()
    indices = []
    GenerarIndice(tesauro, archivos)


main()

