import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from flask import Blueprint, current_app, g, redirect, request
from flask_admin import BaseView, expose
from flask_wtf import FlaskForm
from markupsafe import Markup
from wtforms import BooleanField, SelectField, StringField, ValidationError

from . import core
from .fields import BuyField, CheckoutField, TimerField, summary

__all__ = [
    "BuyField",
    "CheckoutField",
    "Plandalf",
    "SettingsView",
    "TimerField",
    "summary",
]


def config():
    path = Path(current_app.instance_path) / "plandalf.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text()) or {}


def element(kind, data):
    try:
        html = core.render(kind, data, config())
    except ValueError:
        current_app.logger.warning("Invalid Plandalf settings")
        return ""
    if html:
        g.plandalf_used = True
    return Markup(html)


def scripts(nonce=None):
    try:
        options = config()
        if getattr(g, "plandalf_sent", False) or not (
            getattr(g, "plandalf_used", False) or options.get("everywhere")
        ):
            return ""
        html = core.script(options, nonce)
    except ValueError:
        current_app.logger.warning("Invalid Plandalf settings")
        return ""
    g.plandalf_sent = True
    return Markup(html)


class Settings(FlaskForm):
    host = StringField(
        "Plandalf host",
        default="admin.plandalf.dev",
        description="Deadline timers need your shop’s own Plandalf host.",
    )
    mode = SelectField(
        "Mode", choices=core.MODE[1:], default="live", description=core.NOTE
    )
    everywhere = BooleanField("Load on every page")

    def validate_host(self, field):
        try:
            core.settings_for({"host": field.data or ""})
        except ValueError as error:
            raise ValidationError(str(error)) from error


class SettingsView(BaseView):
    def __init__(self, access=None):
        self.access = access
        super().__init__(
            name="Plandalf settings",
            endpoint="plandalf_settings",
            menu_icon_type="fa",
            menu_icon_value="fa-shopping-cart",
        )

    def is_accessible(self):
        return bool(self.access and self.access())

    @expose("/", methods=["GET", "POST"])
    def index(self):
        options = config()
        form = Settings(
            meta={"csrf": True},
            data={k: v for k, v in options.items() if v is not None},
        )
        if form.validate_on_submit():
            directory = Path(current_app.instance_path)
            directory.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode="w", dir=directory, delete=False) as f:
                json.dump(
                    {
                        "host": form.host.data,
                        "mode": form.mode.data,
                        "everywhere": form.everywhere.data,
                    },
                    f,
                )
            Path(f.name).replace(directory / "plandalf.json")
            return redirect(request.path, 303)
        return self.render("flask_admin_plandalf/settings.html", form=form)


class Plandalf:
    def init_app(self, app, admin, access=None):
        app.register_blueprint(
            Blueprint(
                "flask_admin_plandalf", __name__, template_folder="templates/bootstrap4"
            )
        )
        admin.add_view(SettingsView(access))
        app.jinja_env.globals.update(
            plandalf_buy=lambda value=None: element("button", value),
            plandalf_checkout=lambda value=None: element("inline", value),
            plandalf_timer=lambda value=None: element("timer", value),
            plandalf_scripts=scripts,
        )
