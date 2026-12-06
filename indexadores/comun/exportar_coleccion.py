"""Congela una instantánea UTF-8 para ambos indexadores."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from crawler_rit.database import conectar
from crawler_rit.indice import resolver


def versiones_vigentes():
    with conectar() as conexion:
        return conexion.execute("""
            SELECT DISTINCT ON (d.id)
                d.id AS doc_id, v.id AS version_id, v.ruta_texto,
                v.hash_texto AS sha256, d.url_normalizada AS url,
                v.titulo, d.tipo, v.fecha_publicacion, v.fecha_descarga,
                ARRAY(
                    SELECT m.codigo_identificador
                    FROM menciones m
                    WHERE m.id_version = v.id
                    ORDER BY m.codigo_identificador
                ) AS menciones,
                ARRAY(
                    SELECT i.codigo
                    FROM identificadores i
                    WHERE i.id_documento_ficha = d.id
                    ORDER BY i.codigo
                ) AS codigos_ficha
            FROM documentos d
            JOIN versiones v ON v.id_doc = d.id
            WHERE d.estado = 'completada'
              AND d.tipo IN ('ficha', 'aviso_analisis')
            ORDER BY d.id, v.fecha_descarga DESC, v.id DESC
        """).fetchall()


def exportar(filas, destino):
    if destino.exists():
        raise FileExistsError(f"El destino ya existe: {destino}")
    if not filas:
        raise ValueError("La colección no tiene versiones vigentes aceptadas.")

    grupos = {}
    with TemporaryDirectory(prefix=".coleccion-", dir=destino.parent) as temporal:
        raiz = Path(temporal) / "instantanea"
        textos = raiz / "textos"
        textos.mkdir(parents=True)

        for fila in filas:
            contenido = resolver(fila["ruta_texto"]).read_bytes()
            huella = hashlib.sha256(contenido).hexdigest()
            if huella != fila["sha256"]:
                raise ValueError(f"Huella distinta para la versión {fila['version_id']}")
            contenido.decode("utf-8")
            ruta = textos / f"{huella}.txt"
            if huella not in grupos:
                ruta.write_bytes(contenido)
                grupos[huella] = []
            grupos[huella].append({**fila, "ruta_texto": ruta.relative_to(raiz).as_posix()})

        inventario = []
        for grupo in grupos.values():
            grupo.sort(key=lambda fila: (fila["tipo"] != "ficha", fila["doc_id"]))
            representante, *duplicados = grupo
            inventario.append({**representante, "duplicados": duplicados})

        with (raiz / "inventario.jsonl").open("w", encoding="utf-8") as salida:
            for fila in sorted(inventario, key=lambda fila: fila["doc_id"]):
                salida.write(json.dumps(fila, ensure_ascii=False, default=str) + "\n")
        raiz.rename(destino)

    return len(inventario)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path, help="Directorio nuevo para la instantánea")
    argumentos = parser.parse_args()
    cantidad = exportar(versiones_vigentes(), argumentos.destino.resolve())
    print(f"Textos únicos exportados: {cantidad}")
