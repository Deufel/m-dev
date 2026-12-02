import marimo

__generated_with = "0.21.1"
app = marimo.App(width="medium")

with app.setup:
    """
    marimo-dev publish.

    Build distribution and upload to PyPI.
    Calls uv build + uv publish. Credentials are uv's business: UV_PUBLISH_TOKEN,
    a prompt, or trusted publishing in CI. ~/.pypirc is used only if it exists.

    Public API:
        publish(project, test) -> None
    """

    from pathlib import Path
    import configparser, os, shutil, subprocess

    from a_types import Project
    from c_build_pkg import build

    PYPI_URLS = {
        'testpypi': 'https://test.pypi.org/legacy/',
        'pypi':     'https://upload.pypi.org/legacy/',
    }
    ENV_KEYS = ('UV_PUBLISH_TOKEN', 'UV_PUBLISH_PASSWORD')
    TOKEN_URLS = {
        'testpypi': 'https://test.pypi.org/manage/account/',
        'pypi':     'https://pypi.org/manage/account/',
    }


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Credentials
    """)
    return


@app.function
def internal_pypirc_env(
    section: str, # 'testpypi' or 'pypi'
) -> dict[str, str]: # UV_PUBLISH_* variables, or {} when ~/.pypirc has nothing for this section
    "Optional fallback: turn a `~/.pypirc` section into environment variables for `uv publish`."
    pypirc = Path.home() / '.pypirc'
    if not pypirc.exists(): return {}
    cfg = configparser.ConfigParser()
    cfg.read(pypirc)
    password = cfg[section].get('password', '') if section in cfg else ''
    if not password: return {}
    return {'UV_PUBLISH_USERNAME': cfg[section].get('username', '__token__'), 'UV_PUBLISH_PASSWORD': password}


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Public API
    """)
    return


@app.function
def publish(
    proj: Project,  # complete parsed project
    test: bool = True, # True for TestPyPI, False for PyPI
):
    "Build package and publish to PyPI. Credentials are left to `uv publish`."
    section = 'testpypi' if test else 'pypi'
    target  = 'TestPyPI' if test else 'PyPI'

    print("Building package from notebooks...")
    build(proj)

    shutil.rmtree('dist', ignore_errors=True)
    print("Building distribution...")
    subprocess.run(['uv', 'build'], check=True)

    env = dict(os.environ)
    if any(k in env for k in ENV_KEYS): print("Using credentials from the environment.")
    elif (rc := internal_pypirc_env(section)): env.update(rc); print("Using credentials from ~/.pypirc.")
    else: print(f"No stored credentials: uv will ask. Username is __token__, password is an API token from {TOKEN_URLS[section]}")

    print(f"Publishing to {target}...")
    done = subprocess.run(['uv', 'publish', '--publish-url', PYPI_URLS[section]], env=env)
    print(f"Published to {target}!" if done.returncode == 0 else f"Publish failed. If it was a 403, make a new token at {TOKEN_URLS[section]}")


@app.cell
def _():
    import marimo as mo

    return (mo,)


if __name__ == "__main__":
    app.run()
