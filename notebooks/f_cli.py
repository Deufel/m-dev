import marimo

__generated_with = "0.23.1"
app = marimo.App(width="medium", app_title="MD.e_cli")

with app.setup:
    import json, re, shutil, subprocess, sys
    from urllib.request import urlopen
    from pathlib import Path

    from b_parse import read_project
    from c_build_pkg import build, bundle
    from d_build_docs import build_docs
    from e_publish import publish
    from g_build_docs_html import build_docs_html


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # marimo-dev CLI

    Thin dispatch. read_project() once, pass to the right builder.

    ```
        Usage: md [build|docs|bundle|status|bump|publish|tidy|nuke]
    ```
    """)
    return


@app.function
def tidy():
    "Remove cache and temporary files."
    for pattern in ('__pycache__', '__marimo__', '.pytest_cache'):
        for p in Path('.').rglob(pattern): shutil.rmtree(p, ignore_errors=True)
    for p in Path('.').rglob('*.pyc'): p.unlink(missing_ok=True)
    print("Cleaned cache files")


@app.function
def nuke():
    "Remove all build artifacts and cache files."
    tidy()
    for d in ('dist', 'docs', 'src', 'temp'):
        shutil.rmtree(d, ignore_errors=True)
    print("Nuked build artifacts")


@app.function
def internal_git(
    *args: str, # git arguments, e.g. 'status', '--porcelain'
) -> str|None:  # stripped stdout, or None when git fails / this is not a repo
    "Run a git command quietly."
    try: r = subprocess.run(['git', *args], capture_output=True, text=True)
    except FileNotFoundError: return None
    return r.stdout.strip() if r.returncode == 0 else None


@app.function
def internal_pypi_version(
    name: str, # distribution name on PyPI
) -> str|None: # latest released version, or None if unknown / offline
    "Ask PyPI for the latest released version."
    try:
        with urlopen(f'https://pypi.org/pypi/{name}/json', timeout=3) as r: return json.load(r)['info']['version']
    except Exception: return None


@app.function
def internal_built_version(
    init: Path, # path to the built package's __init__.py
) -> str|None:  # value of __version__, or None if not built
    "Read `__version__` from the built package without importing it."
    if not init.exists(): return None
    m = re.search(r"""__version__\s*=\s*['"]([^'"]+)['"]""", init.read_text())
    return m.group(1) if m else None


@app.function
def status(
    proj, # complete parsed project
) -> str: # human readable report
    "Where the project stands: notebooks, built package, git and PyPI."
    meta, cfg = proj.meta, proj.config
    pkg = Path(cfg.out) / meta.pkg_name
    nbs = [p for p in Path(cfg.nbs).glob('*.py')]
    n_exports = sum(len(m.public_exports) for m in proj.modules)
    n_internal = sum(m.internal for m in proj.modules)

    built = internal_built_version(pkg / '__init__.py')
    newest_nb  = max((p.stat().st_mtime for p in nbs), default=0)
    oldest_out = min((p.stat().st_mtime for p in pkg.glob('*.py')), default=0)
    if built is None:            pkg_note = 'not built: run `md build`'
    elif built != meta.version:  pkg_note = f'built as {built}: run `md build`'
    elif newest_nb > oldest_out: pkg_note = 'notebooks changed since last build: run `md build`'
    else:                        pkg_note = 'up to date'

    tag = f'v{meta.version}'
    branch = internal_git('rev-parse', '--abbrev-ref', 'HEAD')
    if branch is None: git_note = 'not a git repository'
    else:
        dirty  = len((internal_git('status', '--porcelain') or '').splitlines())
        tagged = bool(internal_git('tag', '--list', tag))
        ahead  = internal_git('rev-list', '--count', '@{u}..HEAD')
        git_note = ', '.join(x for x in (
            branch,
            f'{dirty} uncommitted' if dirty else 'clean',
            f'{ahead} unpushed' if ahead not in (None, '0') else '',
            f'tag {tag} exists' if tagged else f'no tag {tag}',
        ) if x)

    live = internal_pypi_version(meta.name)
    if live is None:           pypi_note = 'unknown (offline, or never published)'
    elif live == meta.version: pypi_note = f'{live} is released'
    else:                      pypi_note = f'{live} is latest, {meta.version} not released'

    return '\n'.join([
        f'{meta.name} {meta.version}',
        f'  notebooks  {len(proj.modules)} modules ({n_internal} internal), {n_exports} public exports in {cfg.nbs}/',
        f'  package    {pkg}: {pkg_note}',
        f'  git        {git_note}',
        f'  pypi       {pypi_note}',
    ])


@app.function
def internal_next_version(
    cur: str,  # current version, 'X.Y.Z'
    part: str, # 'patch', 'minor', 'major', or an explicit 'X.Y.Z'
) -> str:      # the new version
    "Compute the next version number."
    if re.fullmatch(r'\d+\.\d+\.\d+', part): return part
    ma, mi, pa = (int(x) for x in cur.split('.')[:3])
    nxt = {'major': f'{ma+1}.0.0', 'minor': f'{ma}.{mi+1}.0', 'patch': f'{ma}.{mi}.{pa+1}'}
    if part not in nxt: raise ValueError(f"bump takes patch, minor, major or X.Y.Z, not {part!r}")
    return nxt[part]


@app.function
def bump(
    part: str = 'patch',          # 'patch', 'minor', 'major', or an explicit 'X.Y.Z'
    root: str = '.',              # project root containing pyproject.toml
) -> tuple[str, str]:             # (old version, new version)
    "Rewrite the version in pyproject.toml [project]. Everything else follows from a rebuild."
    path = Path(root) / 'pyproject.toml'
    text = path.read_text()
    m = re.search(r'(?ms)^\[project\]\s*$.*?^version\s*=\s*"([^"]+)"', text)
    if not m: raise ValueError('no version = "..." under [project] in pyproject.toml')
    old, new = m.group(1), internal_next_version(m.group(1), part)
    path.write_text(text[:m.start(1)] + new + text[m.end(1):])
    return old, new


@app.function
def main():
    "Entry point for the md command."
    if len(sys.argv) < 2:
        print("Usage: md [build|docs|bundle|status|bump|publish|tidy|nuke]")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == 'tidy':  tidy(); return
    if cmd == 'nuke':  nuke(); return

    if cmd == 'bump':
        try: old, new = bump(sys.argv[2] if len(sys.argv) > 2 else 'patch')
        except ValueError as e: print(e); sys.exit(1)
        proj = read_project()
        build(proj); build_docs(proj); build_docs_html(proj)
        print(f"{old} → {new}  (pyproject.toml, package and docs rebuilt)")
        print(f"Release:  git commit -am v{new} && git tag v{new} && git push origin HEAD v{new}")
        return

    # Everything else needs the project
    proj = read_project()

    if cmd == 'status': print(status(proj)); return

    
    if cmd == 'build':
        pkg = build(proj)
        build_docs(proj)
        print(f"Built package at: {pkg}")

    elif cmd == 'docs':
        print(build_docs(proj))
        print(build_docs_html(proj))

    elif cmd == 'bundle':
        name = sys.argv[2] if len(sys.argv) > 2 else None
        print(bundle(proj, name=name))

    elif cmd == 'publish':
        test = '--test' in sys.argv or '-t' in sys.argv
        target = "TestPyPI" if test else "PyPI"
        if input(f"Publish to {target}? [y/N] ").lower() != 'y':
            print("Aborted"); sys.exit(0)
        publish(proj, test=test)

    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
