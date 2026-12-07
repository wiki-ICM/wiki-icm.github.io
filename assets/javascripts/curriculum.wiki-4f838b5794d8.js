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
