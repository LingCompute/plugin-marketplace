# PDF Intake Protocol

Use this protocol when the user shares a PDF in the chat: a paper, a datasheet, a design document, a measurement report, or simulation results. Read it without being asked, say what it contains, and suggest the next step.

## 1. Find the File

- An attached PDF reaches you as document content or as a file path. Use the path when you have one.
- If the user says they attached a PDF but you see neither, look for the newest `.pdf` in the workspace, for example `find . -name '*.pdf' -mmin -30`, and confirm the file with the user before you read it.
- In a remote editor (a cloud devbox), a file on the user's own computer reaches you only after it is uploaded into the workspace. When the file is not there, ask the user to drop it into the file explorer first.

## 2. Read It With What Is Installed

Never install a package to read a PDF. Use the first route that works:

1. **A file-reading tool that reads PDFs** (for example Claude Code's Read). Call it without `pages` first: it returns the whole file with its figures and needs nothing installed. It refuses a file over 100 pages or 20 MB; only then read page ranges of up to 20 pages (`pages: "1-20"`), starting with the pages that describe the device and the results. Page ranges need `pdftoppm` from poppler; when it is missing, use route 2 or 3.
2. **poppler command-line tools**, when `command -v pdftotext` finds them:
   - `pdfinfo file.pdf` gives the page count;
   - `pdftotext -layout file.pdf -` prints the text; add `-f N -l M` for pages N to M;
   - to see a figure or a table, render its page with `pdftoppm -png -r 110 -f N -l N file.pdf <tmp>/page` and open the PNG with your image tool. Write the PNGs to a private temporary directory outside the project.
3. **A Python PDF library that already imports** in the project environment: `pypdf`, or `fitz` from PyMuPDF. Check both with the project's interpreter (the `pythonExec` from `detect_python` when it is listed): `<python> -c "import pypdf"` and `<python> -c "import fitz"`. Extract the text page by page. With `fitz` you can also render a figure's page: `fitz.open(path)[n - 1].get_pixmap(dpi=110).save("<tmp>/page.png")`.
4. **Nothing works.** Say which tool is missing, and give the user the one-line install for their system: `sudo apt-get install poppler-utils` (Ubuntu), `brew install poppler` (macOS), or `conda install -c conda-forge poppler` (conda, also on Windows). Or ask the user to paste the relevant text or attach screenshots of the key pages. Install nothing yourself.

Some PDFs need care:

- **Password-protected**: ask the user for a copy without the password.
- **Scanned** (no text layer: `pdftotext` returns little or nothing): read it from the page images.
- **Long** (a thesis, a full datasheet): read the contents first, then only the pages that describe the device and the results.

## 3. Say What It Contains

Work out what the document holds, then summarize it in at most five lines:

- **A device or design** (geometry, materials, layer stack, wavelengths or frequencies, target specifications): a simulation can be set up from it.
- **Results** (spectra, field maps, S-parameters, transmission tables, measurement data): they can be compared with a simulation, reproduced, or interpreted.
- **Both**, as in most papers: the device can be simulated and compared with the reported results.
- **Not about a simulation**: say so and ask what the user wants.

These kinds guide your next step; do not name them in the reply.

Give each number that matters with its unit and the page, figure, or table it comes from. Mark a value read off a plot as approximate. Never guess a dimension the PDF does not state: list it as missing (Gates, item 4).

## 4. Suggest the Next Step

Open with what the PDF describes, not with a label. End with one question that offers the most useful next step in concrete terms, and an alternative when there is one. Word it with what you would actually do for this PDF (set up an FDTD simulation of the ring, compare Fig. 5 with the saved spectrum, fit the resonances), not with generic words such as build or analyze. Keep the whole reply to one screen: the summary, the numbers that matter, what is missing, and the question. For example:

> The paper describes a 2x2 MMI on 220 nm SOI: 6 µm wide, 54.4 µm long, port gap 1 µm (page 3, Fig. 2). Fig. 5 reports its measured spectrum from 1500 to 1600 nm. Missing: the taper length. Should I set up the FDTD simulation from these values, or first compare Fig. 5 with a simulation you already have?

- When the PDF describes a device, list the extracted parameters, the missing ones, and the solver you would use (FDTD, MODE, EME, HEAT/CHARGE). Once the user agrees, follow Building a Simulation in `SKILL.md`.
- When it reports results, name the figures or tables to compare against and the saved result or simulation you would use. When there is none, say what would have to be simulated first. Once the user agrees, follow Results and Analysis in `SKILL.md`.
- A PDF is never consent to run anything in the cloud: the Cloud Runs gate still applies.
