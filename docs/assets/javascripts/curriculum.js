// The URL is the year state, including when navigating Back from Drive.
function revealYear(link) {
  const selector = link?.parentElement;
  if (!selector || selector.scrollWidth <= selector.clientWidth) return;

  // Scroll only the selector, without moving the page away from a deep link.
  const viewport = selector.getBoundingClientRect();
  const tab = link.getBoundingClientRect();
  if (tab.left < viewport.left) selector.scrollLeft += tab.left - viewport.left;
  else if (tab.right > viewport.right) selector.scrollLeft += tab.right - viewport.right;
}

const plan = document.querySelector(".wiki-plan");
if (plan) {
  const links = [...plan.querySelectorAll("[data-select-year]")];
  const panels = [...plan.querySelectorAll(".curriculum-grid")];
  const markYear = () => {
    const fragment = location.hash.slice(1);
    const panel = document.getElementById(fragment)?.closest(".curriculum-grid");
    const year = panel?.dataset.year ?? links[0].dataset.selectYear;
    for (const candidate of panels) candidate.hidden = candidate.dataset.year !== year;
    for (const link of links) {
      if (link.dataset.selectYear === year) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    }
    plan.dataset.enhanced = "";
    revealYear(links.find(link => link.dataset.selectYear === year));
  };
  for (const link of links) {
    link.addEventListener("click", (event) => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey ||
          event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (location.hash !== link.hash) history.pushState(null, "", link.hash);
      markYear();
    });
  }
  addEventListener("hashchange", markYear);
  addEventListener("popstate", markYear);
  addEventListener("pageshow", markYear);
  markYear();
  new ResizeObserver(() => revealYear(links.find(link => link.hasAttribute("aria-current"))))
    .observe(links[0].parentElement);
}

// Keep Material's search index and palette persistence; use real buttons
// for the header controls so Enter and Space work without special handlers.
const searchButton = document.querySelector(".wiki-search-open");
const searchToggle = document.getElementById("__search");
if (searchButton && searchToggle) {
  const searchDialog = document.querySelector(".md-search");
  const searchInput = searchDialog.querySelector(".md-search__input");
  const brand = document.querySelector(".wiki-brand");
  searchDialog.setAttribute("aria-label", "Búsqueda del sitio");
  // Material reads the query on keyup; paste and mobile IMEs may only emit input.
  searchInput.addEventListener("input", () => searchInput.dispatchEvent(new Event("keyup")));
  searchButton.addEventListener("click", () => {
    if (!searchToggle.checked) {
      searchToggle.click();
      searchInput.focus();
    }
  });
  searchToggle.addEventListener("change", () => {
    searchButton.setAttribute("aria-expanded", String(searchToggle.checked));
    if (!searchToggle.checked && searchDialog.contains(document.activeElement)) {
      requestAnimationFrame(() => {
        if (!searchToggle.checked &&
            (searchDialog.contains(document.activeElement) || document.activeElement === document.body)) {
          (searchButton.offsetWidth ? searchButton : brand).focus();
        }
      });
    }
  });
  searchButton.setAttribute("aria-expanded", String(searchToggle.checked));
}

const themeButton = document.querySelector(".wiki-theme-toggle");
if (themeButton) {
  const isDark = () => document.body.dataset.mdColorScheme === "wiki-dark";
  const syncTheme = () => {
    themeButton.setAttribute("aria-label", isDark() ? "Activar modo claro" : "Activar modo oscuro");
  };
  themeButton.addEventListener("click", () => {
    document.getElementById(isDark() ? "__palette_0" : "__palette_1").click();
  });
  new MutationObserver(syncTheme).observe(document.body, {
    attributes: true,
    attributeFilter: ["data-md-color-scheme"]
  });
  syncTheme();
}

const menuButton = document.querySelector(".wiki-menu-toggle");
const quickNav = document.getElementById("wiki-quick-nav");
if (menuButton && quickNav) {
  const isOpen = () => menuButton.getAttribute("aria-expanded") === "true";
  const setOpen = (open) => menuButton.setAttribute("aria-expanded", String(open));
  menuButton.addEventListener("click", () => setOpen(!isOpen()));
  quickNav.addEventListener("click", (event) => {
    if (isOpen() && event.target.closest("a")) setOpen(false);
  });
  const closeOutside = (event) => {
    if (isOpen() && !menuButton.contains(event.target) && !quickNav.contains(event.target)) setOpen(false);
  };
  document.addEventListener("click", closeOutside);
  document.addEventListener("focusin", closeOutside);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && isOpen()) {
      setOpen(false);
      menuButton.focus();
    }
  });
  matchMedia("(width < 48em)").addEventListener("change", () => setOpen(false));
  menuButton.dataset.ready = "";
}
