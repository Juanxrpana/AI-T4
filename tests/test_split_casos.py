"""Contrato del split ajuste/prueba de casos.json."""

import json
from collections import defaultdict
from pathlib import Path


def test_split_70_30_por_dominio():
    datos = json.loads(
        Path("tests/evaluacion/casos.json").read_text(encoding="utf-8")
    )
    casos = datos["dominio"]
    assert all(caso.get("split") in {"ajuste", "prueba"} for caso in casos)

    grupos = defaultdict(list)
    for caso in casos:
        grupos[caso.get("esperado")].append(caso["split"])

    for indices in grupos.values():
        total = len(indices)
        prueba = indices.count("prueba")
        assert 1 <= prueba <= total - 1
        assert 0.2 <= prueba / total <= 0.4

    assert sum(1 for caso in casos if caso["split"] == "prueba") == 16
    assert len(casos) == 52
