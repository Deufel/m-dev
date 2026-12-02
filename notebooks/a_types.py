import marimo

__generated_with = "0.22.0"
app = marimo.App(width="medium", app_title="")

with app.setup:
    from dataclasses import dataclass, field
    from enum import Enum
    from pathlib import Path

    EXPORT_DECORATORS = ('app.function', 'app.class_definition')


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # marimo-dev.types

    The data structures that represent a marimo project.
    Everything downstream — package building, documentation,
    bundling — is a traversal of these structures.

    Design principle: the data structure should make
    every algorithm that operates on it obvious. If you find
    yourself filtering, re-parsing, or reaching around the
    types, the types are wrong.

    ```
    Hierarchy:
        Config          — read once, threaded everywhere
        Project         — the whole thing (meta + modules)
          Meta          — from pyproject.toml
          init_extras   — from _init.py to inject dunder to the init [0.4.2]
          Module[]      — one per notebook file (internal if its name starts with _)
            Import[]    — import statements
            Const[]     — constant assignments from setup
            Setup[]     — other setup cell code
            Export[]    — decorated functions/classes
              Param[]   — parameters with inline docs
              Method[]  — class methods (if class)
              Return    — return annotation with inline doc
    ```

    **Note**: `Import`, `Const`, `Setup`, and `Raw` only need source text.
    Only `Export` needs the rich structure (params, methods, etc).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Rename logic
     Lives here because parse needs it. No ast dependency.
     Pure string transform: prefix match → substitution.
    """)
    return


@app.function
def rename(
    name: str,         # original function/class name
    renames: dict,     # prefix substitution map from config
) -> str:              # renamed identifier
    "Apply prefix substitutions to a name. Dunder prefixes wrap both sides."
    for prefix, replacement in renames.items():
        if not name.startswith(prefix): continue
        stem = name[len(prefix):]
        if replacement.startswith('__'): return replacement + stem + '__'
        return replacement + stem
    return name


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Config
    """)
    return


@app.class_definition
@dataclass(frozen=True)
class Config:
    "Project configuration from pyproject.toml [tool.marimo-dev]."
    nbs: str              = 'notebooks'   # notebook source directory
    out: str              = 'src'         # package output directory
    docs: str             = 'docs'        # documentation output directory
    root: str             = '.'           # project root
    init: str             = '_init.py'    # setup block added to package __init__ 
    skip_prefixes: tuple  = ('XX_', 'test_')  # filename prefixes to ignore
    renames: dict         = field(default_factory=dict)  # name prefix substitutions
    application: str|None = None          # entry point e.g. "module:obj" or "module:obj:runner"

    @property
    def app_parts(
        self, # Config instance
    ) -> tuple[str, str, str|None]|None:  # (module, object, runner) or None
        "Parse application string into (module, object, optional runner)."
        if not self.application: return None
        parts = self.application.split(':')
        if len(parts) < 2: return None
        return (parts[0], parts[1], parts[2] if len(parts) > 2 else None)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Leaf types
    """)
    return


@app.class_definition
@dataclass
class Param:
    "A function parameter with optional inline documentation."
    name: str               # parameter name
    anno: str = ''          # type annotation
    default: str = ''       # default value
    doc: str = ''


@app.class_definition
@dataclass
class Return:
    "A return annotation with optional inline documentation."
    anno: str               # return type
    doc: str = ''


@app.class_definition
@dataclass
class Method:
    "A class method with parameters and return info."
    name: str               # method name
    doc: str = ''           # docstring
    params: list[Param]  = field(default_factory=list)
    ret: Return|None     = None


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Node types
    (each carries only what it needs)
    """)
    return


@app.class_definition
@dataclass
class Import:
    "An import statement from a setup cell."
    src: str


@app.class_definition
@dataclass
class Const:
    "A constant assignment from a setup cell."
    name: str               # variable name
    src: str


@app.class_definition
@dataclass
class Setup:
    "Arbitrary setup code that is not an import or constant."
    src: str


@app.class_definition
class ExportKind(Enum):
    "Classification of an exported definition."
    FUNC  = 'func'
    ASYNC = 'async'
    CLASS = 'class'


@app.class_definition
@dataclass
class Export:
    "A decorated function or class marked for export."
    name: str                            # original name in notebook
    final_name: str = ''                 # name after renames (set by parser)
    public: bool = True                  # part of public API (set by parser)
    kind: ExportKind = ExportKind.FUNC   # func | async | class
    src: str = ''                        # source WITH decorators (original)
    clean_src: str = ''                  # source WITHOUT marimo decorators
    doc: str = ''                        # docstring
    params: list[Param]  = field(default_factory=list)
    methods: list[Method]= field(default_factory=list)
    ret: Return|None     = None
    lineno: int          = 0


@app.class_definition
@dataclass
class ParsedFile:
    "A parsed notebook file mostly ergonomic class for handeling returns more robustly"
    imports: list[Import]
    consts:  list[Const]
    setup:   list[Setup]
    exports: list[Export]


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Containers
    """)
    return


@app.class_definition
@dataclass
class Module:
    "A parsed notebook file containing imports, setup, and exports."
    name: str              # e.g. 'core' (prefix stripped, renames applied)
    nb_stem: str = ''      # e.g. 'a_core' (original filename stem)
    imports: list[Import]  = field(default_factory=list)
    consts: list[Const]    = field(default_factory=list)
    setup: list[Setup]     = field(default_factory=list)
    exports: list[Export]  = field(default_factory=list)

    @property
    def has_exports(self) -> bool:
        "True if module contains any exported definitions."
        return len(self.exports) > 0

    @property
    def internal(self) -> bool:
        "True for a private module (name starts with `_`): built, but not re-exported or documented."
        return self.name.startswith('_')

    @property
    def public_exports(
        self, # Module instance
    ) -> list[Export]:  # exports visible in __init__.py
        "Exports that are part of the public API. Always empty for an internal module."
        return [] if self.internal else [e for e in self.exports if e.public]

    @property
    def documented_exports(
        self, # Module instance
    ) -> list[Export]:  # exports included in documentation
        "Exports that should appear in docs."
        return self.public_exports


@app.class_definition
@dataclass
class Meta:
    "Project metadata from pyproject.toml [project]."
    name: str = ''
    version: str = '0.0.0'
    desc: str = ''
    license: str = ''
    author: str = ''
    urls: dict = field(default_factory=dict)

    @property
    def repo_url(self) -> str:
        "Repository URL from project.urls."
        return self.urls.get('Repository', '')

    @property
    def pkg_name(self) -> str:
        "Python package name (hyphens replaced with underscores)."
        return self.name.replace('-', '_')


@app.class_definition
@dataclass
class Project:
    "A complete parsed marimo-dev project."
    meta: Meta
    config: Config
    init_extras: ParsedFile = field(default_factory=lambda: ParsedFile([], [], [], [])) 
    modules: list[Module] = field(default_factory=list)

    @property
    def mod_names(
        self, # Project instance
    ) -> list[str]:  # list of module names
        "All module names in build order."
        return [m.name for m in self.modules]

    @property
    def mod_map(
        self, # Project instance
    ) -> dict[str, str]:  # notebook stem → module name, e.g. {'a_types': 'types'}
        "Map each notebook file stem to the module it builds to."
        return {m.nb_stem: m.name for m in self.modules}

    @property
    def documented_modules(
        self, # Project instance
    ) -> list[Module]:  # modules that appear in the docs
        "Modules with at least one documented export (internal modules never qualify)."
        return [m for m in self.modules if m.documented_exports]

    @property
    def nonempty_modules(
        self, # Project instance
    ) -> list[Module]:  # modules that have exports
        "Modules that contain at least one export."
        return [m for m in self.modules if m.has_exports]


if __name__ == "__main__":
    app.run()
