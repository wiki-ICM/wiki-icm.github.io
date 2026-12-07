"""Extend the Material search worker only in the experimental profile."""

from hashlib import sha256
from pathlib import Path, PurePosixPath
import re

from jinja2 import pass_context
from mkdocs.exceptions import PluginError


WORKER = re.compile(r"assets/javascripts/workers/search\.[0-9a-f]+\.min\.js")
NORMALIZER = Path(__file__).with_name("search-worker.js")


def on_files(files, *, config):
    workers = [file for file in files if WORKER.fullmatch(file.src_uri)]
    if len(workers) != 1:
        raise PluginError("No se pudo identificar el worker de búsqueda de Material.")

    worker = workers[0]
    content = NORMALIZER.read_bytes() + b"\n" + worker.content_bytes
    fingerprint = sha256(content).hexdigest()[:12]
    # Give the modified worker a new URL, keeping Material's relative Lunr imports.
    worker.dest_uri = str(PurePosixPath(worker.src_uri).with_name(f"search.wiki-{fingerprint}.js"))
    worker.content_bytes = content


def on_env(env, *, files, config):
    material_url = env.filters["url"]

    @pass_context
    def search_worker_url(context, value):
        if WORKER.fullmatch(str(value)):
            value = files.get_file_from_path(value).dest_uri
        return material_url(context, value)

    env.filters["url"] = search_worker_url
