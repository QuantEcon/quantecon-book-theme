/**
 * ScrollSpy Module - Tracks scroll position and highlights active TOC items
 *
 * This module provides scroll tracking functionality for the page's tables of
 * contents: the sticky pane, and the menu of the toolbar's "On this page"
 * button. It highlights the currently visible section in them as the user
 * scrolls.
 */

/**
 * Initialize ScrollSpy for the sticky table of contents and the toolbar's menu
 * The pane takes part only when the .sticky class is present on its inner
 * container
 */
export function initScrollSpy() {
  const stickyToc = document.querySelector(".inner.sticky #bd-toc-nav");
  const menuToc = document.querySelector(".on-this-page__menu");

  // Both are rendered from the same list, so an index means the same section
  // in each of them
  const tocs = [stickyToc, menuToc].filter(Boolean).map(readToc);
  const sections = tocs.length > 0 ? tocs[0].sections : [];
  if (sections.length === 0) {
    return;
  }

  // Offset from top of viewport to consider a section "active"
  const OFFSET = 120;

  // Get the back-to-top button if it exists
  const backToTopBtn = document.querySelector(".back-to-top-btn");
  // Scroll threshold before showing the back-to-top button
  const BACK_TO_TOP_THRESHOLD = 300;

  /**
   * Update active state based on current scroll position
   */
  function updateActiveSection() {
    const scrollTop = window.scrollY || document.documentElement.scrollTop;
    const viewportHeight = window.innerHeight;
    let activeIndex = -1;

    // Show/hide back-to-top button based on scroll position
    if (backToTopBtn) {
      if (scrollTop > BACK_TO_TOP_THRESHOLD) {
        backToTopBtn.classList.add("visible");
      } else {
        backToTopBtn.classList.remove("visible");
      }
    }

    // Find the section that is currently in view
    // We iterate through sections and find the last one whose top is above the threshold
    for (let i = 0; i < sections.length; i++) {
      const section = sections[i];
      const rect = section.element.getBoundingClientRect();
      const sectionTop = rect.top + scrollTop;

      // Section is considered active if its top is above the offset threshold
      if (sectionTop <= scrollTop + OFFSET) {
        activeIndex = i;
      } else {
        // Since sections are in order, once we find one below threshold, stop
        break;
      }
    }

    // If we're near the bottom of the page, activate the last section
    if (
      scrollTop + viewportHeight >=
      document.documentElement.scrollHeight - 50
    ) {
      activeIndex = sections.length - 1;
    }

    tocs.forEach((toc) => markActiveSection(toc, activeIndex));
  }

  // Throttle scroll events for better performance
  let ticking = false;

  function onScroll() {
    if (!ticking) {
      window.requestAnimationFrame(() => {
        updateActiveSection();
        ticking = false;
      });
      ticking = true;
    }
  }

  // Listen for scroll events
  window.addEventListener("scroll", onScroll, { passive: true });

  // Initial update
  updateActiveSection();

  // Add copy-link buttons to each TOC entry
  if (stickyToc) {
    initCopyLinks(stickyToc);
  }
}

/**
 * Read a table of contents: its links to sections, with hierarchy info
 */
function readToc(root) {
  const sections = [];
  // Get only top-level TOC items (direct children of the main ul)
  const topLevelUl = root.querySelector("ul");
  const topLevelItems = topLevelUl
    ? Array.from(topLevelUl.children).filter((el) => el.tagName === "LI")
    : [];

  root.querySelectorAll("a").forEach((link) => {
    const href = link.getAttribute("href");
    if (href && href.startsWith("#")) {
      const targetId = href.substring(1);
      const targetElement = document.getElementById(targetId);
      if (targetElement) {
        const listItem = link.parentElement;
        // Find which top-level item this link belongs to
        // Traverse up through ancestors to find a top-level item
        let topLevelParent = null;
        let current = listItem;
        while (current) {
          if (topLevelItems.includes(current)) {
            topLevelParent = current;
            break;
          }
          // Move to parent li
          current = current.parentElement;
          if (current) {
            current = current.closest("li");
          }
        }

        sections.push({
          id: targetId,
          element: targetElement,
          link: link,
          listItem: listItem,
          topLevelItem: topLevelParent,
        });
      }
    }
  });

  return {
    root,
    sections,
    // Check if autoexpand is enabled via data attribute
    autoExpandEnabled:
      root.closest("[data-autoexpand]").dataset.autoexpand === "true",
  };
}

/**
 * Highlight one section in a table of contents, or none if there is no such
 * index
 */
function markActiveSection({ root, sections, autoExpandEnabled }, activeIndex) {
  const activeSection = sections[activeIndex];

  // First, clear all active classes
  sections.forEach((section) => {
    section.listItem.classList.remove("active");
    section.link.classList.remove("active");
    section.link.removeAttribute("aria-current");
  });

  // Clear expanded classes only if autoexpand is enabled
  if (autoExpandEnabled) {
    root.querySelectorAll("li").forEach((li) => {
      li.classList.remove("expanded");
    });
  }

  if (!activeSection) {
    return;
  }

  // When autoexpand is disabled, highlight the top-level parent instead
  // This keeps the visible section highlighted even when scrolling through subsections
  let { listItem, link } = activeSection;
  if (!autoExpandEnabled && activeSection.topLevelItem) {
    listItem = activeSection.topLevelItem;
    link = listItem.querySelector(":scope > a");
  }
  listItem.classList.add("active");
  if (link) {
    link.classList.add("active");
    link.setAttribute("aria-current", "location");
  }

  // Only do auto-expand logic if the feature is enabled
  if (autoExpandEnabled) {
    // Strategy: Expand all ancestors of the active item so it's visible,
    // AND expand the active item itself if it has children (to show its subsections)

    // 1. First, expand the active item itself if it has children
    // This ensures when you're on "4.2 Function Basics", you see 4.2.1, 4.2.2, etc.
    if (activeSection.listItem.querySelector(":scope > ul")) {
      activeSection.listItem.classList.add("expanded");
    }

    // 2. Expand all ancestors from the active item up to the root
    // Start from the parent of the active item's li
    let parentUl = activeSection.listItem.parentElement;
    while (parentUl) {
      // parentUl is a <ul>, find its parent <li>
      let parentLi = parentUl.parentElement;
      if (parentLi && parentLi.tagName === "LI") {
        // This li contains a ul (which contains our active item), so expand it
        parentLi.classList.add("expanded");
        // Move up to the next level
        parentUl = parentLi.parentElement;
      } else {
        // We've reached the top (nav element or similar)
        break;
      }
    }
  }
}

/**
 * Add copy-to-clipboard buttons next to each TOC link
 * On hover, a small copy icon appears; clicking copies the full section URL
 */
function initCopyLinks(stickyToc) {
  const tocLinks = stickyToc.querySelectorAll("a[href^='#']");

  tocLinks.forEach((link) => {
    const icon = document.createElement("span");
    icon.className = "toc-copy-link";
    icon.setAttribute("role", "button");
    icon.setAttribute("aria-label", "Copy link to section");
    icon.setAttribute("title", "Copy link to section");
    // Use a simple clipboard SVG icon
    icon.innerHTML =
      '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
      '<rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>' +
      '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>' +
      "</svg>";

    icon.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();

      const href = link.getAttribute("href");
      const url =
        window.location.origin + window.location.pathname + href;

      navigator.clipboard.writeText(url).then(() => {
        // Show brief "Copied!" feedback
        icon.classList.add("copied");
        const originalTitle = icon.getAttribute("title");
        icon.setAttribute("title", "Copied!");
        setTimeout(() => {
          icon.classList.remove("copied");
          icon.setAttribute("title", originalTitle);
        }, 1500);
      });
    });

    // Append icon inside the link so it flows inline with the text
    link.appendChild(icon);
  });
}
