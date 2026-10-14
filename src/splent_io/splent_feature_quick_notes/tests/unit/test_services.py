"""Validaciones de notas y elementos (sin base de datos)."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from splent_io.splent_feature_quick_notes.formato import limpiar, plano
from splent_io.splent_feature_quick_notes.models import Nota
from splent_io.splent_feature_quick_notes.services import ElementoNotaService, NotaService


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


def test_texto_con_formato_limpio():
    sucio = ('<div style="text-align: center; position: fixed">Hola <span style="color: rgb(120, 0, 0); '
             'font-size: x-large" onclick="robar()">rojo</span><script>alert(1)</script></div>'
             '<ul><li>uno</li></ul><a href="javascript:robar()">enlace</a><img src=x onerror="robar()">')
    limpio = limpiar(sucio)
    assert 'style="text-align:center"' in limpio and 'style="color:rgb(120, 0, 0)"' in limpio
    assert limpiar('<ol style="list-style-type: lower-alpha"><li>a</li></ol>') == '<ol style="list-style-type:lower-alpha"><li>a</li></ol>'
    assert "<ul><li>uno</li></ul>" in limpio
    for peligro in ("script", "onclick", "position", "javascript", "<a", "<img", "onerror"):
        assert peligro not in limpio
    # las notas antiguas (texto plano) conservan sus saltos de línea y no se interpretan como HTML
    assert limpiar("Viaje\na <Lisboa>") == "Viaje<br>a &lt;Lisboa&gt;"
    # sin nada escrito no hay texto, y el nombre de la nota sale sin etiquetas
    assert limpiar("<div><br></div>") == "" and plano("<p>Hola</p><p>mundo &amp; más</p>") == "Hola mundo & más"
    assert str(Nota(titulo="", texto="<b>Idea</b> para el blog")) == "Idea para el blog"
