"""Preparar el sitio experimental; solo publicar con --publicar."""

import argparse
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import mkdtemp, TemporaryDirectory
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
SOURCE_REPO = "wiki-ICM/wiki-icm.github.io"
SOURCE_BRANCHES = ("ux/malla-prototipo", "auditoria/test", "release/wiki-2.2")
TEST_REPO = "wiki-ICM/test"
TEST_REMOTE = f"https://github.com/{TEST_REPO}.git"
TEST_URL = "https://wiki-icm.github.io/test/"
REF = "refs/heads/gh-pages"
MARKER = ".wiki-icm-experimental"
MARKER_BYTES = f"Sitio generado para {TEST_REPO}\n".encode()
INPUTS = ("docs", "hooks", "overrides", "mkdocs.yml", "mkdocs.test.yml")
FONTS = Path(".cache/plugin/social/fonts")


def git_source(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def snapshot(target):
    if git_source("branch", "--show-current") not in SOURCE_BRANCHES:
        raise SystemExit(f"Publicación rechazada: la rama debe ser {' o '.join(SOURCE_BRANCHES)}.")
    origin = git_source("remote", "get-url", "origin").removesuffix(".git").lower()
    if origin not in {f"https://github.com/{SOURCE_REPO.lower()}", f"git@github.com:{SOURCE_REPO.lower()}"}:
        raise SystemExit(f"Publicación rechazada: origin debe ser {SOURCE_REPO}.")
    revision = git_source("rev-parse", "HEAD")
    tracked_fonts = git_source("ls-tree", "-d", "--name-only", revision, "--", str(FONTS))
    if git_source("status", "--porcelain", "--", *INPUTS):
        print("Hay cambios locales: se publicará exclusivamente el contenido del commit HEAD.", flush=True)
    paths = [*INPUTS, *([str(FONTS)] if tracked_fonts else [])]
    try:
        archive = subprocess.check_output(["git", "-C", str(ROOT), "archive", revision, "--", *paths])
    except subprocess.CalledProcessError:
        raise SystemExit("HEAD no contiene todos los archivos del sitio experimental. Revisa y crea los commits locales antes de publicar.") from None
    target.mkdir()
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        tar.extractall(target, filter="data")
    return revision


def build_experimental(source, output, cache):
    from bs4 import BeautifulSoup
    from mkdocs.commands.build import build
    from mkdocs.config import load_config

    config = load_config(
        config_file=str(source / "mkdocs.test.yml"), site_dir=str(output), strict=True
    )
    if config.site_url != TEST_URL or config.extra.get("wiki_experimental") is not True:
        raise SystemExit("El perfil compilado no corresponde a /test/.")
    if config.extra.get("analytics") or config.extra.get("consent") or config.extra.get("goatcounter"):
        raise SystemExit("La analítica y el consentimiento deben estar desactivados en /test/.")
    if (source / FONTS).is_dir():
        shutil.copytree(source / FONTS, cache / "fonts")
    config.plugins["material/social"].config.cache_dir = str(cache)
    config.plugins.on_startup(command="build", dirty=False)
    try:
        build(config)
    finally:
        config.plugins.on_shutdown()

    if any((output / path).exists() for path in ("CNAME", ".github", ".git")):
        raise SystemExit("El artefacto contiene configuración de repositorio o de dominio.")
    if (output / "assets/javascripts/count.js").exists():
        raise SystemExit("El artefacto experimental contiene el script de GoatCounter.")
    for page in output.rglob("*.html"):
        html = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
        if not html.select_one('meta[name="robots"][content="noindex"]'):
            raise SystemExit(f"Falta noindex: {page.relative_to(output)}")
        if html.select_one("#__analytics, #__consent, script[data-goatcounter]") or "goatcounter.com/count" in str(html):
            raise SystemExit(f"Analítica o consentimiento presentes en /test/: {page.relative_to(output)}")
        banner = html.select_one(".wiki-experimental")
        if not banner or banner.get_text(strip=True) != "Versión experimental de Wiki-ICM" or banner.find("a"):
            raise SystemExit(f"Barra experimental ausente o incorrecta: {page.relative_to(output)}")
        for canonical in html.select('link[rel="canonical"]'):
            if not canonical["href"].startswith(TEST_URL):
                raise SystemExit(f"URL canónica fuera de /test/: {canonical['href']}")
    sitemap = ElementTree.parse(output / "sitemap.xml")
    locations = sitemap.findall(".//{*}loc")
    if not locations or any(not (loc.text or "").startswith(TEST_URL) for loc in locations):
        raise SystemExit("El sitemap no está limitado a /test/.")
    (output / ".nojekyll").touch()
    (output / MARKER).write_bytes(MARKER_BYTES)


def publish(output, staging, revision):
    expected = json.loads(subprocess.check_output(
        ["gh", "repo", "view", TEST_REPO, "--json", "nameWithOwner,isPrivate,isArchived,isFork"]
    ))
    if expected["nameWithOwner"].lower() != TEST_REPO.lower() or any(
        expected[key] for key in ("isPrivate", "isArchived", "isFork")
    ):
        raise SystemExit("Publicación rechazada: el destino debe ser wiki-ICM/test público, activo y no derivado.")

    # No heredar remotos, reescrituras de URL, hooks ni opciones de push del repositorio fuente.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")

    def git(*args, capture=False):
        return subprocess.run(
            ["git", "-c", "credential.helper=!gh auth git-credential", "-c", "http.followRedirects=false", *args],
            cwd=output, env=env, check=True, capture_output=capture,
        ).stdout

    git("init", "--quiet", "--template=", "--initial-branch=gh-pages", str(staging))

    def dest(*args, capture=False):
        return git(f"--git-dir={staging / '.git'}", f"--work-tree={output}", *args, capture=capture)

    dest("remote", "add", "pruebas", TEST_REMOTE)
    for flags in ((), ("--push",)):
        if dest("remote", "get-url", *flags, "pruebas", capture=True).decode().strip() != TEST_REMOTE:
            raise SystemExit("Publicación rechazada: URL remota inesperada.")
    refs = {line.split()[1] for line in dest("ls-remote", "--heads", "pruebas", capture=True).decode().splitlines()}
    if REF in refs:
        dest("fetch", "--no-tags", "pruebas", REF)
        try:
            marker = dest("show", f"FETCH_HEAD:{MARKER}", capture=True)
        except subprocess.CalledProcessError:
            marker = None
        if marker != MARKER_BYTES:
            raise SystemExit("Publicación rechazada: la rama remota no es un despliegue experimental gestionado.")
        dest("update-ref", REF, "FETCH_HEAD")
    elif refs:
        raise SystemExit("La primera publicación requiere un repositorio de destino vacío.")

    for field in ("user.name", "user.email"):
        dest("config", field, git_source("config", "--get", field))
    dest("add", "--all", "--force", "--", ".")
    difference = subprocess.run(
        ["git", f"--git-dir={staging / '.git'}", f"--work-tree={output}", "diff", "--cached", "--quiet"],
        cwd=output, env=env,
    )
    if difference.returncode == 0:
        print("El sitio no cambió; no se generó un commit de publicación.")
        return
    if difference.returncode != 1:
        difference.check_returncode()
    dest("commit", "-m", f"Publica Wiki-ICM experimental desde {revision[:12]}")
    dest("push", "--no-force", "pruebas", f"{REF}:{REF}")


def main():
    sys.dont_write_bytecode = True
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publicar", action="store_true",
                        help="envía el sitio compilado del commit HEAD a wiki-ICM/test:gh-pages")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="wiki-icm-preparacion-") as temp:
        work = Path(temp)
        if args.publicar:
            source = work / "source"
            revision = snapshot(source)
            output = work / "site"
        else:
            source = ROOT
            output = Path(mkdtemp(prefix="wiki-icm-pruebas-")) / "test"
        build_experimental(source, output, work / "social")
        if args.publicar:
            publish(output, work / "publish", revision)
            print(f"Destino experimental: {TEST_URL}")
        else:
            print(f"Sitio experimental compilado (sin publicar): {output}")


if __name__ == "__main__":
    main()
