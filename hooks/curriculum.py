"""Render the new directories without copying or changing academic links."""

import re
from functools import cache
from html import escape
from pathlib import Path

import yaml
from markdown.extensions.toc import slugify
from mkdocs.exceptions import PluginError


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
            semesters[number].append(course_from(line, source.src_uri))
    return semesters


def course_list(courses, directory=False):
    list_class = "wiki-directory-list" if directory else "wiki-course-list"
    link_class = "wiki-directory-link" if directory else "course-link"
    items = []
    for name, url in courses:
        status = "" if url else '<span class="wiki-no-material" data-search-exclude>Sin material disponible</span>'
        title = f'<span class="wiki-course-name">{escape(name)}{status}</span>'
        if url:
            card = f'<a class="{link_class} wiki-course-row" href="{escape(url)}">{title}{ARROW}</a>'
        else:
            card = f'<div class="wiki-course-row wiki-course-unavailable">{title}</div>'
        items.append(f"<li>{card}</li>")
    return f'<ul class="{list_class}">\n' + "\n".join(items) + "\n</ul>"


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
    if local:
        attrs += f' data-select-year="{year}"'
    return f'<a href="{escape(href)}"{attrs}>{label}</a>'


def year_selector(links):
    return f'<nav class="wiki-year-selector" aria-label="Años académicos">{"".join(links)}</nav>'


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
            resolved.append((course["name"], resource_from(reference) if reference else None))
        return resolved

    semesters = plan["semesters"]
    view = plan.get("view", {})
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
    selector = year_selector(year_link(year, f"#ano-{year}", year == years[0], local=True) for year in years)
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
            courses.append(course_from(line, path))
        else:
            if courses:
                output.extend(("", course_list(courses, directory), ""))
                courses.clear()
            output.append(line)
    if courses:
        output.extend(("", course_list(courses, directory), ""))
    return "\n".join(output)


def on_config(config, **kwargs):
    global curriculum, plan_2021
    curriculum = yaml.safe_load(Path(__file__).with_suffix(".yml").read_text(encoding="utf-8"))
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
        if path == "a121.md":
            plan_2021 = by_id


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
            year_link(other, files.get_file_from_path(source).url_relative_to(page.file), year == other)
            for other, source in sorted(archive.items())
        )
        semesters = {2 * year - 2 + local: courses for local, courses in semesters_from(page.file).items()}
        return (
            f"# {LEVELS[year]}\n\n"
            f"Archivo del material publicado anteriormente. [Ver la malla 2021 completa](a121.md#ano-{year}).\n\n"
            f"{DRIVE_NOTE}\n\n{links}\n\n{semester_grid(year, semesters, legacy=True)}"
        )

    if path == "ot.md":
        page.meta["title"] = "Material complementario"
        replacements = {
            "# :material-bookshelf: Otros": "# Material complementario\n\n"
                                              '<span id="otros"></span>\n\n' + DRIVE_NOTE,
            "## **:material-school: Licenciatura en Matemáticas**": "## Licenciatura en Matemáticas",
            "### **Algebra**": "### Álgebra",
            "### **Geometria**": "### Geometría",
        }
        text = "\n".join(replacements.get(line.strip(), line) for line in markdown.splitlines())
        return replace_course_runs(text.replace("\n---\n", "\n"), path, directory=True)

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
