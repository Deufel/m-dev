import marimo

__generated_with = "0.22.0"
app = marimo.App(width="medium", app_title="")

with app.setup:
    from pathlib import Path
    import re, shutil, sys

    from a_types import Project, Module


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # marimo-dev.build_pkg

    Consumes a Project and writes a Python package.
    No ast. No tomllib. No re-reading files.
    Just traversal and text assembly.

    Public API:
        build(project) -> str
        bundle(project, name) -> str
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Text transforms
    """)
    return


@app.function
def internal_apply_renames(
    src: str,          # source code text
    name: str,         # original function/class name
    final_name: str,   # resolved name from parser
) -> str:              # source with def/class name replaced
    "Rename a function/class definition in source."
    if final_name == name: return src
    return re.sub(
        rf'(?m)^(\s*(?:async\s+)?(?:def|class)\s+){re.escape(name)}\b',
        rf'\g<1>{final_name}', src, count=1
    )


@app.function
def internal_rewrite_import(
    src: str,                # import statement source
    mod_map: dict[str, str], # notebook stem → module name
) -> str:                    # rewritten import with relative path
    "Rewrite cross-notebook imports (`from a_types import X`) to relative package imports."
    if not src.strip().startswith('from '): return src
    parts = src.split()
    if len(parts) < 2: return src
    module = parts[1]
    if module in mod_map:
        return src.replace(f'from {module}', f'from .{mod_map[module]}', 1)
    return src


@app.function
def internal_import_roots(
    src: str,     # import statement source
) -> list[str]:   # top-level module names it imports, e.g. ['ast', 're']
    "Top-level module names of an import statement."
    parts = src.split(None, 1)
    if len(parts) < 2: return []
    if parts[0] == 'from': roots = [parts[1].split()[0]]
    elif parts[0] == 'import': roots = [p.split()[0] for p in parts[1].split(',') if p.strip()]
    else: return []
    return [r.split('.')[0] for r in roots if r.split('.')[0]]


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## File writers
    """)
    return


@app.function
def internal_write(
    path: Path,    # file path to write
    *parts: str,   # content parts to join with blank lines
):
    "Write non-empty parts joined by blank lines."
    path.write_text('\n\n'.join(p for p in parts if p and p.strip()) + '\n')


@app.function
def internal_write_module(
    path: Path,              # output .py file path
    mod: Module,             # parsed module data
    mod_map: dict[str, str], # notebook stem → module name, for import rewriting
):
    "Write a single .py module file from a Module."
    imports = '\n'.join(internal_rewrite_import(i.src, mod_map) for i in mod.imports)
    consts  = '\n'.join(c.src for c in mod.consts)
    setup   = '\n'.join(s.src for s in mod.setup)

    exp_src = '\n\n'.join(
        internal_apply_renames(e.clean_src, e.name, e.final_name) for e in mod.exports
    )

    # Fix cross-references to renamed symbols
    rename_map = {
        e.name: e.final_name
        for e in mod.exports
        if e.final_name != e.name
    }
    for old, new in rename_map.items():
        exp_src = re.sub(rf'\b{re.escape(old)}\b', new, exp_src)

    internal_write(path, imports, consts, setup, exp_src)


@app.cell
def _():
    # if proj.init_extras.imports:
    #     lines.append('\n'.join(s.src for s in proj.init_extras.imports))
    # if proj.init_extras.consts:
    #     lines.append('\n'.join(s.src for s in proj.init_extras.consts))
    # if proj.init_extras.setup:
    #     lines.append('\n'.join(s.src for s in proj.init_extras.setup))

    return


@app.function
def internal_write_init(
    path: Path,     # path to write __init__.py
    proj: Project,  # complete parsed project
):
    "Generate __init__.py with metadata and re-exports."
    meta = proj.meta
    lines = [f'"""{meta.desc}"""', f"__version__ = '{meta.version}'"]
    if meta.author:
        lines.append(f"__author__ = '{meta.author.split('<')[0].strip()}'")

    all_exports = []
    for mod in proj.modules:
        pub = [e.final_name for e in mod.public_exports]
        if pub:
            lines.append(f"from .{mod.name} import {', '.join(pub)}")
            all_exports.extend(pub)

    if all_exports:
        entries = '\n'.join(f'    "{n}",' for n in sorted(all_exports))
        lines.append(f'__all__ = [\n{entries}\n]')

    if proj.init_extras.consts:
        lines.append('\n'.join(s.src for s in proj.init_extras.consts))
        
    if proj.init_extras.setup:
        lines.append('\n'.join(s.src for s in proj.init_extras.setup))

    internal_write(path, '\n'.join(lines))


@app.function
def internal_write_main(
    path: Path,                            # path to write __main__.py
    app_parts: tuple[str, str, str|None],  # (module, object, optional runner)
):
    "Generate __main__.py entry point for application mode."
    mod, obj, runner = app_parts
    if runner:
        pkg, func = runner.rsplit('.', 1)
        code = f"from .{mod} import {obj}\nfrom {pkg} import {func}\n{func}({obj})\n"
    else:
        code = f"from .{mod} import {obj}\n{obj}()\n"
    path.write_text(code)


@app.function
def internal_entry_point_src(
    app_parts: tuple[str, str, str|None], # (module, object, optional runner)
) -> str:                                  # source code for entry point block
    "Generate entry point source for bundle mode (no relative imports)."
    _, obj, runner = app_parts
    if runner:
        _, func = runner.rsplit('.', 1)
        return f"\n{func}({obj})\n"
    else:
        return f"\n{obj}()\n"


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Public API
    """)
    return


@app.function
def build(
    proj: Project, # complete parsed project
) -> str:          # path to built package directory
    "Build a Python package from a parsed Project."
    cfg, meta = proj.config, proj.meta
    pkg = Path(cfg.root) / cfg.out / meta.pkg_name
    if pkg.exists(): shutil.rmtree(pkg)
    pkg.mkdir(parents=True, exist_ok=True)

    mod_map = proj.mod_map
    for mod in proj.modules:
        if mod.name != 'index' and mod.has_exports:
            internal_write_module(pkg / f'{mod.name}.py', mod, mod_map)

    internal_write_init(pkg / '__init__.py', proj)
    if cfg.app_parts:
        internal_write_main(pkg / '__main__.py', cfg.app_parts)

    return str(pkg)


@app.function
def bundle(
    proj: Project,           # complete parsed project
    name: str | None = None, # output filename (None for default)
) -> str:                    # path to bundled file
    "Bundle all modules into a single Python file with PEP 723 deps."
    cfg, meta = proj.config, proj.meta
    nb_stems = set(proj.mod_map)

    # Collect external imports, deduplicate; cross-notebook imports are dropped
    seen_imports: set[str] = set()
    external_imports: list[str] = []
    dep_modules: set[str] = set()

    for mod in proj.modules:
        for imp in mod.imports:
            roots = internal_import_roots(imp.src)
            if any(r in nb_stems for r in roots): continue
            dep_modules.update(r for r in roots if r not in sys.stdlib_module_names)
            if imp.src not in seen_imports:
                seen_imports.add(imp.src)
                external_imports.append(imp.src)

    # PEP 723 header
    deps_str = ', '.join(f'"{d}"' for d in sorted(dep_modules))
    header = f'# /// script\n# dependencies = [{deps_str}]\n# ///'

    imports = '\n'.join(external_imports)

    # Modules in build order, each as consts → setup → exports, so a module's
    # setup code can use anything defined by the modules before it.
    body = '\n\n'.join(
        part
        for m in proj.modules
        for part in (
            '\n'.join(c.src for c in m.consts),
            '\n'.join(s.src for s in m.setup),
            '\n\n'.join(internal_apply_renames(e.clean_src, e.name, e.final_name) for e in m.exports),
        )
        if part.strip()
    )

    # Fix cross-references to renamed symbols
    rename_map = {
        e.name: e.final_name
        for m in proj.modules for e in m.exports
        if e.final_name != e.name
    }
    for old, new in rename_map.items():
        body = re.sub(rf'\b{re.escape(old)}\b', new, body)

    sections = [header, imports, body]

    if cfg.app_parts:
        sections.append(internal_entry_point_src(cfg.app_parts))

    content = '\n\n'.join(p for p in sections if p.strip())

    if name:
        out = Path(cfg.root) / name
    else:
        out = Path(cfg.root) / cfg.out / meta.pkg_name / '__init__.py'

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content)
    return str(out)


@app.cell
def _():
    import marimo as mo

    return (mo,)


if __name__ == "__main__":
    app.run()
