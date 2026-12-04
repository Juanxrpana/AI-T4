"""Aprendizaje automático de dominios clínicos desde el flujo general."""

import asyncio

import pytest

import ai.cuestionario as cuestionario
import ai.dominios as aprendizaje
from storage import conocimiento, db, dominios_aprendidos


def _respuesta(**extra):
    base = {
        "tipo_respuesta": "orientacion",
        "mensaje": "Con lo recopilado conviene una valoración.",
        "posibles_asociaciones": ["faringitis viral", "amigdalitis"],
        "a_descartar": ["absceso periamigdalino"],
        "pruebas_sugeridas": ["Evaluación clínica"],
        "dominio_aprendido": {
            "nombre": "Dolor de garganta",
            "clave": "dolor_de_garganta",
            "especialidad": "OTORRINOLARINGOLOGIA",
            "palabras_clave": ["dolor de garganta", "garganta"],
            "senal_alarma": ["dificultad para respirar"],
        },
    }
    base.update(extra)
    return base


def _estado(**extra):
    base = {
        "motivo_general": "me duele la garganta",
        "qa_general": [
            {"pregunta": "¿Desde cuándo le duele?", "respuesta": "hace 3 días"},
            {"pregunta": "¿Tiene fiebre?", "respuesta": "no"},
            {"pregunta": "¿Dificultad para tragar?", "respuesta": "sí"},
        ],
    }
    base.update(extra)
    return base


def test_cobertura_umbral_065():
    # 2 de 3 palabras clínicas = 0.667 >= 0.65.
    assert aprendizaje.cobertura(
        "dolor de garganta con fiebre", "dolor de garganta"
    ) >= 0.65
    # 1 de 2 = 0.5 < 0.65.
    assert aprendizaje.cobertura("dolor de oido", "dolor de garganta") < 0.65


def test_construye_candidato_valido():
    candidato = aprendizaje.construir_candidato(_estado(), _respuesta(), {})

    assert candidato is not None
    assert candidato["clave"] == "dolor_de_garganta"
    assert candidato["especialidades"] == ["OTORRINOLARINGOLOGIA"]
    assert len(candidato["preguntas"]) == 3
    assert candidato["min_preguntas"] == 3
    assert candidato["max_preguntas"] == 3
    assert "me duele la garganta" in candidato["palabras_clave"]


def test_rechaza_sin_preguntas_suficientes():
    estado = _estado(
        qa_general=[{"pregunta": "¿Desde cuándo?", "respuesta": "ayer"}]
    )
    assert aprendizaje.construir_candidato(estado, _respuesta(), {}) is None


def test_rechaza_sin_especialidad():
    respuesta = _respuesta()
    respuesta["dominio_aprendido"]["especialidad"] = ""
    assert aprendizaje.construir_candidato(_estado(), respuesta, {}) is None


def test_rechaza_motivo_no_clinico():
    estado = _estado(motivo_general="hola buenas tardes")
    assert aprendizaje.construir_candidato(estado, _respuesta(), {}) is None


def test_aprende_de_un_solo_mensaje_con_preguntas_del_modelo():
    respuesta = _respuesta()
    respuesta["dominio_aprendido"] = {
        "nombre": "Dolor lumbar",
        "especialidad": "TRAUMATOLOGIA",
        "palabras_clave": ["dolor de espalda", "dolor lumbar", "espalda baja"],
        "preguntas": [
            "¿Desde cuándo le duele la espalda baja?",
            "¿El dolor baja a las piernas?",
            "¿Empeora al agacharse o cargar peso?",
        ],
        "senal_alarma": ["pérdida de fuerza en las piernas"],
    }
    estado = {
        "motivo_general": (
            "Tengo dolor en la espalda baja desde hace una semana, empezó "
            "después de cargar peso y empeora al agacharme."
        )
    }

    candidato = aprendizaje.construir_candidato(estado, respuesta, {})

    assert candidato is not None
    assert candidato["clave"] == "dolor_lumbar"
    assert len(candidato["preguntas"]) == 3
    assert candidato["min_preguntas"] == 3


def test_rechaza_sin_preguntas_ni_entrevista():
    respuesta = _respuesta()
    respuesta["dominio_aprendido"].pop("preguntas", None)
    estado = {"motivo_general": "me duele la espalda baja desde ayer"}

    assert aprendizaje.construir_candidato(estado, respuesta, {}) is None


def test_rechaza_duplicado_por_cobertura():
    dominios = {
        "dolor_toracico": {
            "nombre": "Dolor torácico",
            "palabras_clave": ["dolor de pecho", "presión en el pecho"],
            "ejemplos": ["me duele el pecho"],
        }
    }
    respuesta = _respuesta()
    respuesta["dominio_aprendido"] = {
        "nombre": "Dolor en el pecho al respirar",
        "clave": "dolor_pecho_respirar",
        "especialidad": "CARDIOLOGIA",
        "palabras_clave": ["dolor en el pecho", "pecho"],
        "senal_alarma": [],
    }
    estado = _estado(motivo_general="dolor en el pecho al respirar")

    assert aprendizaje.construir_candidato(estado, respuesta, dominios) is None


def test_rechaza_si_el_aprendizaje_esta_desactivado():
    config = {"activo": "0"}
    assert aprendizaje.construir_candidato(_estado(), _respuesta(), {}, config) is None


def test_acepta_catalogo_como_cierre_clinico():
    respuesta = _respuesta(tipo_respuesta="catalogo")
    candidato = aprendizaje.construir_candidato(_estado(), respuesta, {})
    assert candidato is not None


def test_diagnostico_explica_el_rechazo():
    diag: list[str] = []
    estado = _estado(qa_general=[])
    assert (
        aprendizaje.construir_candidato(
            estado, _respuesta(), {}, diagnostico=diag
        )
        is None
    )
    assert diag and "preguntas" in diag[0]


@pytest.mark.parametrize(
    "texto",
    [
        "finalizaron las preguntas",
        "ya terminé",
        "termina la consulta",
        "cierra",
        "finaliza ya",
    ],
)
def test_pide_cierre(texto):
    from main import _pide_cierre

    assert _pide_cierre(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "me duele la garganta",
        "no tengo más preguntas",
        "el dolor termina en el brazo",
        "nada más",
    ],
)
def test_no_pide_cierre(texto):
    from main import _pide_cierre

    assert not _pide_cierre(texto)


def test_acepta_diagnostico_de_una_palabra():
    respuesta = _respuesta()
    respuesta["dominio_aprendido"] = {
        "nombre": "Lumbalgia",
        "clave": "lumbalgia",
        "especialidad": "TRAUMATOLOGIA",
        "palabras_clave": ["dolor de espalda", "lumbalgia"],
        "senal_alarma": [],
    }
    estado = _estado(motivo_general="me duele la espalda baja")
    candidato = aprendizaje.construir_candidato(estado, respuesta, {})

    assert candidato is not None
    assert candidato["clave"] == "lumbalgia"


def test_rechaza_nombre_generico():
    respuesta = _respuesta()
    respuesta["dominio_aprendido"]["nombre"] = "Dolor"
    assert aprendizaje.construir_candidato(_estado(), respuesta, {}) is None


def test_registrar_y_detectar(tmp_path, monkeypatch):
    ruta = tmp_path / "aprendizaje.db"
    monkeypatch.setattr(db, "DB_PATH", ruta)
    conocimiento.invalidar_cache()
    asyncio.run(db.init_db())

    try:
        dominios = conocimiento.snapshot_sincrono()
        candidato = aprendizaje.construir_candidato(_estado(), _respuesta(), dominios)
        assert candidato is not None

        dominio_id = asyncio.run(
            dominios_aprendidos.registrar(
                candidato,
                consulta_id=None,
                evidencia_turno_id=None,
                generado_por="1",
                confianza=0.4,
            )
        )
        assert dominio_id

        conocimiento.invalidar_cache()
        snapshot = conocimiento.snapshot_sincrono()
        assert "dolor_de_garganta" in snapshot
        assert snapshot["dolor_de_garganta"]["preguntas"]
        assert snapshot["dolor_de_garganta"]["especialidades"] == [
            "OTORRINOLARINGOLOGIA"
        ]
        assert (
            cuestionario.detectar_dominio("me duele la garganta")
            == "dolor_de_garganta"
        )

        aprendidos = asyncio.run(dominios_aprendidos.listar())
        assert aprendidos[0]["clave"] == "dolor_de_garganta"
        assert aprendidos[0]["estado"] == "activo"
        assert aprendidos[0]["generado_por"] == "1"

        assert asyncio.run(
            dominios_aprendidos.revertir("dolor_de_garganta", "1")
        )
        conocimiento.invalidar_cache()
        assert "dolor_de_garganta" not in conocimiento.snapshot_sincrono()
    finally:
        conocimiento.invalidar_cache()


def test_no_repite_dominio_existente(tmp_path, monkeypatch):
    ruta = tmp_path / "aprendizaje_dup.db"
    monkeypatch.setattr(db, "DB_PATH", ruta)
    conocimiento.invalidar_cache()
    asyncio.run(db.init_db())

    try:
        dominios = conocimiento.snapshot_sincrono()
        candidato = aprendizaje.construir_candidato(_estado(), _respuesta(), dominios)
        assert candidato is not None
        asyncio.run(
            dominios_aprendidos.registrar(
                candidato,
                consulta_id=None,
                evidencia_turno_id=None,
                generado_por="1",
                confianza=None,
            )
        )

        # El mismo cuadro ya no debe generar un segundo dominio.
        repetido = asyncio.run(
            dominios_aprendidos.registrar(
                candidato,
                consulta_id=None,
                evidencia_turno_id=None,
                generado_por="1",
                confianza=None,
            )
        )
        assert repetido is None
    finally:
        conocimiento.invalidar_cache()
