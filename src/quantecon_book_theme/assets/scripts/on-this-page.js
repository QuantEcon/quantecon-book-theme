/**
 * On This Page Module
 *
 * The toolbar button that opens the page's sections as a menu where the
 * right-hand "On this page" pane is not shown. Which of the two shows is up to
 * the stylesheet (_on-this-page.scss); the current section is marked by
 * scrollspy.js, in the menu as in the pane.
 */

/**
 * Initialize the button and its menu
 * Pages without sections have neither
 */
export function initOnThisPage() {
  const item = document.querySelector(".btn__on-this-page");
  if (!item) {
    return;
  }

  const toggle = item.querySelector(".on-this-page__toggle");
  const label = item.querySelector(".on-this-page__label");
  const menu = item.querySelector(".on-this-page__menu");

  const isShown = (element) => getComputedStyle(element).display !== "none";
  const isOpen = () => toggle.getAttribute("aria-expanded") === "true";

  function open() {
    toggle.setAttribute("aria-expanded", "true");
    // Bring the current section into view in a list longer than the menu
    const current = menu.querySelector("a.active");
    if (current) {
      const { top, height } = current.getBoundingClientRect();
      const offset = top - menu.getBoundingClientRect().top;
      menu.scrollTop += offset - (menu.clientHeight - height) / 2;
    }
  }

  function close() {
    toggle.setAttribute("aria-expanded", "false");
  }

  toggle.addEventListener("click", () => (isOpen() ? close() : open()));

  // The link itself goes to the section
  menu.addEventListener("click", (event) => {
    if (event.target.closest("a")) {
      close();
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && isOpen()) {
      close();
      toggle.focus();
    }
  });

  // Close on a press anywhere else, or when the focus moves on. Capturing,
  // because other toolbar buttons stop their clicks from bubbling.
  document.addEventListener(
    "pointerdown",
    (event) => {
      if (!item.contains(event.target)) {
        close();
      }
    },
    true,
  );
  item.addEventListener("focusout", (event) => {
    if (event.relatedTarget && !item.contains(event.relatedTarget)) {
      close();
    }
  });

  // Don't come back open after the window has been wide enough for the pane
  window.addEventListener("resize", () => {
    if (!isShown(item)) {
      close();
    }
  });

  // The toolbar's tooltip, where the button shows no label
  tippy(toggle, {
    content: label.textContent,
    touch: false,
    onShow: () => !isShown(label) && !isOpen(),
  });

  // Hidden in the page source, so that there is no dead button without
  // JavaScript
  item.hidden = false;
}
