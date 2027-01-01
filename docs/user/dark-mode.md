# Dark Mode

The theme includes a built-in dark mode that users can toggle via the sun/moon
icon in the toolbar.

```{contents}
:local:
:depth: 2
```

## How It Works

- **Toggle**: Users click the contrast button (sun icon) in the toolbar
- **Persistence**: The preference is saved in `localStorage` and applied on subsequent visits
- **No flash**: Dark mode is applied before the page renders (no FOUC)

## Color Palette

The dark mode uses a modern navy-charcoal palette designed for readability:

| Role | Color | Usage |
|------|-------|-------|
| Background | `#1a1a2e` | Page background |
| Surface | `#252540` | Sidebar, cards, admonitions |
| Surface Alt | `#2d2d4a` | Tooltips, hover states |
| Text | `#d4d4e4` | Primary body text |
| Muted Text | `#9898b0` | Secondary text, TOC links |
| Links | `#6cb6ff` | Hyperlinks |
| Link Hover | `#91cdff` | Hovered links |
| Link Visited | `#a08fff` | Previously visited links |
| Borders | `#3a3a5c` | Dividers, input borders |
| Code Background | `#1e1e32` | Code blocks, inputs |

## Syntax Highlighting

Code blocks use a VS Code Dark+ inspired palette:

| Token | Color | Example |
|-------|-------|---------|
| Keywords | `#c586c0` (purple) | `import`, `def`, `return` |
| Strings | `#ce9178` (warm orange) | `"hello"`, `'world'` |
| Numbers | `#b5cea8` (light green) | `42`, `3.14` |
| Functions | `#dcdcaa` (yellow) | `print()`, `len()` |
| Builtins/Classes | `#4ec9b0` (teal) | `list`, `dict`, `int` |
| Comments | `#7c8a9e` (muted blue-gray) | `# comment` |
| Variables | `#9cdcfe` (light blue) | `x`, `result` |
| Operators | `#d4d4e4` (text color) | `=`, `+`, `:` |

If you use a custom Pygments style (via `qetheme_code_style: False`), the dark
mode syntax colors are not applied and your Pygments configuration takes precedence.

## Admonitions

Admonitions automatically adapt with type-specific accent colors:

| Admonition Type | Accent Color |
|----------------|-------------|
| Note, See Also | Blue (`#6cb6ff`) |
| Warning, Caution, Attention | Amber (`#d4a017`) |
| Danger, Error | Red (`#e06060`) |
| Tip, Hint | Green (`#50b880`) |
| Important | Blue (`#6cb6ff`) |

## Image Handling

Every figure in a page's content has a white background in dark mode, with
slightly rounded corners. That includes plots from code cells. Most figures are
drawn for a white page, and black lines or text on a transparent background
can't be read on a dark one. The theme's own images, such as the logo and the
licence badge, don't get the background, and light mode is not affected.

At the moment images are also dimmed. All of them are a little darker than in
light mode, and figures and plots are shown at 88% opacity as well, until the
reader hovers over them. Colours are never inverted, because heat maps and
shading would read backwards.

For projects with a dedicated dark mode logo, see the
[dark logo configuration](configuration.md).
When no dark logo is provided, the theme applies an inversion filter to the
site logo.

### Advice for authors

Most figures need nothing from you, plots from code cells included.

Add the class `dark-light` only when you have looked at the figure in both
modes and can read it in each. The class removes the white background and some
of the dimming, so the figure sits directly on the page. Two things make that
work: a transparent background, **and** mid-tone lines, text and colours.
Transparency alone isn't enough: a transparent figure with black lines is the
one that needs the white background.

Small labels are the limit. Small text needs a contrast of 4.5:1, and no one
colour has that on both pages: the grey `#808080` is about 4:1 on each. That is
enough for lines and for labels that show at 18 points or more. A wide figure
is scaled down to fit the page, and its labels with it. Keep the class for
figures with labels that large, and leave a figure with smaller ones on white.

Give an image the class with the `:class:` option:

````md
```{image} images/supply-demand.svg
:alt: Supply and demand curves
:class: dark-light
```
````

A figure takes the same option:

````md
```{figure} images/supply-demand.svg
:alt: Supply and demand curves
:class: dark-light

Supply and demand
```
````

For a code cell's plot, put the class in the cell's `mystnb` settings:

````md
```{code-cell} ipython3
---
mystnb:
  image:
    classes: dark-light
---
grey = "#808080"
fig, ax = plt.subplots(facecolor="none")
ax.set_facecolor("none")
ax.plot([0, 1, 4, 9])
ax.tick_params(colors=grey, labelsize=18)
ax.spines[:].set_color(grey)
plt.show()
```
````

A diagram is best as one SVG in the page's colours. Draw its lines and text in
`currentColor`, and put the SVG itself in the page:

````md
```{raw} html
:file: images/diagram.svg
```
````

It then follows the reader's mode, with no white background. There is no `:alt:`
option here, so describe the diagram in the file: put `role="img"` on the `<svg>`
element and a `<title>` first inside it. An SVG shown with
`{image}` or `{figure}` can't take the page's colours. The `{raw}` form shows on
the website only, so use an ordinary figure if the page is also published as a
PDF or a notebook.

Don't draw a second plot for dark mode in a code cell.

Don't use separate light and dark files for a figure yet. Both would show in
downloaded notebooks and PDFs, and translators would have twice as many images
to keep in step.

## Customizing Dark Mode Colors

Override CSS custom properties in a stylesheet in your `_static/` directory:

```css
/* _static/custom_dark.css */
body.dark-theme {
  --qe-dark-link: #58a6ff;
  --qe-dark-bg: #1e1e2e;
}
```

### Available custom properties

| Variable | Default | Description |
|----------|---------|-------------|
| `--qe-dark-bg` | `#1a1a2e` | Page background |
| `--qe-dark-surface` | `#252540` | Cards, sidebars, elevated surfaces |
| `--qe-dark-surface-alt` | `#2d2d4a` | Toolbar, inputs, alternate surfaces |
| `--qe-dark-border` | `#3a3a5c` | Borders |
| `--qe-dark-text` | `#d4d4e4` | Primary body text |
| `--qe-dark-text-muted` | `#9898b0` | Secondary/muted text |
| `--qe-dark-heading` | `#e8e8f0` | Heading text (h2–h5) |
| `--qe-dark-heading-top` | `#f0f0f8` | Top-level heading (h1) |
| `--qe-dark-text-light` | `#b8b8d0` | Light text (sidebar nav) |
| `--qe-dark-link` | `#6cb6ff` | Link color |
| `--qe-dark-link-hover` | `#91cdff` | Link hover color |
| `--qe-dark-link-visited` | `#a08fff` | Visited link color |
| `--qe-dark-code-bg` | `#1e1e32` | Code block background |
| `--qe-dark-inline-code` | `#e0b0ff` | Inline code text color |
| `--qe-dark-accent` | `#0072bc` | Primary accent (buttons) |
| `--qe-dark-accent-dark` | `#005a96` | Accent hover state |
| `--qe-dark-figure-bg` | `#ffffff` | Background behind figures |

```{note}
Dark mode works with all other theme features including the sticky TOC,
text color schemes (Seoul256, Gruvbox), and git-based metadata.
```
