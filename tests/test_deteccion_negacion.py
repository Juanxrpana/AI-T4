"""La negación no debe activar un dominio por similitud de ejemplo."""

import ai.cuestionario as cuestionario


def test_negacion_simple_no_detecta_dominio():
    assert cuestionario.detectar_dominio("no me duele el pecho") is None
    assert cuestionario.detectar_dominio("no tengo dolor de pecho") is None


def test_negacion_en_otra_clausula_no_bloquea_el_sintoma():
    assert (
        cuestionario.detectar_dominio("no tengo fiebre, me duele el pecho")
        == "dolor_toracico"
    )
    assert (
        cuestionario.detectar_dominio("no tengo fiebre pero me duele el pecho")
        == "dolor_toracico"
    )
