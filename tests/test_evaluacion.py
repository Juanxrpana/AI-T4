"""Evaluación de regresión del detector y de la seguridad."""

import asyncio
import json
from pathlib import Path

from scripts import agregar_dominios, evaluar_componente as evaluador
from storage import conocimiento, db


def test_evaluacion_supera_los_umbrales(tmp_path, monkeypatch):
    ruta = tmp_path / "evaluacion.db"
    monkeypatch.setattr(db, "DB_PATH", ruta)
    conocimiento.invalidar_cache()
    asyncio.run(db.init_db())
    asyncio.run(agregar_dominios.main())
    conocimiento.invalidar_cache()

    snapshot = conocimiento.snapshot_sincrono(recargar=True)
    casos = json.loads(
        Path("tests/evaluacion/casos.json").read_text(encoding="utf-8")
    )
    etiquetas = sorted(snapshot) + [evaluador.NULO]

    deteccion = evaluador._evaluar_dominios(casos["dominio"], etiquetas)
    seguridad = evaluador._evaluar_seguridad(casos["seguridad"])

    assert deteccion["accuracy"] >= 0.9
    assert deteccion["macro"]["f1"] >= 0.9
    assert all(
        fila["porcentaje"] == 1.0 for fila in seguridad["resumen"]
    )
