"""Notas por HTTP: crear, lista, elementos, ordenar, fijar, autoguardado y privacidad."""

from splent_framework.helpers.test_helpers_auth import login
from splent_io.splent_feature_quick_notes.models import ElementoNota, Nota
from splent_io.splent_feature_quick_notes.services import ElementoNotaService, NotaService
from splent_io.splent_feature_quick_notes.tests.conftest import usuario


def entrar(cliente):
    login(cliente, "ana@example.com", "test1234")


def test_requiere_sesion(cliente):
    assert cliente.get("/notas/").status_code in (302, 401)


def test_crear_nota_y_guardar_y_anadir_lista(cliente):
    entrar(cliente)
    r = cliente.post("/notas/", data={"titulo": "Ideas", "texto": "Viaje a Lisboa"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/notas/")
    assert "Viaje a Lisboa" in cliente.get("/notas/").data.decode()
    r = cliente.post("/notas/", data={"titulo": " ", "texto": ""})
    assert "Escribe un título o algo de texto." in r.data.decode()
    r = cliente.post("/notas/", data={"titulo": "Compra", "texto": "", "lista": ""})
    with cliente.application.app_context():
        compra = Nota.query.filter_by(titulo="Compra").first().id
        assert Nota.query.count() == 2
    assert r.headers["Location"].endswith(f"/notas/{compra}/#nuevo-elemento")
    # «Añadir una lista» vale aunque no se haya escrito nada; la nota nueva lleva la barra de formato
    r = cliente.post("/notas/", data={"titulo": "", "texto": "", "lista": ""})
    assert "#nuevo-elemento" in r.headers["Location"]
    html = cliente.get("/notas/").data.decode()
    assert "Añadir una lista" in html and "Guardar y añadir lista" not in html and 'class="formato-barra"' in html


def test_lista_de_elementos(cliente):
    with cliente.application.app_context():
        nota, _ = NotaService().crear(usuario("ana@example.com"), "Compra", "")
        nid = nota.id
    entrar(cliente)
    for texto in ["Pan", "Leche", " "]:
        cliente.post(f"/notas/{nid}/elementos/", data={"texto": texto})
    with cliente.application.app_context():
        pan, leche = (ElementoNota.query.filter_by(texto=t).first().id for t in ("Pan", "Leche"))
        assert ElementoNota.query.count() == 2  # el vacío no se añade
    cliente.post(f"/elementos/{pan}/toggle/")
    html = cliente.get(f"/notas/{nid}/").data.decode()
    assert '<span class="contador">1 de 2</span>' in html
    cliente.post(f"/elementos/{leche}/actualizar/", data={"texto": "Leche de avena"})
    assert cliente.post(f"/notas/{nid}/elementos/ordenar/", data={"orden": [leche, pan]}).status_code == 204
    cliente.post(f"/notas/{nid}/limpiar/")
    cliente.post(f"/elementos/{leche}/borrar/")
    with cliente.application.app_context():
        assert ElementoNota.query.count() == 0


def test_autoguardado_y_guardar_vuelve_a_notas(cliente):
    with cliente.application.app_context():
        nid = NotaService().crear(usuario("ana@example.com"), "Ideas", "")[0].id
    entrar(cliente)
    r = cliente.post(f"/notas/{nid}/", data={"titulo": "Ideas nuevas", "texto": "Algo"}, headers={"X-Autoguardado": "1"})
    assert r.status_code == 204
    with cliente.application.app_context():
        nota = Nota.query.get(nid)
        assert (nota.titulo, nota.texto) == ("Ideas nuevas", "Algo")
    r = cliente.post(f"/notas/{nid}/", data={"titulo": "Otra", "texto": ""})
    assert r.headers["Location"].endswith("/notas/")
    assert 'id="nota-form" data-autoguardar' in cliente.get(f"/notas/{nid}/").data.decode()


def test_fijar_borrar_y_direccion_antigua(cliente):
    with cliente.application.app_context():
        nid = NotaService().crear(usuario("ana@example.com"), "Fuera", "")[0].id
        ElementoNotaService().crear(Nota.query.get(nid), "x")
    entrar(cliente)
    cliente.post(f"/notas/{nid}/fijar/")
    assert "Fijadas" in cliente.get("/notas/").data.decode()
    assert cliente.get("/cuaderno/").status_code == 301
    assert cliente.post(f"/notas/{nid}/borrar/").headers["Location"].endswith("/notas/")
    with cliente.application.app_context():
        assert Nota.query.count() == 0 and ElementoNota.query.count() == 0


def test_notas_privadas(cliente):
    with cliente.application.app_context():
        nota, _ = NotaService().crear(usuario("luis@example.com"), "De Luis", "")
        ElementoNotaService().crear(nota, "Secreto")
        nid, eid = nota.id, nota.elementos[0].id
    entrar(cliente)
    assert "De Luis" not in cliente.get("/notas/").data.decode()
    assert cliente.get(f"/notas/{nid}/").status_code == 404
    for url in (f"/notas/{nid}/borrar/", f"/notas/{nid}/elementos/", f"/elementos/{eid}/toggle/",
                f"/elementos/{eid}/borrar/", f"/notas/{nid}/elementos/ordenar/"):
        assert cliente.post(url, data={"texto": "x"}).status_code == 404


def test_texto_con_formato(cliente):
    with cliente.application.app_context():
        nid = NotaService().crear(usuario("ana@example.com"), "Ideas", "")[0].id
    entrar(cliente)
    cliente.post(f"/notas/{nid}/", headers={"X-Autoguardado": "1"}, data={
        "titulo": "Ideas", "texto": '<div style="text-align: center">Centrado</div><ul><li>uno</li></ul><script>x()</script>'})
    with cliente.application.app_context():
        assert Nota.query.get(nid).texto == '<div style="text-align:center">Centrado</div><ul><li>uno</li></ul>'
    # la nota abre con la barra de formato y su texto; la tarjeta lo enseña con formato
    nota = cliente.get(f"/notas/{nid}/").data.decode()
    assert 'class="formato-barra"' in nota and '<div style="text-align:center">Centrado</div>' in nota
    assert "<ul><li>uno</li></ul>" in cliente.get("/notas/").data.decode()


def test_buscar_en_el_texto_que_se_lee(cliente):
    with cliente.application.app_context():
        ana = usuario("ana@example.com")
        NotaService().crear(ana, "Compra", '<div style="text-align: center">Ho<b>la</b>, pan &amp; leche y una canción</div>')
        NotaService().crear(ana, "Otra", "Nada que ver")
    entrar(cliente)

    def encontradas(q):
        html = cliente.get("/notas/", query_string={"q": q}).data.decode()
        return [t for t in ("Compra", "Otra") if f'class="nota-titulo">{t}<' in html]
    assert encontradas("hola") == ["Compra"]  # aunque «la» vaya en negrita
    assert encontradas("pan & leche") == ["Compra"] and encontradas("CANCION") == ["Compra"]
    assert encontradas("style") == [] and encontradas("div") == []  # el HTML del formato no cuenta
