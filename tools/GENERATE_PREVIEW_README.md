# Preview Image Generator

`tools/generate_preview.py` makes the small preview image a resource card shows. Each preview is a JPEG in `img/previews/`, one per card URL, and `preview-mapping.json` records which file belongs to which URL.

## What a contributor has to do

Nothing. Add the card and open the pull request. The pull request does not need a preview image or a change to `preview-mapping.json`. `submit_resource.py` and `submit_ctf.py` offer to generate one on your machine; that step is optional.

Previews are made after merge. [`site-update-deploy.yml`](../.github/workflows/site-update-deploy.yml), the housekeeping workflow (it refreshes generated files and commits them to `main`), runs on a push to `main` that touches a file its `paths:` filter lists (pages, images, the shared CSS and JavaScript, and a few others), and on manual dispatch. It does not run on a pull request and it does not commit to a pull request branch. Unless the pull request carried the image, a new card's image is missing from the live site until the housekeeping commit has been deployed.

## What housekeeping runs

The preview steps run in this order, in two jobs. The first, `capture-previews`, loads pages that strangers control, so it holds no secret and cannot push:

1. `python3 tools/generate_preview.py --check` lists the card URLs that have no preview.
2. `python3 tools/generate_preview.py --batch-auto` captures them, if the list is not empty. `--self-test` runs first in the same step, and if a planted case fails the step stops before any page is loaded.
3. `jpegoptim` recompresses the JPEGs this run created or changed.
4. `python3 tools/generate_webp.py img/previews` gives each preview a `.webp` sibling.

The second, `commit-housekeeping`, holds the key that pushes to `main`. It decodes no image and needs neither Pillow nor Playwright:

5. `python3 tools/generate_preview.py --take DIR` copies in what the first job captured. It works out from its own copy of the pages which cards have no preview and what each file is called, reads those names and no others, refuses a file that is not a small JPEG or WebP, and writes `preview-mapping.json` itself. `--self-test-take` runs first in the same step.
6. `python3 tools/generate_preview.py --fix-html` points each card's image at the file the mapping names, and adds the image to a card that has a preview and no `<img>`.
7. `python3 tools/wrap_img_webp.py` wraps each card image that has a `.webp` sibling in `<picture>`.
8. The images, the mapping and any rewritten card pages are committed to `main`.

That commit carries a CI-skip marker, so it does not start a deploy. When it has been pushed, the workflow's `redeploy-for-previews` job dispatches `deploy.yml`, and that deploy publishes the new images.

## Which pages it reads

`card_pages()` in the script is the list:

- every `resources-<category>.html` page at the repo root. They are found by glob, so a new category page needs no edit. `resources.html` is a generated hub with no cards and is not read.
- `ctfs.html`, `threat-research.html`, `conferences.html` and `cloud-security-reading-list.html`.

No preview is generated for a card on a page that `card_pages()` does not return. To add one, add it to that function and to the `git add` line in the workflow's "Commit and push preview images" step, which names the same pages.

On those pages the script takes a card's URL from either of two layouts:

- an `<a href="..." class="card-link">` that wraps the whole card;
- the reading-list layout, a `<div class="resource-card">` whose `<h3>` holds the `<a href="...">`.

Only `http://` and `https://` URLs count. A URL is skipped when:

- it is in `PREVIEW_IGNORE_URLS`, the list of pages that block headless browsers or render blank;
- it is a members-only invite link, matched by the patterns in `tools/check_private_invites.py`;
- it already has a good preview.

A good preview means three things: the URL has an entry in `preview-mapping.json`, the file it names exists, and the file is not a placeholder. A placeholder is flagged by a marker file, `img/previews/.placeholders/<image name>.placeholder`, so the next run tries that URL again.

## How a preview is captured

The script tries three capture methods in order and keeps the first result that Pillow (the Python imaging library) can open. If all three fail, it writes a placeholder:

1. **The page's own social card.** It reads `og:image` or `twitter:image` from the page's HTML and downloads that image. The image must be a raster image of at least 4,000 bytes. An SVG is rejected because Pillow cannot open it.
2. **A Playwright screenshot.** Headless Chromium loads the page in a 1280x720 viewport, common cookie banners are hidden, and the visible area is captured.
3. **The thum.io screenshot API.** The card URL is sent to `image.thum.io`. A reply that is not a JPEG is rejected.
4. **A placeholder** that reads "Preview Not Available", with the marker file described above.

If every capture method fails and a real preview from an earlier run is already on disk, that file is kept and no placeholder replaces it.

A captured image is scaled to fit inside 400x300 pixels with its aspect ratio kept, then saved as a JPEG at quality 85. Every method needs Pillow, the placeholder included. Without Pillow the script generates nothing.

## What a capture is allowed to touch

The URL comes from a resource card, and a card can arrive in a pull request or
in the weekly automated update, so the page behind it is not trusted. The
generator runs in CI, so it limits what such a page can make it do:

- **Public web addresses only.** The card URL, the `og:image` the page names
  and every redirect hop must be `http` or `https` on a public host.
  `file:`, `ftp:` and other schemes are refused, and so are loopback, private,
  link-local and reserved addresses in any spelling (`127.1`, `2130706433`,
  `0x7f.1`, IPv4 inside IPv6), single-label names, and private-use suffixes
  such as `.localhost`, `.local`, `.internal` and `.test`. A refused URL is
  never requested and never sent to the screenshot API.
- **The same rule inside the browser.** The Playwright context routes every
  request through that check and aborts the ones that fail it. It takes no
  downloads and blocks service workers. Playwright does not route redirect
  hops, so a redirect to a non-public address is sent before anything can
  stop it; the capture is then discarded instead of saved, so nothing that
  answered there ends up in a preview image.
- **Bounded, known image formats.** A downloaded image is read up to 8 MB and
  opened only as JPEG, PNG, WebP, GIF or AVIF. Anything else falls through to
  the next capture method.

Limits to know about: names are judged by spelling and are not resolved, so a
public-looking name that answers with a private address gets through; a
redirect inside the browser is detected, not prevented; and a page's
WebSockets do not pass through the browser's request routing. Treat the check
as a narrowing, not as a reason to run captures beside credentials.

Because the route check runs on Playwright's event loop, code that waits
inside a capture must use `page.wait_for_timeout()`. A `time.sleep()` holds
every request the page makes until the sleep ends.

Two self-tests cover this, and a third covers what `--take` accepts:

```bash
# Planted addresses, redirects, image tags and image formats. No network, no browser.
python3 tools/generate_preview.py --self-test

# Only the cases for --take, which are part of --self-test. Needs no Pillow; Lint runs it.
python3 tools/generate_preview.py --self-test-take

# Starts Chromium and a server on 127.0.0.1 and runs real captures against it:
# a page's requests to local addresses must not arrive, a capture that a
# redirect led to a local address must be discarded, and an ordinary page must
# still be captured. Needs Playwright; touches loopback only.
python3 tools/generate_preview.py --self-test-browser
```

The housekeeping workflow runs the first and the last before it captures a
preview. All exit 1 when a case fails or when what they need (Pillow, Playwright) is
missing, so a run that tested nothing is not read as a pass.

## How the filename is derived

`generate_filename_from_url()` builds the name of a new preview from the card URL:

1. Take the host and remove `www.`.
2. Take the path, drop the slashes at each end, and replace every remaining `/` with `-`.
3. Join host and path with `-`. A URL with no path uses the host alone.
4. Lowercase the result.
5. Replace every character that is not a letter, a digit, `-` or `_` with `-`. The dots in the host become hyphens.
6. Cut the result to 100 characters and add `.jpg`.

So `https://github.com/prowler-cloud/prowler` becomes `github-com-prowler-cloud-prowler.jpg`.

The query string and the fragment are not part of the name, so two URLs that differ only there share one filename.

`submit_resource.py` and `submit_ctf.py` each carry a copy of this rule, so the card they write names the file the generator will create. A change to the rule has to be made in all three.

Some existing previews have names from other schemes. That is fine: the mapping decides which file a card uses, not the rule.

## preview-mapping.json

A JSON object at the repo root. Each key is a card URL, written exactly as it appears in the card's `href`. Each value is the image path, `img/previews/<file>.jpg`. The script adds or replaces one entry for each preview it generates and keeps the keys sorted.

Three things read it:

- the script, to decide whether a URL already has a preview;
- `--fix-html`, to correct image paths in the card pages and to add the image to a card that has none;
- `main.js` in the browser, to add a preview image to a card whose title is its link and that has none in its markup.

The lookup is an exact string match. If a card's URL changes, even by a trailing slash, its old entry no longer matches and the next run captures a new preview. To keep the existing image, change the key in the mapping to the new URL in the same commit.

## Command line

| Command | What it does | Exit code |
|---|---|---|
| `python3 tools/generate_preview.py <url> [filename]` | Captures one URL and replaces any preview it already has. `filename` overrides the derived name, and `.jpg` is added if it is missing. | 0 when an image was written (a placeholder counts), 1 otherwise |
| `python3 tools/generate_preview.py --check` | Lists the card URLs that have no good preview. Writes nothing. | 0 in both cases. The workflow reads the report text. |
| `python3 tools/generate_preview.py --batch-auto` | Captures every URL that `--check` lists, with a one-second pause between URLs. | 0 |
| `python3 tools/generate_preview.py --fix-html` | Makes the card images on the card pages follow the mapping: corrects a path and adds a missing `<img>` (see below). | 0 |
| `python3 tools/generate_preview.py --take DIR` | Copies in the previews another job captured, after checking them, and records each in the mapping. No network, no Pillow. | 0, 1 when a file is refused (nothing is taken), 2 without a folder |
| `python3 tools/generate_preview.py --self-test-take` | Runs the planted cases for `--take`. No Pillow. | 0, or 1 when a case fails |
| `python3 tools/generate_preview.py --self-test` | Runs the planted cases for the address check, redirects, image tags, image formats, `--fix-html` and `--take`. No network, no browser. | 0, or 1 when a case fails |
| `python3 tools/generate_preview.py --self-test-browser` | Runs real captures against a server on 127.0.0.1 (see above). Needs Playwright. | 0, or 1 when a case fails or Playwright is missing |
| `python3 tools/generate_preview.py --help` | Prints the usage text. | 0 |
| `python3 tools/generate_preview.py` | Prints the usage text. | 1 |

The script reads its first argument directly. A first argument that starts with a dash and is not one of these flags is an error (exit code 2); anything else is treated as a URL to capture.

### `--fix-html`

A card can be written with any filename in its `<img src>`, or with no `<img>` at all, and the generator derives its own filename. `--fix-html` makes the pages follow the mapping, so a filename typed by hand does not have to be right and a card added by hand needs no image tag.

For each card on the card pages whose URL is in the mapping, it:

- rewrites the `<img src>` to the mapped path, if the `src` is a preview image (it contains `img/previews/`) and differs;
- points the `<source srcset>` of the surrounding `<picture>` at the `.webp` sibling of the mapped path, if that file exists;
- removes the `<picture>` wrapper and leaves the bare `<img>`, if no `.webp` sibling exists. A browser that supports WebP does not fall back to the `<img>` when the `srcset` file is missing, so a wrapper with no file behind it would be a broken image. This is why housekeeping generates the WebP files before it runs `--fix-html`;
- adds `<img class="resource-preview">` as the first thing in the card, if the card has no image. The `alt` text is the card's title followed by "preview".

It adds an image only to a card whose link wraps the whole card (`class="card-link"`), and only when the mapped file is under `img/previews/`, exists and is not a placeholder. It leaves alone a card that carries `data-no-preview`, a card with no title, and a card whose title is its link, which `main.js` fills in the browser. The new `<img>` is bare: `tools/wrap_img_webp.py`, the next housekeeping step, wraps it in `<picture>`.

A card whose URL is not in the mapping is left alone.

## Running it locally

You need:

- [Python version and how tools are run](README.md#running-the-tools)
- Pillow, for every capture method
- Playwright and its Chromium build, for the screenshot method

The workflow pins the Pillow version in its "Install Pillow" step and the Playwright version in "Install the capture browser". Use the same versions if you want output that matches CI.

```bash
pip install playwright Pillow
playwright install chromium
```

Without Playwright the script still tries the social card and thum.io, then writes a placeholder.

To see what is missing, then fill the gaps the way housekeeping does:

```bash
python3 tools/generate_preview.py --check
python3 tools/generate_preview.py --batch-auto
python3 tools/generate_webp.py img/previews
python3 tools/generate_preview.py --fix-html
```

To capture one URL again, for example after a bad capture:

```bash
python3 tools/generate_preview.py "https://github.com/prowler-cloud/prowler"
```

The new image is written under the derived filename and the mapping entry is pointed at it, whatever name the old image had. Run the WebP step and `--fix-html` afterwards so the card follows the mapping.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `Playwright not installed (pip install playwright)` | The screenshot method is unavailable. The script moves on to thum.io. | Install Playwright and Chromium as above. |
| `Pillow not installed - cannot generate previews` | No capture can be processed. | `pip install Pillow` |
| A card shows "Preview Not Available" | Every capture method failed and a placeholder was written. | Nothing, if the failure was temporary: the marker file makes the next run retry. If the page always blocks capture, add its URL to `PREVIEW_IGNORE_URLS` so `--check` stops listing it. |
| A card shows a bot wall or a consent dialog | The screenshot captured the block page. The file is a real image, so the script counts it as good. | Capture the URL again with the single-URL command, or replace the file at the mapped path by hand. |
| A card's image is missing on the live site just after merge | Housekeeping has not yet pushed the preview, or the deploy it dispatches has not finished. | Check the housekeeping run in the Actions tab. |

## See also

- [Resource submission tool](SUBMIT_RESOURCE_README.md), which writes a card that names the preview file
- [URL safety checker](CHECK_URL_SAFETY_README.md)
