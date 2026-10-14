from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user
from markupsafe import Markup
from splent_framework.services.service_locator import service_proxy
from splent_io.splent_feature_auth.decorators import login_required
from splent_io.splent_feature_calendars.utils import url_siguiente

from splent_io.splent_feature_quick_notes import formato, quick_notes_bp

notas_srv = service_proxy("NotaService")
elementos_srv = service_proxy("ElementoNotaService")


@quick_notes_bp.route("/notas/", methods=["GET", "POST"])
@login_required
def notas():
    """Notas en tarjetas (fijadas primero) y formulario para crear una al momento."""
    error = None
    if request.method == "POST":
        # con «Añadir una lista» vale una nota vacía: lo que va a tener es la lista
        nota, error = notas_srv.crear(current_user, request.form.get("titulo"), request.form.get("texto"),
                                      con_lista="lista" in request.form)
        if nota:
            # «Añadir una lista» lleva a la nota para ir metiendo elementos
            if "lista" in request.form:
                return redirect(url_for("quick_notes.nota_editar", nota_id=nota.id) + "#nuevo-elemento")
            return redirect(url_for("quick_notes.notas"))
    q = request.args.get("q", "").strip()
    lista = notas_srv.de_usuario(current_user, q)
    return render_template("quick_notes/notas.html", error=error, q=q,
                           titulo=request.form.get("titulo", ""), texto=request.form.get("texto", ""),
                           texto_html=Markup(formato.limpiar(request.form.get("texto", ""))),
                           fijadas=[n for n in lista if n.fijada], otras=[n for n in lista if not n.fijada])


@quick_notes_bp.route("/cuaderno/", methods=["GET"])
def cuaderno():
    """Dirección antigua de las notas."""
    return redirect(url_for("quick_notes.notas"), code=301)


@quick_notes_bp.route("/notas/<int:nota_id>/", methods=["GET", "POST"])
@login_required
def nota_editar(nota_id):
    nota = notas_srv.propia_or_404(current_user, nota_id)
    if request.method == "POST":
        notas_srv.guardar(nota, request.form.get("titulo"), request.form.get("texto"))
        if request.headers.get("X-Autoguardado"):  # guardado automático al salir del campo (calendars.js)
            return "", 204
        flash("Nota guardada.", "success")
        return redirect(url_siguiente("quick_notes.notas"))  # de vuelta a la lista de notas
    pendientes = [e for e in nota.elementos if not e.hecho]
    hechos = [e for e in nota.elementos if e.hecho]
    return render_template("quick_notes/nota.html", nota=nota, pendientes=pendientes, hechos=hechos,
                           total=len(nota.elementos))


@quick_notes_bp.route("/notas/<int:nota_id>/fijar/", methods=["POST"])
@login_required
def nota_fijar(nota_id):
    notas_srv.fijar(notas_srv.propia_or_404(current_user, nota_id))
    return redirect(url_siguiente("quick_notes.notas"))


@quick_notes_bp.route("/notas/<int:nota_id>/borrar/", methods=["GET", "POST"])
@login_required
def nota_borrar(nota_id):
    nota = notas_srv.propia_or_404(current_user, nota_id)
    if request.method == "POST":
        notas_srv.borrar(nota)
        flash("Nota eliminada.", "success")
        return redirect(url_for("quick_notes.notas"))
    return render_template("calendars/confirmar_borrar.html", objeto=str(nota), tipo="la nota",
                           volver=url_for("quick_notes.notas"))


@quick_notes_bp.route("/notas/<int:nota_id>/limpiar/", methods=["POST"])
@login_required
def nota_limpiar(nota_id):
    """Borra los elementos ya marcados de una lista."""
    nota = notas_srv.propia_or_404(current_user, nota_id)
    notas_srv.limpiar(nota)
    return redirect(url_for("quick_notes.nota_editar", nota_id=nota.id))


@quick_notes_bp.route("/notas/<int:nota_id>/elementos/", methods=["POST"])
@login_required
def elemento_crear(nota_id):
    nota = notas_srv.propia_or_404(current_user, nota_id)
    error = elementos_srv.crear(nota, request.form.get("texto"))
    if error:
        flash(error, "error")
    return redirect(url_for("quick_notes.nota_editar", nota_id=nota.id) + "#nuevo-elemento")


@quick_notes_bp.route("/notas/<int:nota_id>/elementos/ordenar/", methods=["POST"])
@login_required
def elementos_ordenar(nota_id):
    """Nuevo orden de los elementos tras arrastrarlos (calendars.js)."""
    elementos_srv.ordenar(notas_srv.propia_or_404(current_user, nota_id), request.form.getlist("orden"))
    return "", 204


@quick_notes_bp.route("/elementos/<int:elemento_id>/toggle/", methods=["POST"])
@login_required
def elemento_toggle(elemento_id):
    elemento = elementos_srv.propio_or_404(current_user, elemento_id)
    elementos_srv.alternar(elemento)
    next_url = request.form.get("next")
    if next_url:  # desde la tarjeta de la lista de notas
        return redirect(url_siguiente("quick_notes.notas"))
    return redirect(url_for("quick_notes.nota_editar", nota_id=elemento.nota_id))


@quick_notes_bp.route("/elementos/<int:elemento_id>/actualizar/", methods=["POST"])
@login_required
def elemento_actualizar(elemento_id):
    elemento = elementos_srv.propio_or_404(current_user, elemento_id)
    error = elementos_srv.actualizar(elemento, request.form.get("texto"))
    if error:
        flash(error, "error")
    return redirect(url_for("quick_notes.nota_editar", nota_id=elemento.nota_id))


@quick_notes_bp.route("/elementos/<int:elemento_id>/borrar/", methods=["POST"])
@login_required
def elemento_borrar(elemento_id):
    elemento = elementos_srv.propio_or_404(current_user, elemento_id)
    nota_id = elemento.nota_id
    elementos_srv.borrar(elemento)
    return redirect(url_for("quick_notes.nota_editar", nota_id=nota_id))
