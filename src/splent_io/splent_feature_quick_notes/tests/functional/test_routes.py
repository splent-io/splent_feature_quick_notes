"""Notas por HTTP: crear, lista, elementos, ordenar, fijar, autoguardado y privacidad."""

from datetime import datetime, timedelta

from splent_framework.db import db
from splent_framework.helpers.test_helpers_auth import login
from splent_io.splent_feature_quick_notes.models import ElementoNota, Nota, ahora
from splent_io.splent_feature_quick_notes.services import ElementoNotaService, NotaService
from splent_io.splent_feature_quick_notes.tests.conftest import usuario


def entrar(cliente):
    login(cliente, "ana@example.com", "test1234")


def test_requiere_sesion(cliente):
    assert cliente.get("/notas/").status_code in (302, 401)


def test_crear_nota_y_lista(cliente):
    entrar(cliente)
    r = cliente.post("/notas/nueva/", data={"titulo": "Ideas", "texto": "Viaje a Lisboa"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/notas/?tipo=notas")
    assert "Viaje a Lisboa" in cliente.get("/notas/").data.decode()
    r = cliente.post("/notas/nueva/", data={"titulo": " ", "texto": ""})
    assert "Escribe un título o algo de texto." in r.data.decode()
    html = cliente.get("/notas/nueva/").data.decode()
    assert 'class="formato-barra"' in html and "Añadir una lista" not in html and 'name="lista"' not in html
    # una lista nace vacía y se abre para añadirle elementos; se queda en su pestaña
    r = cliente.post("/listas/nueva/")
    with cliente.application.app_context():
        lista = Nota.query.filter_by(es_lista=True).one()
        assert Nota.query.count() == 2
        lid = lista.id
    assert r.headers["Location"].endswith(f"/notas/{lid}/#nuevo-elemento")
    html = cliente.get("/notas/").data.decode()
    assert "Lista sin título" in html and "Sin elementos" in html and "<span>Ideas</span>" not in html
    assert "/listas/nueva/" in html and "+ Nueva lista" in html
    assert "+ Nueva nota" in cliente.get("/notas/?tipo=notas").data.decode()


def test_una_nota_no_admite_elementos_y_una_lista_tiene_descripcion(cliente):
    with cliente.application.app_context():
        ana = usuario("ana@example.com")
        nota = NotaService().crear(ana, "Ideas", "texto")[0].id
        lista = NotaService().crear(ana, "Compra", "", es_lista=True)[0].id
    entrar(cliente)
    html = cliente.get(f"/notas/{nota}/").data.decode()
    assert 'id="nuevo-elemento"' not in html and "Escribe lo que quieras…" in html
    assert cliente.post(f"/notas/{nota}/elementos/", data={"texto": "x"}).status_code == 404
    html = cliente.get(f"/notas/{lista}/").data.decode()
    assert 'id="nuevo-elemento"' in html and "Añade una descripción si hace falta…" in html
    cliente.post(f"/notas/{lista}/", data={"titulo": "Compra", "texto": "Para el finde"})
    assert cliente.post(f"/notas/{lista}/elementos/", data={"texto": "Pan"}).status_code == 302
    with cliente.application.app_context():
        assert ElementoNota.query.count() == 1 and Nota.query.get(lista).texto == "Para el finde"


def test_lista_de_elementos(cliente):
    with cliente.application.app_context():
        nota, _ = NotaService().crear(usuario("ana@example.com"), "Compra", "", es_lista=True)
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
        nid = NotaService().crear(usuario("ana@example.com"), "Fuera", "", es_lista=True)[0].id
        ElementoNotaService().crear(Nota.query.get(nid), "x")
    entrar(cliente)
    cliente.post(f"/notas/{nid}/fijar/")
    assert 'class="fila-nota-fijada"' in cliente.get("/notas/?tipo=listas").data.decode()
    assert cliente.get("/cuaderno/").status_code == 301
    assert cliente.post(f"/notas/{nid}/borrar/").headers["Location"].endswith("/notas/")
    with cliente.application.app_context():
        assert Nota.query.count() == 0 and ElementoNota.query.count() == 0


def test_notas_privadas(cliente):
    with cliente.application.app_context():
        nota, _ = NotaService().crear(usuario("luis@example.com"), "De Luis", "", es_lista=True)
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
    # la nota abre con la barra de formato y su texto; su fila lo enseña sin el formato
    nota = cliente.get(f"/notas/{nid}/").data.decode()
    assert 'class="formato-barra"' in nota and '<div style="text-align:center">Centrado</div>' in nota
    lista = cliente.get("/notas/").data.decode()
    assert "· Centrado" in lista and "<ul><li>uno</li></ul>" not in lista


def test_buscar_en_el_texto_que_se_lee(cliente):
    with cliente.application.app_context():
        ana = usuario("ana@example.com")
        NotaService().crear(ana, "Compra", '<div style="text-align: center">Ho<b>la</b>, pan &amp; leche y una canción</div>')
        NotaService().crear(ana, "Otra", "Nada que ver")
    entrar(cliente)

    def encontradas(q):
        html = cliente.get("/notas/", query_string={"q": q}).data.decode()
        return [t for t in ("Compra", "Otra") if f"<span>{t}</span>" in html]
    assert encontradas("hola") == ["Compra"]  # aunque «la» vaya en negrita
    assert encontradas("pan & leche") == ["Compra"] and encontradas("CANCION") == ["Compra"]
    assert encontradas("style") == [] and encontradas("div") == []  # el HTML del formato no cuenta


def _una_de_cada(cliente):
    with cliente.application.app_context():
        ana = usuario("ana@example.com")
        NotaService().crear(ana, "Ideas", "Viaje a Lisboa")
        compra, _ = NotaService().crear(ana, "Compra", "Para el finde", es_lista=True)
        ElementoNotaService().crear(compra, "Pan")
        ElementoNotaService().crear(compra, "Leche")
        return compra.id


def test_pestanas_de_notas_y_listas(cliente):
    _una_de_cada(cliente)
    entrar(cliente)
    html = cliente.get("/notas/").data.decode()  # por defecto, las notas
    assert "<span>Ideas</span>" in html and "<span>Compra</span>" not in html and "Viaje a Lisboa" in html
    html = cliente.get("/notas/?tipo=listas").data.decode()
    assert "<span>Compra</span>" in html and "<span>Ideas</span>" not in html and "0/2 · Pan, Leche" in html
    assert "+ Nueva lista" in html
    html = cliente.get("/notas/").data.decode()  # se recuerda la pestaña
    assert "<span>Compra</span>" in html


def test_buscar_cuenta_en_las_dos_pestanas(cliente):
    _una_de_cada(cliente)
    entrar(cliente)
    html = cliente.get("/notas/?tipo=notas&q=pan").data.decode()
    assert "Ninguna nota contiene «pan»." in html
    assert 'tipo=listas&q=pan"' in html and 'Listas <span class="contador">1</span>' in html
    assert 'Notas <span class="contador">0</span>' in html


def test_fijadas_primero_con_chincheta(cliente):
    with cliente.application.app_context():
        ana = usuario("ana@example.com")
        vieja, _ = NotaService().crear(ana, "Vieja", "x")
        NotaService().crear(ana, "Nueva", "y")
        NotaService().fijar(vieja)
    entrar(cliente)
    html = cliente.get("/notas/?tipo=notas").data.decode()
    assert html.index("<span>Vieja</span>") < html.index("<span>Nueva</span>")
    assert html.count('class="fila-nota-fijada"') == 1


def test_fijar_no_cambia_la_fecha_de_edicion(cliente):
    with cliente.application.app_context():
        nota, _ = NotaService().crear(usuario("ana@example.com"), "Vieja", "x")
        nota.actualizada = datetime(2020, 3, 5, 9, 0)
        db.session.commit()
        nid = nota.id
    entrar(cliente)
    cliente.post(f"/notas/{nid}/fijar/")
    with cliente.application.app_context():
        nota = Nota.query.get(nid)
        assert nota.fijada and nota.actualizada == datetime(2020, 3, 5, 9, 0)


def test_lista_con_todo_marcado_o_vaciada_sigue_en_listas(cliente):
    nid = _una_de_cada(cliente)
    entrar(cliente)
    with cliente.application.app_context():
        for e in Nota.query.get(nid).elementos:
            ElementoNotaService().alternar(e)
    assert "2/2 · Todo marcado" in cliente.get("/notas/?tipo=listas").data.decode()
    with cliente.application.app_context():
        for e in list(Nota.query.get(nid).elementos):
            ElementoNotaService().borrar(e)
    html = cliente.get("/notas/?tipo=listas").data.decode()
    assert "<span>Compra</span>" in html and "Para el finde" in html


def test_cuando_y_vista_previa_sin_titulo(cliente):
    with cliente.application.app_context():
        ana = usuario("ana@example.com")
        nota, _ = NotaService().crear(ana, "", "x" * 45)
        assert nota.vista_previa == "xxxxx"
        hoy = ahora()
        nota.actualizada = hoy
        assert nota.cuando == f"{hoy:%H:%M}"
        nota.actualizada = hoy - timedelta(days=1)
        assert nota.cuando == "Ayer"
        nota.actualizada = datetime(2020, 3, 5, 9, 0)
        assert nota.cuando == "5 mar 2020"


def test_ruta_de_migas(cliente):
    with cliente.application.app_context():
        ana = usuario("ana@example.com")
        nota = NotaService().crear(ana, "Ideas", "x")[0].id
        lista = NotaService().crear(ana, "Compra", "", es_lista=True)[0].id
        sin_titulo = NotaService().crear(ana, "", "", es_lista=True)[0].id
    entrar(cliente)
    html = cliente.get(f"/notas/{nota}/").data.decode()
    assert 'href="/notas/?tipo=notas">Notas</a>' in html and 'aria-current="page">Ideas</span>' in html
    html = cliente.get(f"/notas/{lista}/").data.decode()
    assert 'href="/notas/?tipo=listas">Listas</a>' in html and 'aria-current="page">Compra</span>' in html
    assert 'aria-current="page">Lista sin título</span>' in cliente.get(f"/notas/{sin_titulo}/").data.decode()
    assert 'aria-current="page">Nueva nota</span>' in cliente.get("/notas/nueva/").data.decode()
    assert 'class="migas"' not in cliente.get("/notas/").data.decode()  # la portada no lleva ruta
