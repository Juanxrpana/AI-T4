"""Rutas de los botones de acción del chat."""

import pytest

from ai.comun import construir_accion
from ai.schemas import RespuestaOrientacion
from config import RUTAS_FRONTEND, ruta_citas
from main import _accion


def test_ruta_citas_es_directa_y_sin_parametros():
    ruta = ruta_citas()

    assert ruta == RUTAS_FRONTEND["citas"]
    assert ruta.endswith("/Citas/citas")
    assert "?" not in ruta
    assert "especialidad" not in ruta


def test_accion_de_orientacion_solo_lleva_al_modulo_de_citas():
    accion = _accion("Cardiología")

    assert accion["etiqueta"] == "Agendar cita"
    assert accion["ruta"] == "/Citas/citas"
    assert accion["visible"] is True
    assert "?" not in accion["ruta"]


def test_construir_accion_tambien_usa_la_ruta_directa():
    accion = construir_accion(
        RespuestaOrientacion(
            tipo_respuesta="orientacion",
            mensaje="Le sugiero Cardiología.",
            especialidad_sugerida="Cardiología",
        )
    )

    assert accion["etiqueta"] == "Agendar cita"
    assert accion["ruta"] == "/Citas/citas"


@pytest.mark.parametrize("nombre,ruta", sorted(RUTAS_FRONTEND.items()))
def test_rutas_son_absolutas_y_no_protocolo_relativas(nombre, ruta):
    # Un `//host` lo interpreta el navegador como otro dominio.
    assert ruta.startswith("/"), nombre
    assert not ruta.startswith("//"), nombre
    assert "?" not in ruta, nombre
