"""Servicios de notas contra la base de datos: orden, búsqueda y elementos."""

from splent_io.splent_feature_quick_notes.models import ElementoNota
from splent_io.splent_feature_quick_notes.services import ElementoNotaService, NotaService
from splent_io.splent_feature_quick_notes.tests.conftest import usuario


def test_fijadas_primero_busqueda_y_lista(cliente):
    with cliente.application.app_context():
        ana = usuario("ana@example.com")
        notas, elementos = NotaService(), ElementoNotaService()
        vieja, _ = notas.crear(ana, "Vieja", "")
        nueva, _ = notas.crear(ana, "Nueva", "")
        elementos.crear(nueva, "Tomates")
        notas.fijar(vieja)
        assert [n.titulo for n in notas.de_usuario(ana)] == ["Vieja", "Nueva"]
        assert [n.titulo for n in notas.de_usuario(ana, "tomate")] == ["Nueva"]
        elementos.crear(nueva, "Pan")
        pan = ElementoNota.query.filter_by(texto="Pan").first()
        elementos.alternar(pan)
        n = notas.de_usuario(ana, "nueva")[0]
        assert ([e.texto for e in n.elementos if not e.hecho], [e.texto for e in n.elementos if e.hecho]) == (["Tomates"], ["Pan"])
        notas.limpiar(n)
        assert [e.texto for e in n.elementos] == ["Tomates"]
