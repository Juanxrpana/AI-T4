"""AI-TOOL: la traza de herramientas es por petición (ContextVar)."""

from ai import traza


def test_iniciar_limpia_la_traza():
    traza.iniciar()
    traza.registrar("mis_datos")
    traza.registrar("buscar_paciente")
    assert traza.leer() == ["mis_datos", "buscar_paciente"]

    traza.iniciar()
    assert traza.leer() == []


def test_leer_devuelve_una_copia():
    traza.iniciar()
    traza.registrar("listar_doctores")
    copia = traza.leer()
    copia.append("intruso")
    assert traza.leer() == ["listar_doctores"]
