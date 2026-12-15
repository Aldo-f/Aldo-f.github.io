"""MkDocs hook: defer every extra_javascript entry.

Extra scripts (chat, lightbox, blanky, slug-switch, ...) are enhancements;
none may block parsing/rendering. Registered last in mkdocs.base.yml so it
sees the entries the other hooks added. Deferred scripts still run in
order, before DOMContentLoaded.
"""

from mkdocs.config.config_options import ExtraScriptValue


def on_config(config, **_kwargs):
    extra = []
    for entry in config.get("extra_javascript") or []:
        if isinstance(entry, str):
            entry = ExtraScriptValue(entry)
        if isinstance(entry, ExtraScriptValue) and not entry.async_:
            entry.defer = True
        extra.append(entry)
    config["extra_javascript"] = extra
    return config
