"""Render the new directories without copying or changing academic links."""

import re
from functools import cache
from html import escape
from pathlib import Path

import yaml
from markdown.extensions.toc import slugify
from mkdocs.exceptions import PluginError
from mkdocs.plugins import event_priority
from mkdocs.structure.files import File


SEMESTER = re.compile(r"## \*\*:calendar: Semestre ([12])\*\*")
COURSE = re.compile(
    r"\[(?::[\w-]+:\s+)?([^\]]+)\]"
    r"\((https://drive\.google\.com/drive/folders/[^)\s]+)\)"
    r"\{\s*\.course-link\s*\}"
)
EMOJI = re.compile(r":[\w-]+:\s*")
LEVELS = {2: "Segundo año", 3: "Tercer año", 4: "Cuarto año", 5: "Quinto año", 6: "Sexto año"}
AREAS = {
    "num": "Análisis Numérico y EDP",
    "discreta": "Matemáticas Discretas",
    "estadistica": "Estadística y Procesos Estocásticos",
    "opti": "Optimización y Control",
}
DRIVE_NOTE = '<p class="wiki-note">Los enlaces de asignaturas abren Google Drive.</p>'
ARROW = '<span class="wiki-arrow" aria-hidden="true" data-search-exclude>↗</span>'


def course_from(line, location):
    match = COURSE.fullmatch(line.strip())
    if not match:
        raise PluginError(f"No se pudo leer el enlace de asignatura en {location}: {line}")
    return match[1].strip(), match[2]


def identified_course(name, url, path):
    course_id = material_course_ids.get(f"{path}#{name}") or slugify(name, "-")
    return name, url, course_id


def semesters_from(source):
    semesters = {}
    number = None
    for line in source.content_string.splitlines():
        if line.startswith("## "):
            heading = SEMESTER.fullmatch(line.strip())
            number = int(heading[1]) if heading else None
            if number is not None:
                semesters.setdefault(number, [])
        if ".course-link" in line:
            if number is None:
                raise PluginError(f"Asignatura sin semestre en {source.src_uri}: {line}")
            name, url = course_from(line, source.src_uri)
            semesters[number].append(identified_course(name, url, source.src_uri))
    return semesters


def course_list(courses, directory=False):
    list_class = "wiki-directory-list" if directory else "wiki-course-list"
    link_class = "wiki-directory-link" if directory else "course-link"
    items = []
    for name, url, course_id in courses:
        status = "" if url else '<span class="wiki-no-material" data-search-exclude>Sin material disponible</span>'
        title = f'<span class="wiki-course-name">{escape(name)}{status}</span>'
        if url:
            card = (
                f'<a class="{link_class} wiki-course-row" data-course-id="{escape(course_id)}" '
                f'href="{escape(url)}">{title}{ARROW}</a>'
            )
        else:
            card = f'<div class="wiki-course-row wiki-course-unavailable">{title}</div>'
        items.append(f"<li>{card}</li>")
    return f'<ul class="{list_class}">\n' + "\n".join(items) + "\n</ul>"


def complementary_catalog():
    """Load the nonempty careers and areas and keep exact Drive destinations."""
    catalog_path = Path(__file__).with_name("complementary.yml")
    data = yaml.safe_load(catalog_path.read_text(encoding="utf-8")) or {}
    catalog = {}
    for slug, career in data.items():
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise PluginError(f"Identificador de carrera no válido: {slug}")
        areas = {}
        for name, courses in career["areas"].items():
            available = []
            for course in courses:
                url = course.get("drive")
                if not url:
                    continue
                if not re.fullmatch(r"https://drive\.google\.com/drive/folders/[^)\s]+", url):
                    raise PluginError(f"Enlace a Drive no válido en {name}: {course['name']}")
                available.append((course["name"], url, slugify(course["name"], "-")))
            if available:
                areas[name] = available
        if areas:
            catalog[f"ot/{slug}.md"] = {**career, "areas": areas}
    return catalog


def complementary_directory(page, files):
    cards = []
    for path, career in complementary.items():
        href = escape(files.get_file_from_path(path).url_relative_to(page.file))
        slug = Path(path).stem
        aliases = "".join(f'<span id="{escape(anchor)}"></span>' for anchor in career.get("legacy_anchors", []))
        cards.append(
            f'<a class="wiki-home-card" id="{slug}" href="{href}">'
            f'<span>{aliases}<span class="wiki-card-title">{escape(career["name"])}</span>\n'
            f'<span class="wiki-card-description">{escape(career["description"])}</span></span>\n'
            '<span class="wiki-arrow" aria-hidden="true" data-search-exclude>→</span></a>'
        )
    if not cards:
        return '<p class="wiki-note">No hay carreras con material disponible.</p>'
    return '<nav class="wiki-complementary-grid" aria-label="Carreras">\n' + "\n".join(cards) + "\n</nav>"


def complementary_areas(career):
    areas = []
    for name, courses in career["areas"].items():
        heading = slugify(name, "-")
        areas.append(
            f'<section class="wiki-complementary-area" aria-labelledby="{escape(heading)}">\n'
            f'<h2 id="{escape(heading)}">{escape(name)}</h2>\n'
            f'{course_list(courses, directory=True)}</section>'
        )
    return '<div class="wiki-complementary-grid">\n' + "\n".join(areas) + "\n</div>"


def semester_grid(year, semesters, *, legacy=False, orientations=None, summer=None):
    columns = []
    for number, courses in semesters.items():
        body = course_list(courses)
        if orientations and number in orientations:
            body += (
                '<details class="wiki-orientations"><summary>Asignaturas de orientación</summary>'
                '<p class="wiki-note">Opciones documentadas en la tabla de convalidaciones. '
                'No se cursan todas.</p>'
                + course_list(orientations[number]) + "</details>"
            )
        old_anchor = (
            f'<span id="semestre-{number - 2 * year + 2}" class="wiki-legacy-anchor"></span>'
            if legacy else ""
        )
        columns.append(
            f'<section class="wiki-semester">{old_anchor}'
            f'<h2 id="semestre-{number}">Semestre {number}</h2>\n{body}</section>'
        )
    if summer:
        columns.append(
            f'<section class="wiki-semester wiki-summer"><h2 id="estival-{year}">Período estival</h2>\n'
            + course_list(summer) + "</section>"
        )
    return f'<div class="curriculum-grid" id="ano-{year}" data-year="{year}">\n' + "\n".join(columns) + "\n</div>"


def year_link(year, href, current=False, local=False):
    label = f"{year}° año"
    attrs = (' aria-current="true"' if local else ' aria-current="page"') if current else ""
    return f'<a href="{escape(href)}" data-select-year="{year}"{attrs}>{label}</a>'


def year_selector(links, plan_year):
    return (
        f'<nav class="wiki-year-selector" data-curriculum-plan="{plan_year}" '
        f'aria-label="Años académicos">{"".join(links)}</nav>'
    )


def plan_content(plan, resource_from):
    def resolve(courses):
        resolved = []
        for course in courses:
            if course.get("hidden") or course.get("slot") in {"complementary", "elective"}:
                continue
            equivalent = course.get("equivalent")
            target = plan_2021.get(equivalent) if equivalent else None
            if equivalent and target is None:
                raise PluginError(f"No se encontró la equivalencia 2021 de {course['id']}: {equivalent}")
            reuse = course.get("reuse")
            if reuse:
                target = plan_2021.get(reuse)
                if not target or not target.get("material"):
                    raise PluginError(f"No se encontró el material 2021 asignado a {course['id']}: {reuse}")
            elif not course.get("link_equivalent", True):
                target = None
            reference = course.get("material") or (target and target.get("material"))
            resolved.append((course["name"], resource_from(reference) if reference else None, course["id"]))
        return resolved

    view = plan.get("view", {})
    hidden_semesters = set(view.get("hide_semesters", []))
    semesters = {number: courses for number, courses in plan["semesters"].items() if number not in hidden_semesters}
    orientations = plan.get("orientations", {}) if view.get("show_orientations", True) else {}
    summer = plan.get("summer", {}) if view.get("show_summer", True) else {}
    registered_years = {(number + 1) // 2 for number in semesters} | summer.keys()
    years = sorted(registered_years - set(view.get("hide_years", [])))
    panels = [
        semester_grid(
            year,
            {n: resolve(semesters[n]) for n in (2 * year - 1, 2 * year) if n in semesters},
            orientations={n: resolve(orientations[n]) for n in (2 * year - 1, 2 * year) if n in orientations},
            summer=resolve(summer.get(year, [])),
        )
        for year in years
    ]
    selector = year_selector(
        (year_link(year, f"#ano-{year}", year == years[0], local=True) for year in years),
        plan["year"],
    )
    return (
        "# " + plan["title"] + "\n\n"
        "Consulta el plan por año y abre el material disponible.\n\n" + DRIVE_NOTE + "\n\n"
        f'<div class="wiki-plan">\n{selector}\n' + "\n".join(panels) + "\n</div>\n\n"
    )


def replace_course_runs(markdown, path, directory=False):
    """Keep other text and headings while grouping adjacent Drive links."""
    output, courses = [], []
    for line in markdown.splitlines():
        if ".course-link" in line:
            name, url = course_from(line, path)
            courses.append(identified_course(name, url, path))
        else:
            if courses:
                output.extend(("", course_list(courses, directory), ""))
                courses.clear()
            output.append(line)
    if courses:
        output.extend(("", course_list(courses, directory), ""))
    return "\n".join(output)


def on_config(config, **kwargs):
    global curriculum, plan_2021, complementary, material_course_ids
    complementary = complementary_catalog()
    curriculum = yaml.safe_load(Path(__file__).with_suffix(".yml").read_text(encoding="utf-8"))
    material_course_ids = {}
    for path, plan in curriculum["plans"].items():
        groups = [
            *plan["semesters"].values(),
            *plan.get("orientations", {}).values(),
            *plan.get("summer", {}).values(),
            plan.get("references", []),
        ]
        by_id = {}
        for course in (course for group in groups for course in group):
            if course["id"] in by_id:
                raise PluginError(f"Asignatura repetida en {path}: {course['id']}")
            by_id[course["id"]] = course
            if course.get("material"):
                material_course_ids.setdefault(course["material"], course["id"])
        if path == "a121.md":
            plan_2021 = by_id


@event_priority(50)  # Register generated pages before htmlproofer indexes the routes.
def on_files(files, *, config, **kwargs):
    for path, career in complementary.items():
        if files.get_file_from_path(path):
            raise PluginError(f"La ruta generada para Material complementario ya existe: {path}")
        files.append(File.generated(config, path, content=f"# {career['name']}\n"))
    return files


def on_page_markdown(markdown, *, page, files, **kwargs):
    path = page.file.src_uri
    plans, archive = curriculum["plans"], curriculum["archive"]

    def source_for(source_path):
        source = files.get_file_from_path(source_path)
        if not source:
            raise PluginError(f"No se encontró la fuente de asignaturas {source_path}")
        return source

    @cache
    def resources_in(source_path):
        return [
            course_from(line, source_path)
            for line in source_for(source_path).content_string.splitlines()
            if ".course-link" in line
        ]

    def resource_from(reference):
        source_path, _, name = reference.partition("#")
        matches = [url for original, url in resources_in(source_path) if original == name]
        if len(matches) != 1:
            raise PluginError(f"Referencia de material no encontrada o ambigua: {reference}")
        return matches[0]

    if path in plans:
        plan = plans[path]
        page.meta["title"] = plan["title"]
        content = plan_content(plan, resource_from)
        if path == "a121.md":
            content = content.replace("\n\n", '\n\n<span id="primer-ano"></span>\n\n', 1)
        return content

    if path in archive.values():
        year = next(year for year, source in archive.items() if path == source)
        page.meta["title"] = LEVELS[year]
        page.meta["search"] = {"exclude": True}
        links = year_selector(
            (year_link(other, files.get_file_from_path(source).url_relative_to(page.file), year == other)
             for other, source in sorted(archive.items())),
            plans["a121.md"]["year"],
        )
        semesters = {2 * year - 2 + local: courses for local, courses in semesters_from(page.file).items()}
        return (
            f"# {LEVELS[year]}\n\n"
            f"Archivo del material publicado anteriormente. [Ver la malla 2021 completa](a121.md#ano-{year}).\n\n"
            f"{DRIVE_NOTE}\n\n{links}\n\n{semester_grid(year, semesters, legacy=True)}"
        )

    if path == "ot.md":
        page.meta["title"] = "Material complementario"
        return markdown.rstrip() + "\n\n" + complementary_directory(page, files)

    if path in complementary:
        career = complementary[path]
        page.meta.update(title=career["name"], wiki_parent={"path": "ot/", "title": "Material complementario"})
        return markdown.rstrip() + "\n\n" + DRIVE_NOTE + "\n\n" + complementary_areas(career)

    if path.startswith("electivos/") and path != "electivos/index.md":
        first, _, body = markdown.partition("\n")
        old_title = EMOJI.sub("", first.strip("# ")).strip()
        category = Path(path).parent.name
        title = AREAS.get(Path(path).stem, "Electivos libres")
        kind = {"obligatorios": "Electivos obligatorios", "opcionales": "Electivos opcionales"}.get(category)
        page.meta.update(title=f"{title} · {kind.lower()}" if kind else title,
                         wiki_parent={"path": "electivos/", "title": "Electivos"})
        body = re.sub(r"^\[← Volver a electivos\].*\n|^---\s*$", "", body, flags=re.MULTILINE)
        body = re.sub(r"^## .*Listado de Asignaturas.*$", "## Asignaturas { #listado-de-asignaturas }",
                      body, flags=re.MULTILINE)
        intro = f"{kind}.\n\n" if kind else ""
        listing = replace_course_runs(body, path)
        notice = DRIVE_NOTE if ".course-link" in body else '<p class="wiki-note">Sin asignaturas registradas.</p>'
        return f"# {title} {{ #{slugify(old_title, '-')} }}\n\n{intro}{notice}\n\n{listing}"
