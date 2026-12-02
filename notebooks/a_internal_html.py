import marimo

__generated_with = "0.23.1"
app = marimo.App(width="medium", app_title="")

with app.setup:
    from html import escape
    from types import SimpleNamespace

    VOID = frozenset('area base br col embed hr img input link meta source track wbr'.split())


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # marimo-dev._html

    A tiny internal HTML template library. No classes, no tree, no render pass:
    a tag is a closure that returns a string, and nesting is string concatenation.

    ```python
    h = tags('div p a')
    h.div({"data-show": "$open"}, h.p("hello"), h.a("docs", href="/docs"), cls="card")
    # '<div data-show="$open" class="card"><p>hello</p><a href="/docs">docs</a></div>'
    ```

    Rules:
    - children are strings and are concatenated **as is** — we only render our
      own content, so the one thing that needs `esc()` is text that may contain
      `<`, `>` or `&` (source code, docstrings)
    - attribute values are always escaped (they hold JSON and JS expressions)
    - a dict argument is attributes with verbatim keys (`data-on:click`);
      keyword arguments are attributes too, with `cls` → `class` and `_` → `-`
    - lists / tuples / generators of children are flattened; `None` and `False` are dropped

    The notebook is named `a_internal_html.py`, so it builds to the private
    module `_html.py`: importable by the other modules, but not re-exported
    from `__init__` and not included in the docs.
    """)
    return


@app.function
def esc(
    s,      # any value; stringified
) -> str:   # text safe to place inside an element
    "Escape `&`, `<` and `>` in text content."
    return escape(str(s), quote=False)


@app.function
def internal_attrs(
    d: dict, # attribute name → value, keys in final HTML form
) -> str:    # ' k="v" ...' with a leading space per attribute, or ''
    "Serialize attributes. `True` is a bare attribute; `None` and `False` are omitted."
    return ''.join(
        f' {k}' if v is True else f' {k}="{escape(str(v), quote=True)}"'
        for k, v in d.items()
        if v is not None and v is not False
    )


@app.function
def internal_join(
    xs,     # children: strings, nested lists / tuples / generators, None, False
) -> str:   # one concatenated string
    "Concatenate children, flattening nested iterables and dropping `None` / `False`."
    return ''.join(
        str(x) if isinstance(x, str) or not hasattr(x, '__iter__') else internal_join(x)
        for x in xs
        if x is not None and x is not False
    )


@app.function
def tag(
    name: str, # element name, e.g. 'div'
):             # closure `el(*children_or_attr_dicts, **attrs) -> str`
    "Make an element function for one tag name."
    void = name in VOID

    def el(*args, **kw):
        attrs = {k: v for a in args if isinstance(a, dict) for k, v in a.items()}
        attrs.update(('class' if k == 'cls' else k.rstrip('_').replace('_', '-'), v) for k, v in kw.items())
        if void: return f'<{name}{internal_attrs(attrs)}>'
        inner = internal_join(a for a in args if not isinstance(a, dict))
        return f'<{name}{internal_attrs(attrs)}>{inner}</{name}>'

    return el


@app.function
def tags(
    names: str,          # space separated tag names, e.g. 'div p a'
) -> SimpleNamespace:    # namespace with one element function per name
    "Make several element functions at once: `h = tags('div p'); h.div(h.p('hi'))`."
    return SimpleNamespace(**{n: tag(n) for n in names.split()})


@app.function
def page(
    head: str,        # rendered <head> element
    body: str,        # rendered <body> element
    lang: str = 'en', # value of <html lang>
) -> str:             # complete HTML document
    "Wrap head and body in a full HTML document."
    return f'<!DOCTYPE html>\n<html lang="{lang}">{head}{body}</html>\n'


if __name__ == "__main__":
    app.run()
