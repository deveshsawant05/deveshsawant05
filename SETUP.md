# Build and preview the profile

This repository builds the GitHub profile README for [deveshsawant05](https://github.com/deveshsawant05). The portfolio link opens [deveshsawant05.tech](https://www.deveshsawant05.tech/). GitHub renders the README directly from the profile repository.

From the repository root, install the renderer dependency and rebuild with Python 3.12 or newer.

```sh
python -m pip install -r requirements.txt
python -m scripts.build
```

The build writes `README.md` and `assets/generated/`. It reads the checked-in assets and activity snapshot, so it can run offline after installation. To check whether the generated files match their inputs, run `python -m scripts.build --check`.

## Local browser preview

```sh
python -m http.server 8000 --bind 127.0.0.1
```

Open [the local preview](http://127.0.0.1:8000/dev/). It displays the generated README in a GitHub-style frame. Choose **Light** or **Dark**, select **Auto**, **Desktop**, or **Mobile** for width, turn **Motion** off for a still view, or use **Inspect** to isolate a component. For an exact viewport, choose **Auto** and resize the browser. Rebuild and reload after editing the source.

To repeat browser verification, use Node.js 22 or newer and a local Chromium executable.

```sh
node dev/visual_test.mjs --browser <chromium-executable>
```

The script captures both themes at 1280, 1440, 846, 390, and 430 px and checks that every image decodes. Pass `--primary-output docs/screenshots` to save the four primary shots, or `--github` to also check GitHub's sanitized Markdown and native image selection. [Desktop light](docs/screenshots/desktop-light.png) · [Desktop dark](docs/screenshots/desktop-dark.png) · [Mobile light](docs/screenshots/mobile-light.png) · [Mobile dark](docs/screenshots/mobile-dark.png)

## Update the content

- Edit [profile.json](profile.json) for profile copy, project links, named technologies, and contact links.
- Edit [tokens.json](tokens.json) for type, color, spacing, motion, and viewport settings.
- To update a project thumbnail, capture its actual public site, save the WebP under `assets/screenshots/`, and point the project's `screenshot` field at the file stem. The current screenshots were captured at 1440 × 1000. Rebuild after replacing an image.
- Run `python -m scripts.fetch` to update [the activity snapshot](data/activity.json) from GitHub's public calendar, then rebuild. Fetch failures preserve the last valid snapshot. With no valid snapshot, the profile shows an unavailable state.
- The **Previous GitHub activity** dropdown uses [the archive of completed calendar years](data/history.json). Routine refreshes add newly completed years. Run `python -m scripts.fetch --history` to refresh all archived years, then rebuild.

## Put the README on GitHub

Commit the source, static assets, generated SVGs, and root `README.md` to the default branch of [deveshsawant05/deveshsawant05](https://github.com/deveshsawant05/deveshsawant05). GitHub displays a nonempty root README on the profile when the matching repository is public. [GitHub profile README requirements](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme)

The **Refresh profile activity** workflow runs daily and supports manual runs from the repository's **Actions** tab. It uses GitHub's built-in token to commit changed generated files and preserves the checked-in screenshots.

## Design decisions

The design combines a dotted developer notebook with an indie studio's editorial typography and a small clay-style workstation. The opening cards pair a periwinkle hero, a plum terminal, and an apricot map with deeper variants for dark mode. Project windows and a single grouped tech stack follow.

Bricolage Grotesque gives the portfolio and supporting copy a shared voice, with DM Mono for terminal text and captions. The renderer measures advance widths with FontTools, then draws glyph outlines into the SVGs. This keeps wrapping and type consistent when GitHub displays each SVG as an image.

Components are separate SVGs with dedicated 840 px desktop and 368 px mobile compositions. Native links wrap individual project and contact images. Picture sources select theme and width where supported, and the image fallback scales with the README column. Alt text and native text equivalents carry the content outside the artwork. The CRT scanline, terminal cursor, paper plane, and sparkles animate with SVG CSS in supporting browsers and use a still frame when reduced motion is requested.
