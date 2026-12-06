"""Construye el índice Lucene a partir del INI del Proyecto II."""
import argparse
import configparser
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from comun.perfil_a import NOMBRES, documentos, normalizar, reglas
from comun.preparar_perfil import preparar_perfil

POM = Path(__file__).resolve().parent / "lucene/pom.xml"


def construir(archivo_ini, consulta=None):
    configuracion = configparser.ConfigParser(interpolation=None)
    with archivo_ini.open(encoding="utf-8") as entrada:
        configuracion.read_file(entrada)

    opciones = configuracion["normalizacion"]
    nombres = json.loads(NOMBRES.read_text(encoding="utf-8"))
    transformar = preparar_perfil(opciones["perfil"], nombres, archivo_ini, opciones)
    if consulta is not None:
        for termino in transformar(normalizar(consulta, nombres, reglas(nombres))):
            print(termino)
        return

    inventario = (archivo_ini.parent / configuracion["entrada"]["inventario"]).resolve()
    destino = (archivo_ini.parent / configuracion["salida"]["directorio"]).resolve()
    if destino.exists():
        raise FileExistsError(f"El destino ya existe: {destino}")

    with TemporaryDirectory(prefix="rit-lucene-") as temporal:
        tokens = Path(temporal) / "tokens.jsonl"
        with tokens.open("w", encoding="utf-8") as salida:
            for documento in documentos(inventario, nombres, transformar):
                salida.write(json.dumps(documento, ensure_ascii=False) + "\n")

        subprocess.run(
            [
                "mvn", "-f", str(POM), "-Pconstruccion-ini",
                f"-Drit.tokens={tokens}", f"-Drit.destino={destino}",
                "compile", "exec:java",
            ],
            check=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("configuracion", type=Path)
    parser.add_argument("--consulta", help="Normaliza una consulta con el perfil del INI")
    argumentos = parser.parse_args()
    construir(argumentos.configuracion.resolve(), argumentos.consulta)
