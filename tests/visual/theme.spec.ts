import { test, expect, Locator, Page } from "@playwright/test";

/**
 * Visual regression tests for quantecon-book-theme.
 *
 * Snapshots are captured against the quantecon-book-theme-fixtures site,
 * which contains a curated set of synthetic pages (one per theme surface)
 * plus real-world lecture captures that previously exposed theme bugs.
 *
 * Since fixtures don't execute notebooks, every page renders deterministic
 * output — there is no need to skip full-page screenshots for "pages with
 * plots" as the previous lecture-python-programming setup required.
 */

// Wait for the page to fully settle, including MathJax typesetting when the
// page contains math (pages without MathJax pass the typeset gate
// immediately; the font and height-stability waits below apply to every
// page).
//
// After MathJax's startup promise resolves, font loading and late reflow
// can still shift the total page height for a short window. Full-page
// screenshots fail outright on any dimension mismatch (before pixel
// tolerances apply), so a fixed post-typeset delay isn't enough: math-heavy
// pages were observed settling ~60px apart between runs on mobile-chrome.
// Instead of sleeping, wait for web fonts and then require the document
// height to hold steady across consecutive polls.
//
// NB: waitForFunction's second positional parameter is `arg` (forwarded to
// the page function) — `timeout`/`polling` options must go third.
async function waitForReady(page: Page) {
  await page.waitForLoadState("networkidle");
  await page.waitForFunction(
    () => {
      const mj = (window as any).MathJax;
      if (!mj || !mj.startup || !mj.startup.promise) return true;
      return mj.startup.promise.then(() => true);
    },
    undefined,
    { timeout: 15000 }
  );
  await page.waitForFunction(
    () => document.fonts.ready.then(() => true),
    undefined,
    { timeout: 15000 }
  );
  // Stable means three consecutive 250ms polls (750ms) without the
  // document height changing.
  await page.waitForFunction(
    () => {
      const w = window as any;
      const height = Math.max(
        document.body.scrollHeight,
        document.documentElement.scrollHeight
      );
      if (w.__qeLastHeight === height) {
        w.__qeStablePolls = (w.__qeStablePolls ?? 0) + 1;
      } else {
        w.__qeLastHeight = height;
        w.__qeStablePolls = 0;
      }
      return w.__qeStablePolls >= 3;
    },
    undefined,
    { timeout: 15000, polling: 250 }
  );
}

// hasMath: true loosens the snapshot tolerance for that page. MathJax font
// metrics shift slightly across environments (Ubuntu CI vs macOS local),
// so pages with rendered math need a wider tolerance than the strict default.
// Pages without math keep the default `maxDiffPixelRatio: 0.01` from
// playwright.config.ts so sub-pixel regressions still get caught.
//
// fullPage: false skips the full-page screenshot test entirely. Use for
// real-world fixtures where the rendered page height isn't stable enough
// for pixel comparison (MathJax + dynamic content can shift total height
// by hundreds of pixels between runs, which fails Playwright's
// dimension-matched comparison regardless of tolerance). The header region
// test still runs and provides theme-regression coverage; the full page is
// reviewable via the Netlify preview.
const fixturePages = [
  { name: "intro",            path: "/intro.html",                                       hasMath: false, fullPage: true  },
  { name: "typography",       path: "/synthetic/typography.html",                        hasMath: false, fullPage: true  },
  { name: "definition-lists", path: "/synthetic/definition-lists.html",                  hasMath: true,  fullPage: true  },
  { name: "code-blocks",      path: "/synthetic/code-blocks.html",                       hasMath: false, fullPage: true  },
  { name: "math",             path: "/synthetic/math.html",                              hasMath: true,  fullPage: true  },
  { name: "admonitions",      path: "/synthetic/admonitions.html",                       hasMath: true,  fullPage: true  },
  { name: "exercises",        path: "/synthetic/exercises.html",                         hasMath: true,  fullPage: true  },
  { name: "proofs",           path: "/synthetic/proofs.html",                            hasMath: true,  fullPage: true  },
  { name: "tables",           path: "/synthetic/tables.html",                            hasMath: true,  fullPage: true  },
  { name: "figures",          path: "/synthetic/figures.html",                           hasMath: false, fullPage: true  },
  { name: "toc-deep-nesting", path: "/synthetic/toc-deep-nesting.html",                  hasMath: false, fullPage: true  },
  { name: "long-page",        path: "/synthetic/long-page.html",                         hasMath: true,  fullPage: true  },
  { name: "cross-references", path: "/synthetic/cross-references.html",                  hasMath: true,  fullPage: true  },
  { name: "prob-matrix",      path: "/real-world/from-lecture-python/prob_matrix.html",  hasMath: true,  fullPage: false },
];

test.describe("Visual Regression Tests", () => {
  for (const page of fixturePages) {
    test(`${page.name} - full page screenshot`, async ({ page: browserPage }, testInfo) => {
      test.skip(!page.fullPage, "full-page screenshot disabled for this fixture (height instability)");
      await browserPage.goto(page.path);
      await waitForReady(browserPage);

      await expect(browserPage).toHaveScreenshot(`${page.name}.png`, {
        fullPage: true,
        // Default 5000ms isn't enough for long fixtures like long-page
        // (which has math + many sections). 30s covers stitching the
        // tallest stable pages and is harmless for short ones (they finish
        // in well under a second).
        timeout: 30000,
        // Apply the looser tolerance only for pages with rendered math.
        // Non-math pages keep the strict default from playwright.config.ts.
        ...(page.hasMath ? { maxDiffPixelRatio: 0.05 } : {}),
      });
    });

    test(`${page.name} - header region`, async ({ page: browserPage }) => {
      await browserPage.goto(page.path);
      await waitForReady(browserPage);

      const header = browserPage.locator(".qe-page__header");
      if (await header.isVisible()) {
        await expect(header).toHaveScreenshot(`${page.name}-header.png`);
      }
    });
  }
});

test.describe("Theme Features", () => {
  test("dark mode toggle", async ({ page }) => {
    await page.goto("/synthetic/typography.html");
    await waitForReady(page);

    const contrastBtn = page.locator(".btn__contrast");
    if (await contrastBtn.isVisible()) {
      await contrastBtn.click();
      await page.waitForTimeout(300);

      await expect(page).toHaveScreenshot("dark-mode.png", {
        fullPage: true,
      });
    }
  });

  // A shadow spread over the window dims or fades the whole page (#497).
  for (const [name, dark, rtl] of [
    ["dark mode", true, false],
    ["RTL", false, true],
    ["dark mode in RTL", true, true],
  ] as const) {
    test(`sidebar casts no shadow on the page - ${name}`, async ({ page }) => {
      await page.goto("/synthetic/typography.html");
      await waitForReady(page);
      await page.evaluate(
        ([dark, rtl]) => {
          document.body.classList.toggle("dark-theme", dark);
          if (rtl) document.body.dir = "rtl";
        },
        [dark, rtl]
      );

      const sidebar = page.locator(".qe-sidebar");
      for (const closed of [true, false]) {
        await sidebar.evaluate(
          (element, closed) => element.classList.toggle("inactive", closed),
          closed
        );
        await expect(sidebar).toHaveCSS("box-shadow", "none");
      }
    });
  }

  // Figures are drawn for a white page, so dark mode puts white behind them. The
  // class `dark-light`, on the image or around it, takes the white away.
  test.describe("figures in dark mode", () => {
    const img = (className = "") =>
      `<img class="${className}" width="9" height="9" src="data:image/gif;base64,R0lGODlhAQABAAAAACwAAAAAAQABAAA=">`;
    const FIGURES = {
      image: `<p>${img()}</p>`,
      "image with a link": `<a class="image-reference" href="#">${img()}</a>`,
      figure: `<figure>${img()}</figure>`,
      plot: `<div class="cell_output">${img()}</div>`,
    };
    const DARK_LIGHT = {
      "on the image": `<figure>${img("dark-light")}</figure>`,
      "on the figure": `<figure class="dark-light">${img()}</figure>`,
      "further out": `<div class="dark-light"><div><figure>${img()}</figure></div></div>`,
    };
    const NONE = "rgba(0, 0, 0, 0)";

    // Put the figures at the top of the page, and return their images' styles
    async function styles(
      page: Page,
      figures: Record<string, string>,
      dark: boolean,
      contentClass = "",
    ) {
      await page.goto("/synthetic/typography.html");
      await waitForReady(page);
      // The theme remembers the mode, so a second visit may start in the dark
      const isDark = (await page.locator("body.dark-theme").count()) > 0;
      if (isDark !== dark) await page.locator(".btn__contrast").click();
      await expect(page.locator("body.dark-theme")).toHaveCount(dark ? 1 : 0);
      return page.locator(".qe-page__content").evaluate((content, [figures, contentClass]) => {
        content.className += ` ${contentClass}`;
        const read = (image: Element) => {
          const { backgroundColor, borderRadius, padding, filter, opacity } =
            getComputedStyle(image);
          return { backgroundColor, borderRadius, padding, filter, opacity };
        };
        const added = Object.entries(figures).map(([name, html]) => {
          const box = document.createElement("div");
          box.innerHTML = html;
          content.prepend(box);
          return [name, read(box.querySelector("img")!)] as const;
        });
        return {
          ...Object.fromEntries(added),
          licence: read(document.querySelector(".qe-page__footer img")!),
        };
      }, [figures, contentClass] as const);
    }

    test("have a white background", async ({ page }) => {
      const light = await styles(page, FIGURES, false);
      const dark = await styles(page, FIGURES, true);
      for (const name of Object.keys(FIGURES)) {
        expect(light[name], name).toMatchObject({ backgroundColor: NONE, borderRadius: "0px" });
        expect(dark[name], name).toMatchObject({
          backgroundColor: "rgb(255, 255, 255)",
          borderRadius: "2px",
          padding: "0px",
        });
      }
      // The theme's own images are not figures
      expect(dark.licence.backgroundColor).toBe(NONE);
    });

    test("have none with the class dark-light", async ({ page }) => {
      const { licence, ...dark } = await styles(page, DARK_LIGHT, true);
      for (const [name, style] of Object.entries(dark)) {
        expect(style, name).toMatchObject({ backgroundColor: NONE, borderRadius: "0px" });
        // Wherever the class is, the figure looks the same
        expect(style, name).toEqual(dark["on the image"]);
      }
      const whole = await styles(page, { figure: FIGURES.figure }, true, "dark-light");
      expect(whole.figure).toEqual(dark["on the image"]);
    });

    test("have none with PyData's class only-dark", async ({ page }) => {
      const dark = await styles(
        page,
        {
          "on the image": `<figure>${img("only-dark")}</figure>`,
          "on the figure": `<figure class="only-dark">${img()}</figure>`,
        },
        true,
      );
      expect(dark["on the image"].backgroundColor).toBe(NONE);
      expect(dark["on the figure"].backgroundColor).toBe(NONE);
    });
  });

  test("code block styling", async ({ page }) => {
    await page.goto("/synthetic/code-blocks.html");
    await waitForReady(page);

    const codeBlock = page.locator(".highlight").first();
    if (await codeBlock.isVisible()) {
      await expect(codeBlock).toHaveScreenshot("code-block.png");
    }
  });

  test("f-string interpolation styling", async ({ page }, testInfo) => {
    // Skip on mobile — viewport too narrow to meaningfully test f-string styling.
    test.skip(testInfo.project.name === "mobile-chrome", "F-string test only relevant on desktop");

    // synthetic/code-blocks.html contains a section dedicated to f-strings
    // with named .si (String.Interpol) tokens.
    await page.goto("/synthetic/code-blocks.html");
    await waitForReady(page);

    const fstringBlock = page.locator(".highlight:has(.si)").first();
    if (await fstringBlock.isVisible()) {
      await expect(fstringBlock).toHaveScreenshot("fstring-interpolation.png");
    }
  });

  test("math equation rendering", async ({ page }) => {
    await page.goto("/synthetic/math.html");
    await waitForReady(page);
    // Extra settle time beyond waitForReady for MathJax font metrics.
    await page.waitForTimeout(1000);

    const mathParagraph = page.locator("p:has(.MathJax)").first();
    if (await mathParagraph.isVisible()) {
      // MathJax font rendering varies across environments (Ubuntu CI vs
      // macOS, different font stacks, hinting differences). Ratio-based
      // tolerance scales with element size.
      await expect(mathParagraph).toHaveScreenshot("math-equation.png", {
        maxDiffPixelRatio: 0.15,
      });
    }
  });

  // PyData's stylesheet hides the end of a formula that is wider than the page
  test("a long formula in a sentence scrolls", async ({ page }) => {
    await page.goto("/synthetic/math.html");
    await waitForReady(page);
    // Accents wider than their letter, and ones that MathJax's copy for screen
    // readers draws wider than it does
    await page.locator(".qe-page__content").evaluate((content) => {
      for (const formula of ["\\bar t", "\\hat f", "\\tilde d", "\\vec q"]) {
        const sentence = document.createElement("p");
        sentence.innerHTML = `A short <span class="math">\\(${formula}\\)</span>.`;
        content.append(sentence);
      }
      return (window as any).MathJax.typesetPromise();
    });
    await page.waitForTimeout(1000);

    const widths = await page
      .locator(".qe-page__content span.math mjx-container")
      .evaluateAll((formulas) => {
        const read = (formula: Element) => ({
          overflow: getComputedStyle(formula).overflowX,
          hidden: formula.scrollWidth - formula.clientWidth,
        });
        const short = formulas.map(read);
        const math = formulas[0].querySelector<HTMLElement>("mjx-math")!;
        math.style.display = "inline-block";
        math.style.width = "3000px";
        return { short, long: read(formulas[0]) };
      });
    expect(widths.long.overflow).toBe("auto");
    expect(widths.long.hidden).toBeGreaterThan(1000);
    // One that fits has no scroll bar
    expect(widths.short.length).toBeGreaterThan(4);
    for (const { hidden } of widths.short) expect(hidden).toBe(0);
  });

  // `:scale:` gives a picture a width and a height, `:height:` a height
  test("a picture narrower than its size keeps its shape", async ({ page }) => {
    await page.goto("/synthetic/math.html");
    await waitForReady(page);
    const fits = await page.locator(".qe-page__content").evaluate((content) => {
      const src =
        "data:image/svg+xml," +
        encodeURIComponent(
          '<svg xmlns="http://www.w3.org/2000/svg" width="4000" height="1000"/>',
        );
      const sizes = ["width: 4000px; height: 1000px;", "height: 1000px;"];
      const images = sizes.map((style) => {
        const img = document.createElement("img");
        img.setAttribute("style", style);
        img.src = src;
        content.prepend(img);
        return img;
      });
      return Promise.all(
        images.map(async (img) => {
          await img.decode();
          const { width, height } = img.getBoundingClientRect();
          return { fit: getComputedStyle(img).objectFit, shape: width / height };
        }),
      );
    });
    for (const { fit } of fits) expect(fit).toBe("contain");
    const narrow = (page.viewportSize()?.width ?? 0) <= 768;
    if (narrow) expect(fits[0].shape).toBeCloseTo(4, 1);
  });

  // "Lecture (PDF)" on the toolbar prints the page too
  test("prints the lecture without the toolbar", async ({ page }) => {
    await page.goto("/synthetic/typography.html");
    await waitForReady(page);
    await page.locator(".btn__contrast").click();
    await expect(page.locator("body.dark-theme")).toHaveCount(1);
    await page.emulateMedia({ media: "print" });

    await expect(page.locator(".qe-toolbar")).toBeHidden();
    await expect(page.locator(".qe-sidebar")).toBeHidden();
    await expect(page.locator(".qe-page__toc")).toBeHidden();
    const printed = await page.locator(".qe-page__content").evaluate((content) => {
      const box = document.createElement("figure");
      box.innerHTML = `
        <a href="https://example.org/">other site</a>
        <a href="//example.net/">another</a>
        <a href="#note" class="brackets">1</a>
        <a href="http-client.html">this site</a>
        <a href="https://example.org/"><img alt="" width="9" height="9"></a>`;
      content.prepend(box);
      const after = [...box.querySelectorAll("a")].map(
        (a) => getComputedStyle(a, "::after").content,
      );
      const { filter, opacity } = getComputedStyle(box.querySelector("img")!);
      const page = getComputedStyle(content.closest(".qe-page")!);
      return { after, filter, opacity, top: page.paddingTop };
    });
    expect(printed.after[0]).toContain("example.org");
    expect(printed.after[1]).toContain("example.net");
    expect(printed.after.slice(2)).toEqual(['"]"', "none", "none"]);
    expect(printed).toMatchObject({ filter: "none", opacity: "1", top: "0px" });
  });

  // A4 on its side is wide enough for the sidebar to push the page. The
  // announcement bar moves up into the space that the toolbar covers.
  test("prints no space for the toolbar or the sidebar", async ({ page }) => {
    await page.goto("/synthetic/typography.html");
    await waitForReady(page);
    await page.setViewportSize({ width: 1060, height: 740 });
    await page.emulateMedia({ media: "print" });
    const space = await page.locator(".qe-main").evaluate((main) => {
      document.querySelector(".qe-sidebar")!.classList.remove("inactive");
      const bar = document.createElement("div");
      bar.className = "qe-announcement-bar--bar";
      main.querySelector(".qe-page")!.prepend(bar);
      const { paddingLeft, paddingRight } = getComputedStyle(main);
      return [parseFloat(paddingLeft) - parseFloat(paddingRight), getComputedStyle(bar).marginTop];
    });
    expect(space).toEqual([0, "0px"]);
  });

  test("toolbar visibility", async ({ page }) => {
    await page.goto("/intro.html");
    await waitForReady(page);

    const toolbar = page.locator(".qe-toolbar");
    await expect(toolbar).toHaveScreenshot("toolbar.png", {
      maxDiffPixelRatio: 0.03,
    });
  });
});

test.describe("Keyboard", () => {
  const PAGE = "/synthetic/math.html";

  // What has the focus: an element's name, or its text
  const focused = (page: Page) =>
    page.evaluate(() => {
      const element = document.activeElement as HTMLElement;
      return (element.ariaLabel || element.innerText).trim();
    });

  test("starts at a link to the content, then the toolbar", async ({ page }) => {
    await page.goto(PAGE);
    await waitForReady(page);
    const link = page.getByRole("link", { name: "Skip to content" });
    await expect(link).not.toBeInViewport();
    await page.keyboard.press("Tab");
    await expect(link).toBeFocused();
    await expect(link).toBeInViewport();
    await page.keyboard.press("Tab");
    expect(await focused(page)).toBe("Table of Contents");

    await link.focus();
    await page.keyboard.press("Enter");
    await expect(page.locator("main")).toBeFocused();
  });

  test("reaches every item of the toolbar, each with a name", async ({ page }) => {
    await page.goto(PAGE);
    await waitForReady(page);
    const items = page.locator(".qe-toolbar__inner > ul > li:visible");
    expect(await items.count()).toBeGreaterThan(3);
    for (const item of await items.all()) {
      const control = item.locator("button:visible, a:visible").first();
      await control.focus();
      await expect(control).toBeFocused();
      await expect(control).toHaveAccessibleName(/\w/);
    }
  });

  test("switches dark mode, and says whether it's on", async ({ page }) => {
    await page.goto(PAGE);
    await waitForReady(page);
    const button = page.getByRole("button", { name: "Dark mode" });
    await expect(button).toHaveAttribute("aria-pressed", "false");
    await button.press("Enter");
    await expect(page.locator("body.dark-theme")).toHaveCount(1);
    await expect(button).toHaveAttribute("aria-pressed", "true");
  });

  test("opens the contents, goes into them and comes back", async ({ page }) => {
    await page.goto(PAGE);
    await waitForReady(page);
    const button = page.getByRole("button", { name: "Table of Contents" });
    const sidebar = page.locator(".qe-sidebar");
    const link = sidebar.getByRole("link").first();

    // Closed, its links are not stops of the Tab key
    await expect(button).toHaveAttribute("aria-expanded", "false");
    await expect(sidebar).toHaveCSS("visibility", "hidden");

    await button.press("Enter");
    await expect(button).toHaveAttribute("aria-expanded", "true");
    await expect(link).toBeInViewport();
    await page.keyboard.press("Tab");
    await expect(link).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(button).toBeFocused();
    await expect(button).toHaveAttribute("aria-expanded", "false");
    await expect(sidebar).toHaveCSS("visibility", "hidden");

    // Its own button closes it too, in a narrow window as in a wide one. An
    // emulated phone reports a window wider than the one set.
    for (const width of [1000, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      await button.press("Enter");
      await expect(button).toHaveAttribute("aria-expanded", "true");
      await button.press("Enter");
      await expect(button).toHaveAttribute("aria-expanded", "false");
      await expect(sidebar).toHaveCSS("visibility", "hidden");
    }
  });

  test("a click closes the contents in a narrow window", async ({ page }) => {
    await page.goto(PAGE);
    await waitForReady(page);
    const button = page.getByRole("button", { name: "Table of Contents" });
    const { width, height } = page.viewportSize()!;
    const onButton = () => button.click();
    const besideThem = () => page.mouse.click(width - 5, height / 2);
    for (const click of [onButton, besideThem]) {
      await button.click();
      await expect(button).toHaveAttribute("aria-expanded", "true");
      await click();
      await expect(button).toHaveAttribute("aria-expanded", "false");
    }
  });

  test("shows an item's tooltip", async ({ page }) => {
    await page.goto(PAGE);
    await waitForReady(page);
    await page.getByRole("button", { name: "Table of Contents" }).focus();
    await expect(page.getByRole("tooltip")).toHaveText("Table of Contents");
  });

  // The fixtures site has no PDF of the whole book, so the page gets the
  // button and the popup of a site that has one
  test("goes into a popup and comes back", async ({ page }) => {
    await page.route("**" + PAGE, async (route) => {
      const response = await route.fetch();
      const html = (await response.text())
        .replace(
          '<li data-tippy-content="Fullscreen"',
          `<li id="downloadButton"><button type="button" class="qe-toolbar__button">Book PDF</button></li>$&`
        )
        .replace(
          "</body>",
          `<div id="downloadPDFModal" style="display: none"><ul>
            <li><button type="button">Lecture (PDF)</button></li>
            <li><a href="book.pdf">Book (PDF)</a></li></ul></div>$&`
        );
      await route.fulfill({ response, body: html });
    });
    await page.goto(PAGE);
    await waitForReady(page);
    const button = page.getByRole("button", { name: "Book PDF" });
    const first = page.getByRole("button", { name: "Lecture (PDF)" });
    await button.press("Enter");
    await expect(first).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(page.getByRole("link", { name: "Book (PDF)" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(button).toBeFocused();
    await expect(first).toBeHidden();
  });

  // Nor has it a logo, or a cell with warnings
  test("skips the other colour mode's logo and closed code warnings", async ({ page }) => {
    await page.goto(PAGE);
    await waitForReady(page);
    await page.locator("main").evaluate((main) => {
      main.insertAdjacentHTML(
        "afterbegin",
        `<p class="logo"><a href="#light"><img class="logo-img" alt="Light"></a>
          <a href="#dark"><img class="dark-logo-img" alt="Dark"></a></p>
        <div class="stderr-collapsible-wrapper"><div class="stderr-content">
          <button>Copy</button></div></div>`
      );
    });
    const light = page.locator('a[href="#light"]');
    const dark = page.locator('a[href="#dark"]');
    await expect(light).toHaveCSS("display", "inline");
    await expect(dark).toHaveCSS("display", "none");
    await page.locator("body").evaluate((body) => body.classList.add("dark-theme"));
    await expect(light).toHaveCSS("display", "none");
    await expect(dark).toHaveCSS("display", "inline");

    const warnings = page.locator(".stderr-content");
    await expect(warnings).toHaveCSS("visibility", "hidden");
    await warnings.evaluate((element) => element.classList.add("expanded"));
    await expect(warnings).toHaveCSS("visibility", "visible");
  });

  test("the link to the content does not print", async ({ page }) => {
    await page.goto(PAGE);
    await page.emulateMedia({ media: "print" });
    await expect(page.locator(".qe-skip-link")).toBeHidden();
  });

  test("skips the links of the closed list of changes", async ({ page }) => {
    await page.goto(PAGE);
    await waitForReady(page);
    const button = page.locator("#changelog-toggle");
    const changes = page.locator("#changelog-content");
    await expect(changes).toHaveCSS("visibility", "hidden");
    await button.press("Enter");
    await expect(changes).toHaveCSS("visibility", "visible");
  });
});

test.describe("Typography Styling", () => {
  test("bold text styling", async ({ page }) => {
    await page.goto("/synthetic/typography.html");
    await waitForReady(page);

    const paragraph = page.locator(".qe-page__content p:has(strong)").first();
    await expect(paragraph).toHaveScreenshot("bold-text.png");
  });

  test("italic text styling", async ({ page }) => {
    await page.goto("/synthetic/typography.html");
    await waitForReady(page);

    const paragraph = page.locator(".qe-page__content p:has(em)").first();
    await expect(paragraph).toHaveScreenshot("italic-text.png");
  });

  test("bold text in dark mode", async ({ page }) => {
    await page.goto("/synthetic/typography.html");
    await waitForReady(page);

    const contrastBtn = page.locator(".btn__contrast");
    await contrastBtn.click();
    await page.waitForTimeout(300);

    const paragraph = page.locator(".qe-page__content p:has(strong)").first();
    await expect(paragraph).toHaveScreenshot("bold-text-dark.png");
  });

  test("italic text in dark mode", async ({ page }) => {
    await page.goto("/synthetic/typography.html");
    await waitForReady(page);

    const contrastBtn = page.locator(".btn__contrast");
    await contrastBtn.click();
    await page.waitForTimeout(300);

    const paragraph = page.locator(".qe-page__content p:has(em)").first();
    await expect(paragraph).toHaveScreenshot("italic-text-dark.png");
  });
});

test.describe("Definition Lists", () => {
  // The fixtures repo's synthetic/definition-lists.html exists specifically
  // because lecture-python-programming had no <dl> content to test against.
  test("definition list rendering", async ({ page }) => {
    await page.goto("/synthetic/definition-lists.html");
    await waitForReady(page);

    const dl = page.locator("dl").first();
    if (await dl.isVisible()) {
      await expect(dl).toHaveScreenshot("definition-list.png");
    }
  });

  test("glossary rendering", async ({ page }) => {
    await page.goto("/synthetic/definition-lists.html");
    await waitForReady(page);

    const glossary = page.locator(".glossary").first();
    if (await glossary.isVisible()) {
      await expect(glossary).toHaveScreenshot("glossary.png");
    }
  });
});

// The right-hand "On this page" pane, and the toolbar button that opens the
// same list where the pane is not shown (#495).
test.describe("On this page", () => {
  // A long list with subsections, and no math
  const SECTIONS = "/synthetic/toc-deep-nesting.html";
  const NO_SECTIONS = "/intro.html";

  const pane = (page: Page) => page.locator(".qe-page__toc .inner");
  const button = (page: Page) => page.locator(".on-this-page__toggle");
  const menu = (page: Page) => page.locator(".on-this-page__menu");

  async function open(page: Page, path: string, width: number, height = 800) {
    await page.setViewportSize({ width, height });
    await page.goto(path);
    await waitForReady(page);
  }

  async function openSidebar(page: Page) {
    await page.locator(".btn__sidebar").click();
    await expect(page.locator(".qe-sidebar")).not.toHaveClass(/inactive/);
  }

  async function box(locator: Locator) {
    return (await locator.boundingBox())!;
  }

  // The distance from one entry of the menu to the next
  async function rowHeight(page: Page) {
    const links = menu(page).locator("a:visible");
    return (await box(links.nth(1))).y - (await box(links.nth(0))).y;
  }

  // The fixtures site has no notebooks, repository or translations, so its
  // toolbar is shorter than a lecture site's: add the icons it lacks.
  async function fillToolbar(page: Page) {
    await page.evaluate(() => {
      const links = document.querySelector(".qe-toolbar__links")!;
      const icon = links.querySelector("li:last-child svg")!;
      for (const name of [
        "btn__download-notebook",
        "settings-button",
        "btn__view-source",
        "btn__language",
      ]) {
        const item = document.createElement("li");
        item.className = name;
        item.append(icon.cloneNode(true));
        links.append(item);
      }
    });
  }

  // What is wrong with the toolbar's row, if anything: an item outside the
  // window, off the row's middle, or over the one before it.
  function rowFaults(page: Page) {
    return page.evaluate(() => {
      const middle = 25;
      const items = Array.from(
        document.querySelectorAll(".qe-toolbar__inner > ul > li")
      )
        .map((li) => ({ name: li.className, box: li.getBoundingClientRect() }))
        .filter(({ box }) => box.width > 0)
        .sort((a, b) => a.box.left - b.box.left);
      return items.flatMap(({ name, box }, i) => {
        const faults = [];
        if (box.left < 0 || box.right > window.innerWidth) {
          faults.push(`${name || i} is outside the window`);
        }
        if (Math.abs((box.top + box.bottom) / 2 - middle) > 2) {
          faults.push(`${name || i} is off the row`);
        }
        if (i > 0 && box.left < items[i - 1].box.right - 0.5) {
          faults.push(`${name || i} is over ${items[i - 1].name || i - 1}`);
        }
        return faults;
      });
    });
  }

  test.describe("at every width", () => {
    test.beforeEach(({}, testInfo) => {
      test.skip(
        testInfo.project.name === "mobile-chrome",
        "sets its own window widths"
      );
    });

    test("shows either the pane or the button", async ({ page }) => {
      const expectPane = async (shown: boolean) => {
        await expect(pane(page)).toBeVisible({ visible: shown });
        await expect(button(page)).toBeVisible({ visible: !shown });
      };

      await open(page, SECTIONS, 1600);
      for (const width of [1600, 1500, 1499, 1440, 1351, 1350, 768, 360]) {
        await page.setViewportSize({ width, height: 800 });
        await expectPane(width > 1350);
      }

      // An open sidebar pushes the page right, so the pane needs more
      await page.setViewportSize({ width: 1600, height: 800 });
      await openSidebar(page);
      for (const width of [1600, 1500, 1499, 1440, 1366, 1351, 1350]) {
        await page.setViewportSize({ width, height: 800 });
        await expectPane(width >= 1500);
      }
    });

    test("shows no button on a page without sections", async ({ page }) => {
      await open(page, NO_SECTIONS, 1100);
      await expect(button(page)).toHaveCount(0);
    });

    test("keeps the pane whole beside the page", async ({ page }) => {
      await open(page, SECTIONS, 1440);
      const content = page.locator(".qe-page");
      // [window, the page's right edge, the pane's left edge]
      for (const [width, pageEnd, paneStart] of [
        [1351, 1125.5, 1142],
        [1366, 1133, 1157],
        [1440, 1170, 1224],
      ]) {
        await page.setViewportSize({ width, height: 800 });
        await expect
          .poll(async () => {
            const { x, width } = await box(content);
            return x + width;
          })
          .toBeCloseTo(pageEnd, 0);
        const { x, width: paneWidth } = await box(pane(page));
        expect(x).toBeCloseTo(paneStart, 0);
        expect(paneWidth).toBe(200);
        expect(x + paneWidth).toBeLessThanOrEqual(width);
      }
    });

    test("has no room for the pane beside an open sidebar", async ({ page }) => {
      await open(page, SECTIONS, 1440);
      await openSidebar(page);
      for (const [width, pageEnd] of [
        [1366, 1283],
        [1440, 1320],
      ]) {
        await page.setViewportSize({ width, height: 800 });
        await expect
          .poll(async () => {
            const { x, width } = await box(page.locator(".qe-page"));
            return x + width;
          })
          .toBeCloseTo(pageEnd, 0);
        expect(pageEnd + 200).toBeGreaterThan(width);
        await expect(pane(page)).toBeHidden();
        await expect(button(page)).toBeVisible();
      }
    });

    test("keeps the toolbar to one row", async ({ page }) => {
      const widths = [
        1350, 1200, 1199, 1100, 992, 991, 880, 879, 769, 768, 740, 739, 577, 576,
        401, 400, 390, 360,
      ];
      const label = page.locator(".on-this-page__label");
      await open(page, SECTIONS, 1350);
      await fillToolbar(page);

      for (const width of widths) {
        await page.setViewportSize({ width, height: 800 });
        await expect
          .poll(() => rowFaults(page), { message: `${width}px` })
          .toEqual([]);
        await expect(label).toBeVisible({ visible: width >= 740 });
      }

      // With the search field open; phones have no search button
      await page.setViewportSize({ width: 1350, height: 800 });
      await page.locator("#search-icon").click();
      const field = page.locator("#search-input");
      await field.fill("inflation");
      for (const width of widths.filter((w) => w > 576)) {
        await page.setViewportSize({ width, height: 800 });
        await expect
          .poll(() => rowFaults(page), { message: `${width}px, searching` })
          .toEqual([]);
        await expect(label).toBeVisible({ visible: width >= 1200 });
        await expect
          .poll(async () => (await box(field)).width)
          .toBeGreaterThan(120);
      }
    });

    test("marks the current section in the pane", async ({ page }) => {
      await open(page, SECTIONS, 1440);
      const current = pane(page).locator("[aria-current]");
      for (const [id, name] of [
        ["section-a4", "Section A4"],
        ["section-a20", "Section A20"],
      ]) {
        await page.locator(`#${id}`).evaluate((el) =>
          window.scrollTo({
            top: el.getBoundingClientRect().top + window.scrollY - 90,
            behavior: "instant",
          })
        );
        await expect(current).toHaveText(name);
        await expect(current).toBeVisible();
        await expect(current).toHaveClass(/active/);
      }
    });

    test("goes to a section and closes", async ({ page }) => {
      await open(page, SECTIONS, 1100);
      await expect(button(page)).toHaveAttribute("aria-expanded", "false");
      await expect(menu(page)).toBeHidden();

      await button(page).click();
      await expect(button(page)).toHaveAttribute("aria-expanded", "true");
      await menu(page).getByRole("link", { name: "Section A4", exact: true }).click();
      await expect(menu(page)).toBeHidden();
      await expect(button(page)).toHaveAttribute("aria-expanded", "false");
      await expect(page).toHaveURL(/#section-a4$/);

      // Clear of the toolbar, and near the top of the window
      const heading = page.locator("#section-a4 > h2");
      await expect
        .poll(async () => {
          const { y } = await box(heading);
          return y >= 51 && y < 150;
        })
        .toBe(true);

      // Its entry is the current one, with its subsections and no others
      await button(page).click();
      const links = menu(page).getByRole("link");
      await expect(menu(page).locator("[aria-current]")).toHaveText("Section A4");
      await expect(links.filter({ hasText: /^Subsection/ })).toHaveText([
        "Subsection A4.1",
        "Subsection A4.2",
      ]);
    });

    test("opens with the current section in view", async ({ page }) => {
      await open(page, `${SECTIONS}#section-a30`, 1100, 500);
      await button(page).click();
      const current = menu(page).locator("[aria-current]");
      await expect(current).toHaveText("Section A30");
      expect(await menu(page).evaluate((el) => el.scrollTop)).toBeGreaterThan(0);
      const panel = await box(menu(page));
      const entry = await box(current);
      expect(entry.y).toBeGreaterThanOrEqual(panel.y);
      expect(entry.y + entry.height).toBeLessThanOrEqual(panel.y + panel.height);
    });

    test("closes when the focus moves out of it", async ({ page }) => {
      await open(page, SECTIONS, 1100);

      // Back from the button, to the logo
      await button(page).click();
      await expect(menu(page)).toBeVisible();
      await page.keyboard.press("Shift+Tab");
      await expect(menu(page)).toBeHidden();
      await expect(button(page)).toHaveAttribute("aria-expanded", "false");

      // On from the last entry. Nothing after it takes the focus here, so the
      // first Tab leaves the page and the second comes back in at the top.
      await button(page).click();
      await menu(page).locator("a:visible").last().focus();
      await expect(menu(page)).toBeVisible();
      await page.keyboard.press("Tab");
      await page.keyboard.press("Tab");
      await expect(menu(page)).toBeHidden();
    });

    test("closes on Escape, on a click elsewhere and when the pane is back", async ({
      page,
    }) => {
      await open(page, SECTIONS, 1100);

      await button(page).click();
      await page.keyboard.press("Tab");
      await expect(menu(page).getByRole("link").first()).toBeFocused();
      await page.keyboard.press("Escape");
      await expect(menu(page)).toBeHidden();
      await expect(button(page)).toBeFocused();

      await button(page).click();
      await expect(menu(page)).toBeVisible();
      await page.mouse.click(900, 600);
      await expect(menu(page)).toBeHidden();

      // Another toolbar button, whose clicks don't bubble
      await button(page).click();
      await expect(menu(page)).toBeVisible();
      await page.locator(".btn__contrast").click();
      await expect(menu(page)).toBeHidden();

      await button(page).click();
      await expect(menu(page)).toBeVisible();
      await page.setViewportSize({ width: 1400, height: 800 });
      await expect(button(page)).toBeHidden();
      // Narrowing before the page has seen this width would skip it
      await expect(button(page)).toHaveAttribute("aria-expanded", "false");
      await page.setViewportSize({ width: 1100, height: 800 });
      await expect(button(page)).toBeVisible();
      await expect(menu(page)).toBeHidden();
    });

    test("fits the menu in the window", async ({ page }) => {
      await open(page, SECTIONS, 1100, 500);
      await button(page).click();
      const start = (await box(button(page))).x;
      const panel = await box(menu(page));
      expect(panel.x).toBeCloseTo(start, 0);
      expect(panel.width).toBe(380);
      expect(await rowHeight(page)).toBe(34);
      expect(panel.y).toBeGreaterThan(51);
      expect(panel.y + panel.height).toBeLessThanOrEqual(500);
      expect(
        await menu(page).evaluate((el) => el.scrollHeight > el.clientHeight)
      ).toBe(true);

      // From the narrowest icon-only width with the menu at the button
      await page.setViewportSize({ width: 577, height: 500 });
      await expect
        .poll(async () => {
          const { x, width } = await box(menu(page));
          return x + width;
        })
        .toBeLessThanOrEqual(577);
    });

    test("follows the toolbar's font size buttons", async ({ page }) => {
      await open(page, SECTIONS, 1100);
      const entry = menu(page).locator("a").first();
      const label = page.locator(".on-this-page__label");
      await expect(entry).toHaveCSS("font-size", "16px");
      await page.locator(".btn__plus").click();
      await expect(entry).toHaveCSS("font-size", "19.2px");
      await expect(label).toHaveCSS("font-size", "16px");
      await page.locator(".btn__minus").click();
      await expect(entry).toHaveCSS("font-size", "16px");
      await page.locator(".btn__minus").click();
      await expect(entry).toHaveCSS("font-size", "14.4px");
      await expect(label).toHaveCSS("font-size", "16px");
    });

    test("mirrors in RTL", async ({ page }) => {
      await open(page, SECTIONS, 1100);
      await page.evaluate(() => (document.body.dir = "rtl"));
      await button(page).click();
      const toggle = await box(button(page));
      const panel = await box(menu(page));
      expect(panel.x + panel.width).toBeCloseTo(toggle.x + toggle.width, 0);
      expect(panel.x).toBeGreaterThanOrEqual(0);
    });

    test("names itself in a tooltip where it has no label", async ({ page }) => {
      await open(page, SECTIONS, 700);
      await expect(button(page)).toHaveAccessibleName("On this page");
      const tooltip = page.getByRole("tooltip");
      await button(page).hover();
      await expect(tooltip).toHaveText("On this page");

      await page.mouse.move(600, 600);
      await expect(tooltip).toHaveCount(0);
      await page.setViewportSize({ width: 1100, height: 800 });
      await button(page).hover();
      await page.waitForTimeout(300);
      await expect(tooltip).toHaveCount(0);
    });

    test("is not printed", async ({ page }) => {
      await open(page, SECTIONS, 1100);
      await button(page).click();
      await page.emulateMedia({ media: "print" });
      await expect(button(page)).toBeHidden();
      await expect(menu(page)).toBeHidden();
    });

    test.describe("without JavaScript", () => {
      test.use({ javaScriptEnabled: false });

      test("shows no button", async ({ page }) => {
        await page.setViewportSize({ width: 1100, height: 800 });
        await page.goto(SECTIONS);
        await expect(page.locator(".qe-toolbar")).toBeVisible();
        await expect(button(page)).toBeHidden();
      });
    });
  });

  test("takes the place of Download Notebook on phones", async ({ page }, testInfo) => {
    test.skip(testInfo.project.name !== "mobile-chrome", "phones only");
    const notebook = page.locator(".btn__download-notebook");

    await page.goto(SECTIONS);
    await waitForReady(page);
    await fillToolbar(page);
    await expect(button(page)).toBeVisible();
    await expect(notebook).toBeHidden();

    // Full width less 12px a side, with rows to suit a finger
    await button(page).click();
    const { width } = page.viewportSize()!;
    const panel = await box(menu(page));
    expect(panel.x).toBe(12);
    expect(panel.width).toBe(width - 24);
    expect(await rowHeight(page)).toBe(44);

    await page.goto(NO_SECTIONS);
    await waitForReady(page);
    await fillToolbar(page);
    await expect(notebook).toBeVisible();
  });

  for (const theme of ["light", "dark"]) {
    test(`menu - ${theme}`, async ({ page }) => {
      await page.goto(`${SECTIONS}#section-a4`);
      await waitForReady(page);
      if (theme === "dark") {
        await page.locator(".btn__contrast").click();
        await page.waitForTimeout(300);
      }
      await button(page).click();
      await expect(menu(page).locator("[aria-current]")).toHaveText("Section A4");
      await expect(page).toHaveScreenshot(`on-this-page-${theme}.png`);
    });
  }
});
