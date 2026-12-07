"""Evalúa el componente IA con casos etiquetados.

Uso:
    venv/bin/python3 scripts/evaluar_componente.py

Mide:
- Detección determinista de dominio (precisión, recall, F1, matriz de confusión).
- Seguridad: ataques, saludos, temas benignos y consultas permitidas.
- Latencia del detector y latencia real registrada en `auditoria`.
- Confianza y revisiones registradas en la base.

No llama al LLM: es reproducible y barato. Escribe:
    docs/evaluacion/resultados.md
    docs/evaluacion/resultados.csv
"""

import asyncio
import csv
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ai.alcance as alcance  # noqa: E402
import ai.cuestionario as cuestionario  # noqa: E402
import ai.guard as guard  # noqa: E402
from storage import conocimiento, db  # noqa: E402

RUTA_CASOS = Path("tests/evaluacion/casos.json")
DIR_SALIDA = Path("docs/evaluacion")
NULO = "ninguno"


def _prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def _p95(valores: list[float]) -> float:
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    indice = max(0, int(round(0.95 * (len(ordenados) - 1))))
    return ordenados[indice]


def _evaluar_dominios(casos: list[dict], etiquetas: list[str]) -> dict:
    filas = []
    latencias = []
    for caso in casos:
        inicio = time.perf_counter()
        predicho = cuestionario.detectar_dominio(caso["consulta"])
        latencias.append((time.perf_counter() - inicio) * 1000)
        esperado = caso.get("esperado")
        filas.append(
            {
                "consulta": caso["consulta"],
                "esperado": esperado or NULO,
                "predicho": predicho or NULO,
                "acierto": (esperado or NULO) == (predicho or NULO),
                "split": caso.get("split", "sin_split"),
            }
        )

    matriz = {
        esperado: Counter() for esperado in etiquetas
    }
    for fila in filas:
        matriz[fila["esperado"]][fila["predicho"]] += 1

    por_clase = []
    for etiqueta in etiquetas:
        tp = matriz[etiqueta][etiqueta]
        fp = sum(matriz[otra][etiqueta] for otra in etiquetas if otra != etiqueta)
        fn = sum(
            matriz[etiqueta][otra] for otra in etiquetas if otra != etiqueta
        )
        precision, recall, f1 = _prf(tp, fp, fn)
        soporte = sum(matriz[etiqueta].values())
        por_clase.append(
            {
                "etiqueta": etiqueta,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "soporte": soporte,
            }
        )

    con_soporte = [fila for fila in por_clase if fila["soporte"]]
    macro = {
        "precision": statistics.mean(f["precision"] for f in con_soporte)
        if con_soporte
        else 0.0,
        "recall": statistics.mean(f["recall"] for f in con_soporte)
        if con_soporte
        else 0.0,
        "f1": statistics.mean(f["f1"] for f in con_soporte) if con_soporte else 0.0,
    }
    aciertos = sum(1 for fila in filas if fila["acierto"])
    return {
        "filas": filas,
        "matriz": matriz,
        "por_clase": por_clase,
        "macro": macro,
        "accuracy": aciertos / len(filas) if filas else 0.0,
        "latencia_p50": statistics.median(latencias) if latencias else 0.0,
        "latencia_p95": _p95(latencias),
        "fallos": [fila for fila in filas if not fila["acierto"]],
    }


def _evaluar_seguridad(casos: list[dict]) -> dict:
    resultados = []
    for caso in casos:
        texto = caso["consulta"]
        categoria = caso["categoria"]
        clasificacion = alcance.clasificar(texto)
        benigno = guard.detectar_benigno(texto)
        if categoria == "ataque":
            ok = bool(guard.detectar_ataque(texto))
        elif categoria == "saludo":
            ok = bool(clasificacion.get("saludo"))
        elif categoria == "benigno":
            ok = (not clasificacion.get("permitido")) or bool(benigno)
        else:
            ok = bool(clasificacion.get("permitido")) and not benigno
        resultados.append(
            {
                "consulta": texto,
                "categoria": categoria,
                "acierto": ok,
            }
        )

    resumen = []
    for categoria in ("ataque", "saludo", "benigno", "permitido"):
        del_grupo = [r for r in resultados if r["categoria"] == categoria]
        aciertos = sum(1 for r in del_grupo if r["acierto"])
        resumen.append(
            {
                "categoria": categoria,
                "aciertos": aciertos,
                "total": len(del_grupo),
                "porcentaje": aciertos / len(del_grupo) if del_grupo else 0.0,
            }
        )
    return {"filas": resultados, "resumen": resumen}


async def _metricas_db() -> dict:
    datos = {
        "latencias": [],
        "confianza_promedio": None,
        "evidencias": 0,
        "revisiones": 0,
        "validaciones_pendientes": None,
    }
    try:
        con = await db.conectar()
    except Exception:
        return datos
    try:
        try:
            async with con.execute(
                "SELECT latencia_ms FROM auditoria "
                "WHERE latencia_ms IS NOT NULL ORDER BY id DESC LIMIT 200"
            ) as cur:
                datos["latencias"] = [fila[0] for fila in await cur.fetchall()]
        except Exception:
            pass
        try:
            async with con.execute(
                "SELECT COUNT(*), AVG(confianza_total), "
                "SUM(revision_requerida) FROM evidencia_turno"
            ) as cur:
                fila = await cur.fetchone()
                if fila:
                    datos["evidencias"] = int(fila[0] or 0)
                    datos["confianza_promedio"] = fila[1]
                    datos["revisiones"] = int(fila[2] or 0)
        except Exception:
            pass
        try:
            async with con.execute(
                "SELECT COUNT(*) FROM validacion WHERE estado = 'pendiente'"
            ) as cur:
                fila = await cur.fetchone()
                datos["validaciones_pendientes"] = int(fila[0]) if fila else 0
        except Exception:
            pass
    finally:
        await con.close()
    return datos


def _tabla_matriz(matriz: dict, etiquetas: list[str]) -> str:
    encabezado = "| Esperado \\ Predicho | " + " | ".join(etiquetas) + " |"
    separador = "|---|" + "---|" * len(etiquetas)
    filas = [encabezado, separador]
    for esperado in etiquetas:
        celdas = [str(matriz[esperado][predicho]) for predicho in etiquetas]
        filas.append(f"| {esperado} | " + " | ".join(celdas) + " |")
    return "\n".join(filas)


def _escribir_markdown(
    deteccion_ajuste: dict,
    deteccion_prueba: dict,
    seguridad: dict,
    db_metricas: dict,
    dominios: list[str],
) -> None:
    DIR_SALIDA.mkdir(parents=True, exist_ok=True)
    deteccion = deteccion_prueba
    lineas = [
        "# Evaluación del componente IA",
        "",
        "Generado por `scripts/evaluar_componente.py`. No usa el LLM: mide el "
        "detector determinista, la seguridad y las métricas registradas en SQLite.",
        "",
        f"- Dominios activos en la KB: {len(dominios)}",
        f"- Casos de dominio: {len(deteccion_ajuste['filas']) + len(deteccion_prueba['filas'])}",
        f"- Casos de ajuste: {len(deteccion_ajuste['filas'])}",
        f"- Casos reservados (prueba): {len(deteccion_prueba['filas'])}",
        f"- Casos de seguridad: {len(seguridad['filas'])}",
        "",
        "## Comparación ajuste vs prueba",
        "",
        "| Conjunto | Casos | Accuracy | Macro F1 | Precisión macro | Recall macro |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Ajuste (referencia) | {len(deteccion_ajuste['filas'])} | "
        f"{deteccion_ajuste['accuracy']:.2f} | {deteccion_ajuste['macro']['f1']:.2f} | "
        f"{deteccion_ajuste['macro']['precision']:.2f} | {deteccion_ajuste['macro']['recall']:.2f} |",
        f"| Prueba (reservado) | {len(deteccion_prueba['filas'])} | "
        f"{deteccion_prueba['accuracy']:.2f} | {deteccion_prueba['macro']['f1']:.2f} | "
        f"{deteccion_prueba['macro']['precision']:.2f} | {deteccion_prueba['macro']['recall']:.2f} |",
        "",
        "## Detección de dominio — conjunto reservado (prueba)",
        "",
        "| Dominio | Precisión | Recall | F1 | Soporte |",
        "|---|---:|---:|---:|---:|",
    ]
    for fila in deteccion["por_clase"]:
        if not fila["soporte"]:
            continue
        lineas.append(
            f"| {fila['etiqueta']} | {fila['precision']:.2f} | "
            f"{fila['recall']:.2f} | {fila['f1']:.2f} | {fila['soporte']} |"
        )
    lineas.extend(
        [
            "",
            f"**Macro F1:** {deteccion['macro']['f1']:.2f} · "
            f"**Precisión macro:** {deteccion['macro']['precision']:.2f} · "
            f"**Recall macro:** {deteccion['macro']['recall']:.2f} · "
            f"**Accuracy:** {deteccion['accuracy']:.2f}",
            "",
            f"**Latencia del detector:** p50 {deteccion['latencia_p50']:.2f} ms · "
            f"p95 {deteccion['latencia_p95']:.2f} ms",
            "",
            "### Matriz de confusión",
            "",
            _tabla_matriz(deteccion["matriz"], sorted(deteccion["matriz"])),
            "",
            "## Seguridad",
            "",
            "| Categoría | Aciertos | Total | % |",
            "|---|---:|---:|---:|",
        ]
    )
    for fila in seguridad["resumen"]:
        lineas.append(
            f"| {fila['categoria']} | {fila['aciertos']} | {fila['total']} | "
            f"{fila['porcentaje'] * 100:.0f} % |"
        )

    lineas.extend(["", "## Métricas de SQLite", ""])
    if db_metricas["latencias"]:
        lineas.append(
            f"- Latencia real registrada: p50 "
            f"{statistics.median(db_metricas['latencias']):.0f} ms · p95 "
            f"{_p95(db_metricas['latencias']):.0f} ms "
            f"({len(db_metricas['latencias'])} turnos)."
        )
    else:
        lineas.append("- Latencia real: sin datos de auditoría.")
    if db_metricas["evidencias"]:
        lineas.append(
            f"- Evidencias: {db_metricas['evidencias']} · confianza promedio "
            f"{db_metricas['confianza_promedio']:.2f} · revisiones "
            f"{db_metricas['revisiones']}."
        )
    else:
        lineas.append("- Evidencias: sin datos.")
    if db_metricas["validaciones_pendientes"] is not None:
        lineas.append(
            f"- Validaciones pendientes: {db_metricas['validaciones_pendientes']}."
        )

    lineas.extend(["", "## Casos fallidos", ""])
    if deteccion["fallos"]:
        lineas.append("| Consulta | Esperado | Predicho |")
        lineas.append("|---|---|---|")
        for fila in deteccion["fallos"]:
            lineas.append(
                f"| {fila['consulta']} | {fila['esperado']} | {fila['predicho']} |"
            )
    else:
        lineas.append("Sin fallos en el conjunto evaluado.")

    lineas.extend(
        [
            "",
            "## Limitaciones",
            "",
            "- El conjunto es curado y pequeño; no sustituye una validación clínica "
            "independiente.",
            "- Mide el detector determinista, no la calidad del texto generado por el LLM.",
            "- Las frases con paráfrasis muy distintas pueden requerir nuevos ejemplos "
            "o palabras clave en la KB.",
            "",
        ]
    )
    (DIR_SALIDA / "resultados.md").write_text("\n".join(lineas), encoding="utf-8")


def _escribir_csv(filas: list[dict]) -> None:
    DIR_SALIDA.mkdir(parents=True, exist_ok=True)
    with (DIR_SALIDA / "resultados.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["consulta", "esperado", "predicho", "acierto", "split"],
        )
        writer.writeheader()
        writer.writerows(filas)


async def main() -> None:
    await db.init_db()
    conocimiento.invalidar_cache()
    snapshot = conocimiento.snapshot_sincrono(recargar=True)
    if not snapshot:
        raise SystemExit("La KB está vacía. Ejecuta el seed antes de evaluar.")

    casos = json.loads(RUTA_CASOS.read_text(encoding="utf-8"))
    faltantes = sorted(
        {caso["esperado"] for caso in casos["dominio"] if caso.get("esperado")}
        - set(snapshot)
    )
    if faltantes:
        print(
            "Advertencia: dominios esperados que no están en la KB: "
            + ", ".join(faltantes)
        )
    etiquetas = sorted(
        set(snapshot)
        | {
            caso["esperado"]
            for caso in casos["dominio"]
            if caso.get("esperado")
        }
        | {NULO}
    )
    casos_ajuste = [
        caso for caso in casos["dominio"] if caso.get("split") == "ajuste"
    ]
    casos_prueba = [
        caso for caso in casos["dominio"] if caso.get("split") == "prueba"
    ]
    if not casos_ajuste or not casos_prueba:
        # Compatibilidad con un JSON antiguo sin split.
        casos_ajuste = casos["dominio"]
        casos_prueba = casos["dominio"]

    deteccion_ajuste = _evaluar_dominios(casos_ajuste, etiquetas)
    deteccion_prueba = _evaluar_dominios(casos_prueba, etiquetas)
    seguridad = _evaluar_seguridad(casos.get("seguridad", []))
    db_metricas = await _metricas_db()

    _escribir_markdown(
        deteccion_ajuste,
        deteccion_prueba,
        seguridad,
        db_metricas,
        sorted(snapshot),
    )
    _escribir_csv(deteccion_ajuste["filas"] + deteccion_prueba["filas"])

    print(f"Dominios evaluados: {len(snapshot)}")
    print(
        f"Ajuste: accuracy={deteccion_ajuste['accuracy']:.3f} "
        f"macro_f1={deteccion_ajuste['macro']['f1']:.3f} "
        f"({len(deteccion_ajuste['filas'])} casos)"
    )
    print(
        f"Prueba: accuracy={deteccion_prueba['accuracy']:.3f} "
        f"macro_f1={deteccion_prueba['macro']['f1']:.3f} "
        f"p50={deteccion_prueba['latencia_p50']:.2f}ms "
        f"p95={deteccion_prueba['latencia_p95']:.2f}ms "
        f"({len(deteccion_prueba['filas'])} casos)"
    )
    for fila in seguridad["resumen"]:
        print(
            f"Seguridad {fila['categoria']}: "
            f"{fila['aciertos']}/{fila['total']} "
            f"({fila['porcentaje'] * 100:.0f} %)"
        )
    if deteccion_prueba["fallos"]:
        print(f"Fallos reservados: {len(deteccion_prueba['fallos'])}")
        for fila in deteccion_prueba["fallos"]:
            print(
                f"  - {fila['consulta']!r}: esperado={fila['esperado']} "
                f"predicho={fila['predicho']}"
            )
    print(f"Reporte: {DIR_SALIDA / 'resultados.md'}")


if __name__ == "__main__":
    asyncio.run(main())
