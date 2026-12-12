"""Polish / English. Strings in the code are Polish; English comes from i18n_en.EN.
Order: LMQ_LANG=en|pl, then Settings → Language, then the system language."""
import locale
import os

from . import settings


def _lang():
    forced = os.environ.get("LMQ_LANG")
    if forced in ("pl", "en"):
        return forced
    chosen = settings.load().get("language", "auto")
    if chosen in ("pl", "en"):
        return chosen
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        v = os.environ.get(var, "")
        if v:
            return "pl" if v.startswith("pl") else "en"
    try:
        return "pl" if (locale.getlocale()[0] or "").startswith("pl") else "en"
    except ValueError:
        return "en"


LANG = _lang()

from .i18n_en import EN  # noqa: E402


def _(s):
    return s if LANG == "pl" else EN.get(s, s)
