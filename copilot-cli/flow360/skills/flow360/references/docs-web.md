# Web Documentation

Use the website only when the `flow360` MCP server is not available, or does not serve the release you need.

The docs root for a release is `https://docs.flexcompute.com/projects/flow360/en/<major>.<minor>/`. It redirects to `projects/flexcompute-flow/...`, so follow redirects (`curl -L`).

## Parts of the documentation

Pick the part that answers the question before you browse:
- `gui_guide/`: the WebUI reference, covering every panel, setting and toggle. Answer WebUI questions from here.
- `python_api/`: the API reference (`API_reference/`), code snippets (`grab_and_go_snippets/`), examples (`example_library/`), the CLI, getting started and migration guides.
- `user_guide/`: concepts and solver features, such as meshers, units and expressions, non-dimensionalization, outputs, run control, troubleshooting and pricing.
- `knowledge_base/`: background on preprocessing and solver models, validation studies and papers.
- `quick_start/`: tutorials for one workflow. They are not a reference, so do not take settings from them for a different setup.
- `introduction/` covers capabilities, and `release_notes/` covers changes per release.
- `_modules/`: the rendered source of the client.

## Search instead of guessing paths

1. Download `<docs root>/searchindex.js`, the Sphinx search index (about 1 MB). It is a JSON object inside `Search.setIndex(...)`.
2. Look up your key words in `terms`, which maps lower-cased word stems (e.g. "toggle" → `toggl`) to an index into `docnames` or a list of them. `titles` gives each page's title, and `titleterms` matches words in titles only.
3. Keep the pages that contain two or three of your key words, preferring the part of the documentation that fits the question.
4. Open the best matches at `<docs root>/<docname>.html` and read them.

Run this search before you conclude that the documentation does not cover something.
