from flask import render_template
from markupsafe import Markup
from wtforms import Form, FormField, SelectField, StringField, ValidationError

from . import core


def check_slug(form, field):
    if (
        field.data
        and field.data.strip()
        and not core.slug(field.data, field.short_name == "link")
    ):
        raise ValidationError(
            core.LINK_ERROR if field.short_name == "link" else core.TIMER_ERROR
        )


def checkout_link():
    return StringField("Checkout link", [check_slug], description=core.LINK)


def mode():
    return SelectField("Mode", choices=core.MODE, default="", description=core.NOTE)


class Button(Form):
    link = checkout_link()
    label = StringField("Button text", default="Buy now")
    frame = SelectField("Opens as", choices=core.OPEN, default="modal")
    size = SelectField("Checkout size", choices=core.SIZE, default="standard")
    timer = StringField("Timer slug", [check_slug], description=core.TIMER)
    align = SelectField("Alignment", choices=core.ALIGN, default="left")
    css = StringField("CSS class", default="plandalf-buy", description=core.CSS)
    mode = mode()

    def validate_label(self, field):
        if (self.link.data or "").strip() and not (field.data or "").strip():
            raise ValidationError(core.LABEL_ERROR)


class Checkout(Form):
    link = checkout_link()
    mode = mode()


class Timer(Form):
    timer = StringField("Timer slug", [check_slug], description=core.TIMER)
    frame = SelectField("Shows as", choices=core.SHOW, default="inline")


def group(field, **kwargs):
    return Markup(render_template("flask_admin_plandalf/group.html", field=field))


class Element(FormField):
    widget = staticmethod(group)

    def __init__(self, label=None, **kwargs):
        super().__init__(self.controls, label or dict(core.KINDS)[self.kind], **kwargs)

    def populate_obj(self, obj, name):
        key = "timer" if self.kind == "timer" else "link"
        setattr(obj, name, self.data if (self.data.get(key) or "").strip() else None)


class BuyField(Element):
    controls = Button
    kind = "button"


class CheckoutField(Element):
    controls = Checkout
    kind = "inline"


class TimerField(Element):
    controls = Timer
    kind = "timer"


def summary(view, context, model, name):
    data = getattr(model, name, None) or {}
    return data.get("label") or data.get("link") or data.get("timer") or ""
