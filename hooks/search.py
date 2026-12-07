"""Extend Material search and version the JavaScript changed at build time."""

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
BUNDLE = re.compile(r"assets/javascripts/bundle\.[0-9a-f]+\.min\.js")
NORMALIZER = Path(__file__).with_name("search-worker.js")
LUNR = "assets/javascripts/lunr/"
SPANISH_LUNR = ("min/lunr.stemmer.support.min.js", "min/lunr.es.min.js")
LANGUAGE_LOADER = b"function Ie(t){return W"
SPANISH_LOADER = (
    b'function Ie(t){if(t.lang.length===1&&t.lang[0]==="es"&&self.lunr.es)'
    b'return Promise.resolve();return W'
)

# Material 9.8.2 initializes both the worker and its index on navigation. Keep
# its existing UI/keyboard integration but connect that worker on first use.
# Validate the exact upstream code so an upgrade cannot silently break search.
EAGER = (
    b'let r=Mn(e);return L($(location.protocol!=="file:"),Je("search")).pipe(Re(o=>o),b(()=>t))'
    b'.subscribe(({config:o,docs:n})=>r.next({type:0,data:{config:o,docs:n,options:{suggest:V("search.suggest")}}})),r'
)
LAZY = (
    b'const bridge=new T;Je("search").pipe(Re(Boolean)).subscribe(()=>{'
    b'const worker=Mn(e);worker.subscribe(msg=>bridge.next(msg));'
    b'bridge.subscribe(msg=>{if(msg.type===2)worker.next(msg)});'
    b't.subscribe(({config,docs})=>worker.next({type:0,data:{config,docs,options:{suggest:V("search.suggest")}}}));'
    b'});return bridge'
)
VERSIONED = {"extra.css", "assets/javascripts/curriculum.js", "assets/javascripts/year-selector.js"}


def fingerprint(file, content):
    path = PurePosixPath(file.src_uri)
    digest = sha256(content).hexdigest()[:12]
    file.dest_uri = str(path.with_name(f"{path.name.split('.', 1)[0]}.wiki-{digest}{path.suffix}"))
    file.content_bytes = content


def theme_asset(files, pattern):
    matching = [file for file in files if pattern.fullmatch(file.src_uri)]
    if len(matching) != 1:
        raise PluginError(f"No se pudo identificar el recurso de Material: {pattern.pattern}")
    file = matching[0]
    if source_map := files.get_file_from_path(file.src_uri + ".map"):
        files.remove(source_map)
    return file, file.content_bytes.rsplit(b"\n//# sourceMappingURL=", 1)[0]


def on_files(files, *, config):
    # Material's map cannot describe the prepended worker code.
    worker, source = theme_asset(files, WORKER)
    if config.plugins["material/search"].config.lang == ["es"]:
        if source.count(LANGUAGE_LOADER) != 1:
            raise PluginError("Cambió el cargador de idiomas de Material: revisar el worker en español.")
        # Initialize the bundled Spanish support in the worker itself: two
        # fewer network requests on the user's first search, none on page load.
        language = [files.get_file_from_path(LUNR + name) for name in SPANISH_LUNR]
        if any(file is None for file in language):
            raise PluginError("Faltan los archivos de Lunr para el índice en español.")
        source = b"\n;\n".join([source.replace(LANGUAGE_LOADER, SPANISH_LOADER),
                                 *(file.content_bytes for file in language)])
        for file in list(files):
            if file.src_uri.startswith(LUNR):
                files.remove(file)
    fingerprint(worker, NORMALIZER.read_bytes() + b"\n" + source)

    bundle, source = theme_asset(files, BUNDLE)
    if source.count(EAGER) != 1:
        raise PluginError("Cambió el arranque de la búsqueda de Material: revisar la carga diferida.")
    fingerprint(bundle, source.replace(EAGER, LAZY))

    for path in VERSIONED:
        asset = files.get_file_from_path(path)
        fingerprint(asset, asset.content_bytes)

def on_env(env, *, files, config):
    material_url = env.filters["url"]
    paths = {file.src_uri: file.dest_uri for file in files if file.src_uri in VERSIONED
             or WORKER.fullmatch(file.src_uri) or BUNDLE.fullmatch(file.src_uri)}

    @pass_context
    def versioned_url(context, value):
        return material_url(context, paths.get(str(value), value))

    env.filters["url"] = versioned_url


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
            "wikiCourse": {"names": names},
        }


@event_priority(-50)  # Material must finish writing its normal page index first.
def on_post_build(*, config):
    site = Path(config.site_dir)
    index = site / "search/search_index.json"
    data = json.loads(index.read_text(encoding="utf-8"))
    data["docs"].extend(list(course_documents(site, data["docs"])))
    index.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
