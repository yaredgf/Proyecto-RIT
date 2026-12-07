"""Convierte una instantánea UTF-8 en términos del perfil A."""
import argparse
import hashlib
import json
import re
import unicodedata
from datetime import date
from decimal import Decimal
from pathlib import Path

MESES = {
    nombre: i
    for i, nombre in enumerate(
        "january february march april may june july august september october november december".split(), 1
    )
}
MESES.update({nombre[:3]: i for nombre, i in MESES.items()})
MES = "|".join(MESES)
NUMERO = r"[+-]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?"
TERMINO = r"[^\W_]+(?:[-_.][^\W_]+)*"
NOMBRES = Path(__file__).resolve().parents[2] / "config/indexacion/nombres.json"


def reglas(nombres):
    aliases = "|".join(re.escape(nombre) for nombre in sorted(nombres, key=len, reverse=True))
    return re.compile(
        rf"(?<!\w)(?:"
        rf"(?P<codigo>(?:cve-[0-9]{{4}}-[0-9]{{4,}}|(?:cwe|capec)-[0-9]+))(?![\w-])|"
        rf"(?P<iso>[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}})(?![\w-])|"
        rf"(?P<ingles>(?:{MES}) [0-9]{{1,2}},? [0-9]{{4}}|[0-9]{{1,2}} (?:{MES}) [0-9]{{4}})(?!\w)|"
        rf"(?P<nombre>{aliases})(?!\w)(?: (?P<version>[0-9]+(?:\.[0-9]+)*)(?![\w-]|[.,][0-9]|\.[^\W_]))?|"
        rf"(?P<version_suelta>[0-9]+(?:\.[0-9]+){{2,}})(?![\w-]|\.[\w])|"
        rf"(?P<numero>{NUMERO})(?![\w-]|[.,][0-9]|\.[^\W_])|"
        rf"(?P<termino>{TERMINO}))"
    )


def normalizar_fecha(iso, ingles):
    try:
        if iso:
            return date.fromisoformat(iso).isoformat()
        primero, segundo, anio = ingles.replace(",", "").split()
        mes, dia = (primero, segundo) if primero in MESES else (segundo, primero)
        return date(int(anio), MESES[mes], int(dia)).isoformat()
    except ValueError:
        return None


def normalizar(texto, nombres, patron):
    texto = " ".join(unicodedata.normalize("NFKC", texto).casefold().split())
    for coincidencia in patron.finditer(texto):
        campos = coincidencia.groupdict()
        if campos["iso"] or campos["ingles"]:
            fecha = normalizar_fecha(campos["iso"], campos["ingles"])
            if fecha:
                yield f"fecha:{fecha}"
            else:
                yield from re.findall(TERMINO, coincidencia.group())
        elif campos["nombre"]:
            yield nombres[campos["nombre"]]
            if campos["version"]:
                yield campos["version"]
        elif campos["numero"]:
            numero = Decimal(campos["numero"].replace(",", ""))
            canonico = format(numero, "f")
            yield canonico.rstrip("0").rstrip(".") if "." in canonico else canonico
        else:
            yield coincidencia.group()


def documentos(inventario, nombres, transformar=list):
    raiz = inventario.parent.resolve()
    patron = reglas(nombres)
    with inventario.open(encoding="utf-8") as entrada:
        for linea in entrada:
            fila = json.loads(linea)
            relativa = Path(fila["ruta_texto"])
            ruta = (raiz / relativa).resolve()
            if relativa.is_absolute() or not ruta.is_relative_to(raiz):
                raise ValueError(f"Ruta fuera de la instantánea: {relativa}")
            cuerpo = ruta.read_bytes()
            if hashlib.sha256(cuerpo).hexdigest() != fila["sha256"]:
                raise ValueError(f"Huella distinta para la versión {fila['version_id']}")
            yield {
                "doc_id": fila["doc_id"],
                "version_id": fila["version_id"],
                "menciones": fila.get("menciones", []),
                "codigos_ficha": fila.get("codigos_ficha", []),
                "tokens": transformar(normalizar(cuerpo.decode("utf-8"), nombres, patron)),
            }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    origen = parser.add_mutually_exclusive_group(required=True)
    origen.add_argument("inventario", type=Path, nargs="?")
    origen.add_argument("--consulta", help="Texto en inglés de la consulta")
    argumentos = parser.parse_args()
    nombres = json.loads(NOMBRES.read_text(encoding="utf-8"))
    if argumentos.consulta is not None:
        for termino in normalizar(argumentos.consulta, nombres, reglas(nombres)):
            print(termino)
    else:
        for documento in documentos(argumentos.inventario, nombres):
            print(json.dumps(documento, ensure_ascii=False))
