"""Mide la construcción de los perfiles Lucene sobre una sola instantánea en Linux."""
import argparse
import configparser
import json
import os
import subprocess
import sys
from pathlib import Path
from statistics import median
from time import monotonic, sleep

CONSTRUCTOR = Path(__file__).with_name("construir_lucene.py").resolve()
INTERVALO = 0.05


def rss_arbol_kib(pid):
    pendientes = [pid]
    total = 0
    while pendientes:
        actual = pendientes.pop()
        proceso = Path("/proc") / str(actual)
        try:
            for linea in (proceso / "status").read_text().splitlines():
                if linea.startswith("VmRSS:"):
                    total += int(linea.split()[1])
                    break
            for tarea in (proceso / "task").iterdir():
                try:
                    pendientes.extend(int(hijo) for hijo in (tarea / "children").read_text().split())
                except (FileNotFoundError, ProcessLookupError):
                    continue
        except (FileNotFoundError, ProcessLookupError):
            continue
    return total


def medir_corrida(base, perfil, ronda, inventario, wordnet):
    carpeta = base / f"{ronda}-{perfil}"
    carpeta.mkdir()
    configuracion = configparser.ConfigParser(interpolation=None)
    configuracion["entrada"] = {"inventario": str(inventario)}
    configuracion["normalizacion"] = {"perfil": perfil, "wordnet": str(wordnet)}
    configuracion["salida"] = {"directorio": "indice"}
    ini = carpeta / "lucene.ini"
    with ini.open("w", encoding="utf-8") as salida:
        configuracion.write(salida)

    temporales = carpeta / "temporales"
    temporales.mkdir()
    inicio = monotonic()
    pico = 0
    bytes_temporales = 0
    with (carpeta / "construccion.log").open("wb") as registro:
        with subprocess.Popen([sys.executable, str(CONSTRUCTOR), str(ini)],
                              env={**os.environ, "TMPDIR": str(temporales)},
                              stdout=registro, stderr=subprocess.STDOUT) as proceso:
            while proceso.poll() is None:
                pico = max(pico, rss_arbol_kib(proceso.pid))
                bytes_temporales = max(bytes_temporales, medir_temporales(carpeta, temporales))
                sleep(INTERVALO)
            segundos = monotonic() - inicio
            if proceso.returncode:
                raise RuntimeError(f"Falló el perfil {perfil}. Consulte {carpeta / 'construccion.log'}")

    indice = carpeta / "indice"
    with (indice / "idf.jsonl").open(encoding="utf-8") as entrada:
        vocabulario = 0
        apariciones = 0
        for linea in entrada:
            vocabulario += 1
            apariciones += json.loads(linea)["df"]
    with (indice / "normas.tsv").open(encoding="utf-8") as entrada:
        next(entrada)
        sin_terminos = sum(float(linea.split("\t")[1]) == 0 for linea in entrada)
    return {
        "perfil": perfil, "ronda": ronda, "segundos": segundos, "pico_rss_kib_muestreado": pico,
        "bytes_indice": sum(ruta.stat().st_size for ruta in indice.rglob("*") if ruta.is_file()),
        "pico_bytes_temporales_muestreado": bytes_temporales,
        "vocabulario": vocabulario, "pares_termino_documento": apariciones,
        "documentos_sin_terminos": sin_terminos,
    }


def medir_temporales(carpeta, temporales):
    total = 0
    for raiz in [temporales, *carpeta.glob(".lucene-*")]:
        try:
            for ruta in raiz.rglob("*"):
                if ruta.is_file():
                    total += ruta.stat().st_size
        except FileNotFoundError:
            continue
    return total


def medir(inventario, wordnet, destino):
    destino.mkdir()
    with inventario.open("rb") as entrada:
        documentos = duplicados = 0
        for linea in entrada:
            documentos += 1
            duplicados += len(json.loads(linea).get("duplicados", []))

    corridas = [
        medir_corrida(destino, perfil, ronda, inventario, wordnet)
        for ronda, orden in enumerate(("ABC", "ABC", "BCA", "CAB"))
        for perfil in orden
    ]
    resumen = {}
    for perfil in "ABC":
        tiempos = [r["segundos"] for r in corridas if r["perfil"] == perfil and r["ronda"] != 0]
        resumen[perfil] = {"mediana_segundos": median(tiempos), "min_segundos": min(tiempos),
                           "max_segundos": max(tiempos)}
    informe = {
        "inventario": str(inventario), "documentos_unicos": documentos,
        "documentos_entrada": documentos + duplicados, "intervalo_rss_segundos": INTERVALO,
        "calentamiento": 0, "corridas": corridas, "resumen": resumen,
    }
    (destino / "mediciones.json").write_text(json.dumps(informe, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventario", type=Path)
    parser.add_argument("wordnet", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    medir(args.inventario.resolve(), args.wordnet.resolve(), args.destino.resolve())
