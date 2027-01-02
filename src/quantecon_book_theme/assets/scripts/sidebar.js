/**
 * Sidebar Module
 * Handles sidebar toggle and persistence
 */

export function initSidebar() {
  const $sidebar = $(".qe-sidebar");
  const $sidebarToggle = $(".btn__sidebar");
  const $sidebarButton = $sidebarToggle.find("button");

  function openSidebar() {
    $sidebarToggle.addClass("btn-active");
    $sidebarButton.attr("aria-expanded", "true");
    $sidebar.removeClass("inactive");
    $(".qe-toolbar svg.feather.feather-menu").replaceWith(
      feather.icons.x.toSvg(),
    );
    localStorage.setSidebar = 1;
  }

  function closeSidebar() {
    $sidebarToggle.removeClass("btn-active");
    $sidebarButton.attr("aria-expanded", "false");
    $sidebar.addClass("inactive");
    $(".qe-toolbar svg.feather.feather-x").replaceWith(
      feather.icons.menu.toSvg(),
    );
    localStorage.setSidebar = 0;
    $(document.body).off("click.sidebar");
  }

  // Restore sidebar state from localStorage
  function setSidebar() {
    const setSidebar = localStorage.setSidebar;
    if (
      setSidebar == 1 &&
      $sidebar.hasClass("persistent") &&
      $(window).width() > 1340
    ) {
      openSidebar();
    }
  }

  setSidebar();

  // Toggle sidebar on button click
  $(document).on("click", ".btn__sidebar", function (event) {
    event.preventDefault();
    event.stopPropagation();
    if ($sidebar.hasClass("inactive")) {
      openSidebar();
      // A key press on the button has no `detail`, the number of clicks. The
      // next Tab then goes into the sidebar, past the rest of the toolbar.
      if (event.detail === 0) {
        $sidebar.trigger("focus");
      }
      // In a narrow window the next click closes it, wherever it is. One on
      // the button is left to the handler above, which would open it again.
      if (window.innerWidth <= 1340) {
        $(document.body).on("click.sidebar", function (event) {
          if (!$(event.target).closest(".btn__sidebar").length) {
            closeSidebar();
          }
        });
      }
    } else {
      closeSidebar();
    }
  });

  // Escape closes the sidebar from inside it, and goes back to the button
  $sidebar.on("keydown", function (event) {
    if (event.key === "Escape") {
      $sidebarButton.trigger("focus");
      closeSidebar();
    }
  });
}
