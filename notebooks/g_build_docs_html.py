import marimo

__generated_with = "0.23.1"
app = marimo.App()

with app.setup:
    from urllib.parse import quote
    from a_internal_html import tags, esc, page
    from  a_types import Project, Module, Export, Param, Return, ExportKind

    h = tags('head meta title link style body header main aside nav section article address div '
             'h1 h2 h3 h4 p a small span ul li details summary pre code')


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # marimo-dev.build_docs_html

    Renders a Project into **one self-contained HTML file**: every module on a
    single scrolling page, all CSS inline, no JavaScript, no external requests.
    The parse step has already extracted everything needed — this module is a
    pure transformation from typed data to an HTML string.

    ```
    Layout (one sheet of paper on a grey desk):
      header → project name + version + description | project links
      main   → one <section> per module, one <article> per export
               (signature + docstring, methods, collapsible source)
      aside  → table of contents, sticky while scrolling
    ```

    Styling follows the page structure: one base `<style>` in the head, then a
    `<style>@scope { … }</style>` as the first child of the sheet, main and
    aside — each styles only the element it sits in.
    """)
    return


@app.function
# ── Signature rendering ──────────────────────────────────────────────────────

def internal_fmt_param(
    p, # a Param dataclass instance
):     # a single line like "    name: str = default, # doc" (leading 4-space indent)
    "Format one parameter line in the docments style."
    line = f"    {p.name}"
    if p.anno:    line += f": {p.anno}"
    if p.default: line += f" = {p.default}"
    line += ","
    if p.doc:     line += f" # {p.doc}"
    return line


@app.function
def internal_fmt_return(
    ret, # a Return dataclass instance or None
):       # a string like ") -> Type: # doc" or just "):"
    "Format the closing line of a signature including return type and doc."
    if ret is None: return "):"
    line = f") -> {ret.anno}:"
    if ret.doc: line += f" # {ret.doc}"
    return line


@app.function
def signature_text(
    exp, # Export dataclass
):       # full signature as plain text (ready for a <pre><code>)
    "Build a docments-style signature reconstruction from an Export."
    kw = 'async def' if exp.kind == ExportKind.ASYNC else \
         'class'      if exp.kind == ExportKind.CLASS else 'def'
    lines = [f"{kw} {exp.final_name}("]
    for p in exp.params:
        lines.append(internal_fmt_param(p))
    lines.append(internal_fmt_return(exp.ret))
    if exp.doc:
        # Render docstring inside the signature block so it highlights as Python
        lines.append(f'    """{exp.doc}"""')
    return '\n'.join(lines)


@app.function
def method_signature_text(
    m, # Method dataclass
):     # signature reconstruction, indented as a class method
    "Build a docments-style signature for a method (used inside classes)."
    lines = [f"def {m.name}("]
    for p in m.params:
        lines.append(internal_fmt_param(p))
    lines.append(internal_fmt_return(m.ret))
    if m.doc:
        lines.append(f'    """{m.doc}"""')
    return '\n'.join(lines)


@app.function
# ── Styles (plain strings: no interpolation, so CSS braces stay readable) ────

def internal_css_base() -> str: # document-level CSS for the <head>
    "Page baseline: grey desk, white sheet, serif text, monospace code, print rules."
    return """
html { background: #f0f0f0; }
body {
    margin: 0;
    font-family: "Times New Roman", Times, serif;
    font-size: 1.0625rem;
    line-height: 1.4;
    color: black;
}
.sheet {
    box-sizing: border-box;
    max-inline-size: 70rem;
    margin: 2rem auto;
    padding: 3rem;
    background: white;
    box-shadow: 0 0.15rem 0.6rem rgba(0, 0, 0, 0.15);
}
a { color: inherit; }
code, pre {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.8em;
    font-variant-ligatures: none;
}
pre {
    margin: 0;
    padding: 0.5rem 0.8rem;
    border-inline-start: 1px solid black;
    line-height: 1.35;
    overflow-x: auto;
}
pre code { font-size: inherit; }
@media (max-width: 48rem) {
    html { background: white; }
    .sheet { margin: 0; padding: 1.25rem; box-shadow: none; }
}
@media print {
    html { background: white; }
    .sheet { max-inline-size: none; margin: 0; padding: 0; box-shadow: none; }
    details > summary { display: none; }
}
"""


@app.function
def internal_css_sheet() -> str: # scoped CSS for the sheet (header / main / aside grid)
    "Sheet layout: header on top, main and table of contents below."
    return """
@scope {
    :scope {
        display: grid;
        grid-template:
            "header header" auto
            "main   aside"  1fr
            / minmax(0, 3fr) minmax(0, 1fr);
        column-gap: 2rem;
        row-gap: 1.5rem;
    }
    > header {
        grid-area: header;
        padding-block-end: 1rem;
        border-block-end: 1px solid black;
        display: grid;
        grid-template-columns: 1fr auto;
        column-gap: 2rem;
        align-items: end;
    }
    > main  { grid-area: main; }
    > aside {
        grid-area: aside;
        padding-inline-start: 1.5rem;
        border-inline-start: 1px solid black;
    }
    > header h1 { margin: 0 0 0.25rem; font-size: 2rem; line-height: 1.1; }
    > header h1 small { margin-inline-start: 0.4em; font-size: 0.5em; font-weight: 400; opacity: 0.7; }
    > header p { margin: 0; font-size: 1.15rem; opacity: 0.8; }
    > header address {
        font-style: normal;
        text-align: end;
        font-size: 0.95rem;
        line-height: 1.35;
        display: flex;
        flex-direction: column;
    }
    > header address a { text-decoration: none; }
    > header address a:hover { text-decoration: underline; }

    @media (max-width: 48rem) {
        :scope {
            grid-template:
                "header" auto
                "aside"  auto
                "main"   1fr
                / minmax(0, 1fr);
        }
        > header { grid-template-columns: minmax(0, 1fr); row-gap: 0.5rem; }
        > header address { text-align: start; }
        > aside {
            padding-inline-start: 0;
            padding-block-end: 1rem;
            border-inline-start: 0;
            border-block-end: 1px solid black;
        }
    }
    @media print {
        :scope { display: block; }
        > aside { display: none; }
        > header { margin-block-end: 1.5rem; }
    }
}
"""


@app.function
def internal_css_main() -> str: # scoped CSS for <main> (modules and exports)
    "Module sections stack vertically; each export is a small grid: name, kind chip, body."
    return """
@scope {
    :scope { display: flex; flex-direction: column; gap: 2.5rem; }
    section { display: flex; flex-direction: column; gap: 1.5rem; scroll-margin-block-start: 1rem; }
    section > h2 {
        margin: 0;
        padding-block-end: 0.3rem;
        border-block-end: 1px solid rgba(0, 0, 0, 0.4);
        font-size: 1.5rem;
        line-height: 1.1;
    }
    article {
        display: grid;
        grid-template:
            "name kind" auto
            "body body" auto
            / minmax(0, 1fr) auto;
        column-gap: 1rem;
        row-gap: 0.45rem;
        scroll-margin-block-start: 1rem;
    }
    article > h3 { grid-area: name; margin: 0; font-size: 1.2rem; font-weight: 700; line-height: 1.1; }
    article > span {
        grid-area: kind;
        align-self: baseline;
        padding: 0.1em 0.5em;
        border: 1px solid rgba(0, 0, 0, 0.4);
        border-radius: 999px;
        font-size: 0.8rem;
        white-space: nowrap;
    }
    article > div { grid-area: body; display: flex; flex-direction: column; gap: 0.5rem; }
    article:target > h3 { text-decoration: underline; }
    small { opacity: 0.7; }
    h4 {
        margin: 0.3rem 0 0;
        font-size: 0.85rem;
        font-weight: 600;
        opacity: 0.6;
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }
    details > summary { cursor: pointer; font-size: 0.9rem; opacity: 0.7; }
    details[open] > summary { margin-block-end: 0.4rem; }
    details > div { display: flex; flex-direction: column; gap: 0.5rem; }
}
"""


@app.function
def internal_css_aside() -> str: # scoped CSS for <aside> (table of contents)
    "Table of contents: one small uppercase heading per module, export links below."
    return """
@scope {
    nav {
        position: sticky;
        inset-block-start: 1rem;
        max-block-size: calc(100dvh - 2rem);
        overflow-y: auto;
        display: flex;
        flex-direction: column;
        gap: 1.2rem;
    }
    section { display: flex; flex-direction: column; gap: 0.3rem; }
    h2 {
        margin: 0;
        font-size: 0.85rem;
        font-weight: 600;
        opacity: 0.6;
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }
    ul { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 0.15rem; }
    li { font-size: 0.95rem; line-height: 1.25; overflow-wrap: anywhere; }
    a { text-decoration: none; }
    a:hover { text-decoration: underline; }

    /* Narrow screens: the contents become one wrapping row of module links. */
    @media (max-width: 48rem) {
        nav { position: static; max-block-size: none; flex-direction: row; flex-wrap: wrap; gap: 0.4rem 1rem; }
        ul { display: none; }
    }
}
"""


@app.function
# ── Export rendering ─────────────────────────────────────────────────────────

def internal_export_id(
    mod,  # Module
    exp,  # Export
):        # anchor id like "utils_rename"
    "Compute the DOM id for an export (module-scoped so names can collide)."
    return f"{mod.name}_{exp.final_name}"


@app.function
def internal_code(
    src: str, # source text
) -> str:     # <pre><code> block
    "A code block. The one place text is escaped: source contains `<`, `>` and `&`."
    return h.pre(h.code(esc(src)))


@app.function
def render_export(
    mod,  # parent Module (for anchor id)
    exp,  # Export to render
):        # an <article> for this export
    "Render one export: name, kind chip, signature block, methods (if class), full source disclosure."
    body = []

    # If the final name differs from the original, show that
    if exp.final_name != exp.name:
        body.append(h.small("originally ", h.code(esc(exp.name))))

    # Signature + docstring as one code block
    body.append(internal_code(signature_text(exp)))

    # For classes: each method as its own signature block (private ones skipped, except __init__)
    methods = [m for m in exp.methods if not m.name.startswith('_') or m.name == '__init__']
    if methods:
        body.append(h.h4("Methods"))
        body.extend(internal_code(method_signature_text(m)) for m in methods)

    # Full source, collapsed by default
    body.append(h.details(h.summary("Source"), internal_code(exp.clean_src)))

    return h.article(
        h.h3(esc(exp.final_name)),
        h.span(exp.kind.value),
        h.div(body),
        id=internal_export_id(mod, exp),
    )


@app.function
# ── Module rendering (one <section> per module) ──────────────────────────────

def render_module_setup(
    mod, # Module containing imports/consts/setup lists
):       # a <details> element if there's setup content, else None
    "Render the module's imports / consts / setup inside a collapsed <details>."
    blocks = [
        (label, '\n'.join(x.src for x in items))
        for label, items in (('Imports', mod.imports), ('Constants', mod.consts), ('Setup', mod.setup))
        if items
    ]
    if not blocks: return None
    return h.details(
        h.summary("Module setup"),
        h.div([(h.h4(label), internal_code(src)) for label, src in blocks]),
    )


@app.function
def render_module(
    mod, # Module to render
):       # a <section> with the module heading, setup disclosure and exports
    "Render one module: heading, collapsed setup, then every public export."
    return h.section(
        h.h2(esc(mod.name)),
        render_module_setup(mod),
        [render_export(mod, exp) for exp in mod.public_exports],
        id=mod.name,
    )


@app.function
# ── Table of contents ────────────────────────────────────────────────────────

def render_sidebar(
    proj, # Project
):        # <nav> with one linked list per module
    "Render the table of contents: every module with links to its exports."
    return h.nav(
        h.section(
            h.h2(h.a(esc(mod.name), href=f"#{mod.name}")),
            h.ul(
                h.li(h.a(esc(exp.final_name), href=f"#{internal_export_id(mod, exp)}"))
                for exp in mod.public_exports
            ),
        )
        for mod in proj.documented_modules
    )


@app.function
# ── Header ───────────────────────────────────────────────────────────────────

def render_header(
    proj, # Project
):        # (title block, links block) — the two children of <header>
    "Render the page header: name, version and description on the left, project links on the right."
    meta = proj.meta
    links = [
        h.a(esc(url.split('://', 1)[-1].rstrip('/')), href=url)
        for url in meta.urls.values()
    ] + [h.a("llms.txt", href="llms.txt"), h.a("llms-full.txt", href="llms-full.txt")]
    return (
        h.div(
            h.h1(esc(meta.name or 'Untitled'), meta.version and h.small(f"v{esc(meta.version)}")),
            meta.desc and h.p(esc(meta.desc)),
        ),
        h.address(links),
    )


@app.function
def internal_favicon(
    letter: str, # single character drawn on the icon
) -> str:        # <link rel="icon"> with an inline SVG data URI
    "Favicon built from an inline SVG — no image file, no request."
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
           f'<rect width="32" height="32" rx="6" fill="white"/>'
           f'<text x="16" y="24" text-anchor="middle" font-family="Times New Roman, serif" '
           f'font-weight="700" font-size="28" fill="black">{esc(letter)}</text></svg>')
    return h.link(rel='icon', type='image/svg+xml', href=f'data:image/svg+xml,{quote(svg, safe=":/@!,")}')


@app.function
# ── Full page ────────────────────────────────────────────────────────────────

def render_page(
    proj, # the complete parsed Project
):        # the complete HTML document as a string
    "Assemble the full single-page HTML document for a Project. Self-contained: inline CSS, no scripts."
    modules = proj.documented_modules
    if not modules:
        return page(h.head(h.title("No modules")), h.body(h.p("Empty project")))

    name = proj.meta.name or 'Documentation'
    head_content = h.head(
        h.meta(charset="utf-8"),
        h.meta(name="viewport", content="width=device-width, initial-scale=1"),
        proj.meta.desc and h.meta(name="description", content=proj.meta.desc),
        h.title(esc(f"{name} docs" if proj.meta.name else name)),
        internal_favicon(name[0].upper()),
        h.style(internal_css_base()),
    )
    body_content = h.body(
        h.div(
            h.style(internal_css_sheet()),
            h.header(render_header(proj)),
            h.main(h.style(internal_css_main()), [render_module(m) for m in modules]),
            h.aside(h.style(internal_css_aside()), render_sidebar(proj)),
            cls="sheet",
        ),
    )
    return page(head_content, body_content)


@app.function
def build_docs_html(
    proj,       # complete parsed Project
    path=None,  # output path, defaults to {root}/{docs}/index.html
):              # status message
    "Write index.html alongside the existing llms.* files."
    from pathlib import Path
    docs = Path(proj.config.root) / proj.config.docs
    docs.mkdir(parents=True, exist_ok=True)
    out = Path(path) if path else docs / 'index.html'
    out.write_text(str(render_page(proj)))
    return f"Wrote HTML docs to {out}"


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
