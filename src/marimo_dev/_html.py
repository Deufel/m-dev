from html import escape
from types import SimpleNamespace

VOID = frozenset('area base br col embed hr img input link meta source track wbr'.split())

def esc(
    s,      # any value; stringified
) -> str:   # text safe to place inside an element
    "Escape `&`, `<` and `>` in text content."
    return escape(str(s), quote=False)

def _attrs(
    d: dict, # attribute name → value, keys in final HTML form
) -> str:    # ' k="v" ...' with a leading space per attribute, or ''
    "Serialize attributes. `True` is a bare attribute; `None` and `False` are omitted."
    return ''.join(
        f' {k}' if v is True else f' {k}="{escape(str(v), quote=True)}"'
        for k, v in d.items()
        if v is not None and v is not False
    )

def _join(
    xs,     # children: strings, nested lists / tuples / generators, None, False
) -> str:   # one concatenated string
    "Concatenate children, flattening nested iterables and dropping `None` / `False`."
    return ''.join(
        str(x) if isinstance(x, str) or not hasattr(x, '__iter__') else _join(x)
        for x in xs
        if x is not None and x is not False
    )

def tag(
    name: str, # element name, e.g. 'div'
):             # closure `el(*children_or_attr_dicts, **attrs) -> str`
    "Make an element function for one tag name."
    void = name in VOID

    def el(*args, **kw):
        attrs = {k: v for a in args if isinstance(a, dict) for k, v in a.items()}
        attrs.update(('class' if k == 'cls' else k.rstrip('_').replace('_', '-'), v) for k, v in kw.items())
        if void: return f'<{name}{_attrs(attrs)}>'
        inner = _join(a for a in args if not isinstance(a, dict))
        return f'<{name}{_attrs(attrs)}>{inner}</{name}>'

    return el

def tags(
    names: str,          # space separated tag names, e.g. 'div p a'
) -> SimpleNamespace:    # namespace with one element function per name
    "Make several element functions at once: `h = tags('div p'); h.div(h.p('hi'))`."
    return SimpleNamespace(**{n: tag(n) for n in names.split()})

def page(
    head: str,        # rendered <head> element
    body: str,        # rendered <body> element
    lang: str = 'en', # value of <html lang>
) -> str:             # complete HTML document
    "Wrap head and body in a full HTML document."
    return f'<!DOCTYPE html>\n<html lang="{lang}">{head}{body}</html>\n'
