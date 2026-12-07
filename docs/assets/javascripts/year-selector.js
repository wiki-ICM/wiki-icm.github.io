// The fragment is the year state, including browser Back and deep links.
(() => {
  const plan = document.querySelector(".wiki-plan");
  const selector = plan.querySelector(".wiki-year-selector");
  const tabs = new Map(Array.from(selector.querySelectorAll("[data-select-year]"),
    (link) => [link.dataset.selectYear, link]));
  const panels = plan.querySelectorAll(".curriculum-grid");
  const defaultYear = tabs.keys().next().value;
  let selected;

  function revealYear() {
    if (selector.scrollWidth <= selector.clientWidth) return;
    const viewport = selector.getBoundingClientRect();
    const tab = tabs.get(selected).getBoundingClientRect();
    // Scroll only the selector, without moving the page away from a deep link.
    if (tab.left < viewport.left) selector.scrollLeft += tab.left - viewport.left;
    else if (tab.right > viewport.right) selector.scrollLeft += tab.right - viewport.right;
  }

  function markYear() {
    const panel = document.getElementById(location.hash.slice(1))?.closest(".curriculum-grid");
    const year = panel?.dataset.year ?? defaultYear;
    if (year === selected) return;
    tabs.get(selected ?? defaultYear).removeAttribute("aria-current");
    selected = year;
    tabs.get(year).setAttribute("aria-current", "true");
    for (const candidate of panels) candidate.hidden = candidate.dataset.year !== year;
    revealYear();
  }

  selector.addEventListener("click", (event) => {
    const link = event.target.closest("[data-select-year]");
    if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey ||
        event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    // Keep Material's instant router from handling this local fragment.
    event.stopPropagation();
    if (location.hash !== link.hash) history.pushState(null, "", link.hash);
    markYear();
  });
  addEventListener("hashchange", markYear);
  addEventListener("pageshow", (event) => {
    if (event.persisted) markYear();
  });
  plan.dataset.enhanced = "";
  markYear();
  new ResizeObserver(revealYear).observe(selector);
})();
