# 2. Crear un programa para calcular las frecuencias de las palabras (Salida: Palabra => frecuencia en la colección)

import os
import datetime as dt


ruta = "./Muestra/"


palabra = {}
descartes = ["https://","|","","the", "to", "of", "and", "a", "in", "is", "that", "for", "this", "with", "or", "by", "are", "as", "an", "be", "thread", "-", "on", "cloud", "from", "access", "not", "de", "it", "vulnerability", "mor", "can", "terms", "unit", "all", "your", "use", "level", "data", "source", "we", "used", "&", "will", "which", "these", "name", "but", "our", "value", "private", "at", "typic", "other", "has", "have"]


def ObtenerArchivos ():
    # Filtrar solo archivos (excluye carpetas)
    archivos = [f for f in os.listdir(ruta) if os.path.isfile(os.path.join(ruta, f))]
    return archivos


def FrecuenciaPorArchivo(archivos):
    palabras=[]
    with open(ruta+"www.cisa.gov-news-events-cisa-conferences.txt", "r", encoding="utf-8") as f:
        contenido = f.read()
        # Obtiene todas las palabras tras quitar saltos de línea y separar usando el espacio como separador
        palabras = contenido.strip().replace("\n","").lower().split(" ")

    # Aquí pasa poir todas las palabras y cuenta
    for p in palabras:
        # Limpiar las palabras
        pLimpio = p.replace("`","").replace('"',"").replace(",","")

        # Agregar las palabras
        if (palabra.get(pLimpio) == None):
            palabra[pLimpio] = 1
        else:
            palabra[pLimpio] += 1

    # Aquí se vuela lo que no son palabras como tal
    for p in descartes:
        del palabra[p]



def FrecuenciaPorColeccion(archivos):

    for nombre in archivos:
        print("Vamos por: "+nombre)
        palabras=[]

        with open(ruta+nombre, "r", encoding="utf-8") as f:
            contenido = f.read()
            # Obtiene todas las palabras tras quitar saltos de línea y separar usando el espacio como separador
            palabras = contenido.strip().replace("\n","").lower().split(" ")
    
        # Aquí pasa poir todas las palabras y cuenta
        for p in palabras:
        # Limpiar las palabras
            pLimpio = p.replace("`","").replace('"',"").replace(",","")

            if (palabra.get(pLimpio) == None):
                palabra[pLimpio] = 1
            else:
                palabra[pLimpio] += 1
    
    # Aquí se vuela lo que no son palabras como tal
    for p in descartes:
        if (palabra.get(p) != None):
            del palabra[p]



def main():
    
    archivos = ObtenerArchivos()
    FrecuenciaPorColeccion(archivos)
    #FrecuenciaPorArchivo(archivos)
    #print(palabra)
    with open("resultados.txt", "w", encoding="utf-8") as f:
        for w in sorted(palabra, key=palabra.get, reverse=True):
            f.write(str(w) + " | " + str(palabra[w]) + "\n")
main()
    