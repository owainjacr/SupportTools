# Owain's Support Tools

A collection of browser-based utilities designed to simplify everyday technical support tasks, file inspection, data anonymisation and documentation review.

## Available tools

### Email viewer

Open and inspect `.eml` and `.msg` email files without requiring a dedicated email client.

- View HTML and plain-text email content, including embedded images.
- Inspect message headers and authentication information.
- Preview and download attachments.
- Extract links and inspect raw message data.
- Export message information as JSON or plain text.

### Text anonymiser

Remove identifying and sensitive information from text files and support ticket transcripts.

- Automatically detect and abbreviate names.
- Replace operator and client names.
- Remove email addresses, telephone numbers and other identifiers.
- Configure custom replacement rules.
- Review anonymised content alongside the original text.
- Copy or download the anonymised output.

### Markdown visualiser

Open and preview Markdown documents with live formatting.

- Upload or drag and drop Markdown files, or paste source text directly.
- Edit Markdown and preview changes in real time.
- Switch between split, source-only and preview-only views.
- Render headings, tables, lists, task lists, code blocks, links and other standard Markdown formatting.
- Optionally load external HTTPS images.
- View word, character and line counts.
- Copy Markdown source or download a `.md` file.

## Getting started

The application requires no installation or build process. Open `index.html` in a modern browser or access the hosted website. The email viewer requires an internet connection to load its parsing libraries from jsDelivr. The Markdown parser is bundled in the HTML file.

## Hosting

The application can be hosted on GitHub Pages or any static web hosting service. Place `index.html` in the published directory. No backend or API keys are required.

For GitHub Pages, set **Settings > Pages > Build and deployment > Source** to **GitHub Actions**.

Individual tools can be accessed using the URL fragments `#email`, `#text` and `#markdown`.

## Technologies

- HTML5
- CSS3
- JavaScript
- [PostalMime](https://github.com/postalsys/postal-mime)
- [MsgReader](https://github.com/HiraokaHyperTools/msgreader-web-ng)
- [Marked](https://github.com/markedjs/marked) (bundled version 4.0.19; MIT licence included in the source)

## Limitations

Automatic anonymisation is rule-based and may not identify all sensitive information. Always review anonymised output before sharing.

Email files are limited to 50 MB, text anonymiser uploads to 5 MB and Markdown uploads to 1 MB. The Markdown visualiser displays raw HTML as text and blocks external images by default. Relative image paths cannot be resolved from a single uploaded Markdown file. Extended Markdown features such as Mermaid diagrams and mathematical notation are not rendered.

## Release pipeline

The [Validate and publish Pages](.github/workflows/pages.yml) workflow:

1. Validates the HTML, checks JavaScript syntax and runs Chromium regression tests on pull requests to `main`.
2. Runs the same tests after a merge or push to `main`.
3. Packages only the public site, publishes the validated artifact to GitHub Pages and verifies the deployed commit using `version.txt`.

A failed validation prevents deployment. Releases can also be started manually from the Actions tab using the workflow's **Run workflow** button on `main`. To roll back, revert the offending commit via a pull request and merge after the checks pass. Do not force-push deployment history.

### Running tests locally

Install Python 3.12 and Node.js 22, then run:

```sh
python -m pip install playwright==1.62.0
python -m playwright install chromium
python tests/smoke.py
```

The tests use synthetic email parser fixtures, not real customer data or external parser downloads. The Markdown renderer and anonymiser run directly.

## Development

The toolkit is designed to be lightweight and extensible, allowing additional support utilities to be incorporated as required. All tools share a consistent theme and navigation, with session state retained while switching between tools.
