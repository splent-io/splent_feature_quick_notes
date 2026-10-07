"""Validaciones de notas y elementos (sin base de datos)."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from splent_io.splent_feature_planner_notes.models import Nota
from splent_io.splent_feature_planner_notes.services import ElementoNotaService, NotaService


def test_nota_vacia_no_se_crea():
    servicio = NotaService.__new__(NotaService)
    servicio.repository = MagicMock()
    nota, error = servicio.crear(SimpleNamespace(id=1), "  ", "")
    assert nota is None and error == "Escribe un título o algo de texto."
    servicio.repository.create.assert_not_called()


def test_elemento_vacio_no_se_crea():
    servicio = ElementoNotaService.__new__(ElementoNotaService)
    assert servicio.crear(SimpleNamespace(elementos=[]), "   ") == "Escribe el elemento."


def test_nombre_de_la_nota():
    assert str(Nota(titulo="Compra", texto="")) == "Compra"
    assert str(Nota(titulo="", texto="Idea para el blog de recetas y mucho más")) == "Idea para el blog de recetas y mucho más"[:40]
    assert str(Nota(titulo="", texto="")) == "Nota sin título"
