"""Extend Material search only in the experimental profile."""

from hashlib import sha256
from html import escape
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup
from jinja2 import pass_context
from mkdocs.exceptions import PluginError
from mkdocs.plugins import event_priority


WORKER = re.compile(r"assets/javascripts/workers/search\.[0-9a-f]+\.min\.js")
NORMALIZER = Path(__file__).with_name("search-worker.js")
LUNR = "assets/javascripts/lunr/"
SPANISH_LUNR = {"min/lunr.es.min.js", "min/lunr.stemmer.support.min.js"}


def on_files(files, *, config):
    workers = [file for file in files if WORKER.fullmatch(file.src_uri)]
    if len(workers) != 1:
        raise PluginError("No se pudo identificar el worker de búsqueda de Material.")

    worker = workers[0]
    # Material's map cannot describe the prepended worker code.
    source = worker.content_bytes.rsplit(b"\n//# sourceMappingURL=", 1)[0]
    content = NORMALIZER.read_bytes() + b"\n" + source
    fingerprint = sha256(content).hexdigest()[:12]
    # Give the modified worker a new URL, keeping Material's relative Lunr imports.
    worker.dest_uri = str(PurePosixPath(worker.src_uri).with_name(f"search.wiki-{fingerprint}.js"))
    worker.content_bytes = content
    if source_map := files.get_file_from_path(worker.src_uri + ".map"):
        files.remove(source_map)

    if config.plugins["material/search"].config.lang == ["es"]:
        # Material's worker only imports these two files for a Spanish index.
        for file in list(files):
            if file.src_uri.startswith(LUNR) and file.src_uri.removeprefix(LUNR) not in SPANISH_LUNR:
                files.remove(file)


def on_env(env, *, files, config):
    material_url = env.filters["url"]

    @pass_context
    def search_worker_url(context, value):
        if WORKER.fullmatch(str(value)):
            value = files.get_file_from_path(value).dest_uri
        return material_url(context, value)

    env.filters["url"] = search_worker_url


def course_rows(site, location):
    # Read the compiled rows so visibility, equivalences and reused material
    # are decided by the same curriculum code as on the published pages.
    path = site / unquote(location)
    if not location or location.endswith("/"):
        path /= "index.html"
    article = BeautifulSoup(path.read_bytes(), "html.parser").select_one("#wiki-main")
    if not article:
        return

    heading = article.h1
    rows = article.select(".wiki-plan .wiki-course-row, .wiki-complementary-area .wiki-course-row")
    if location.startswith("electivos/"):
        rows = article.select(".wiki-course-row")

    for row in rows:
        name = row.select_one(".wiki-course-name").find(string=True, recursive=False).strip()
        title = heading.get_text(" ", strip=True)
        if semester := row.find_parent(class_="wiki-semester"):
            context = f"{title} · {semester.h2.get_text(' ', strip=True)}"
            if row.find_parent(class_="wiki-orientations"):
                context += " · Orientación"
        elif area := row.find_parent(class_="wiki-complementary-area"):
            context = f"Recursos complementarios · {title} · {area.h2.get_text(' ', strip=True)}"
        else:
            crumb = article.select_one(".wiki-crumbs [aria-current=page]")
            context = crumb.get_text(" ", strip=True) if crumb else title
        yield name, context, row.get("href")


def course_documents(site, docs):
    groups = {}
    for doc in docs:
        page = doc["location"]
        if "#" in page:
            continue
        for name, context, drive in course_rows(site, page):
            # A sharing parameter doesn't change the identity of a Drive folder.
            key = (urlsplit(drive).path.rstrip("/") if drive else None) or (page, name, context)
            group = groups.setdefault(key, {"page": page, "drive": drive, "entries": {}})
            group["entries"][name, context] = None

    for number, group in enumerate(groups.values(), 1):
        entries = group["entries"]
        names = list(dict.fromkeys(name for name, _ in entries))
        contexts = [f"{context} ({name})" if len(names) > 1 else context for name, context in entries]
        drive, page = group["drive"], group["page"]
        if not drive:
            contexts.append("Sin material disponible")
        yield {
            # Unique refs let Material render each result as a standalone item.
            # For a course without material, the worker links to its malla.
            "location": drive or f"{page}?asignatura={number}",
            "title": escape(" / ".join(names)),
            "text": f"<p>{escape('; '.join(contexts))}</p>",
            "wikiCourse": {"url": drive or page, "names": names},
        }


@event_priority(-50)  # Material must finish writing its normal page index first.
def on_post_build(*, config):
    site = Path(config.site_dir)
    index = site / "search/search_index.json"
    data = json.loads(index.read_text(encoding="utf-8"))
    data["docs"].extend(list(course_documents(site, data["docs"])))
    index.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
