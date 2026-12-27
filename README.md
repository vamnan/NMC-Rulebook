# NMC Rulebook

An independent medical education reference for India. Open **site/index.html** directly in a browser. The catalogue, filters, timelines and search are embedded in the page. Opening an original document requires internet access. All regulatory sources use HTTPS on nmc.org.in or its subdomains.

## Publish the living edition

1. Unzip this project. Use the extracted contents as the root of a GitHub repository on the **main** branch. Include **.github/workflows/reference.yml**, a hidden directory on some computers. The workflow needs permission to commit **source/state.json** to main. Use a repository whose policies permit that action.
2. In the repository go to **Settings → Pages → Build and deployment → Source** and choose **GitHub Actions**. Enable Actions for the repository.
3. Open **Actions → NMC reference → Run workflow**, select main and leave the scan enabled. For a first deployment without a network scan, uncheck the scan box. Open the URL from the successful deployment. Confirm that **Updates** shows the scan timestamp after a scan.
4. The workflow requests a daily check at **06:47 India time**. GitHub can delay or suspend scheduled runs. Check the Actions history if the timestamp stops advancing. A push to main builds the reviewed content without waiting for a scheduled scan. Only the generated page is sent to Pages. A downloaded copy stays at its saved version.

GitHub's deployment documentation is available at https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages. GitHub guidance is for hosting only.

If you prefer Git on a new, empty remote, open a terminal in the extracted project, replace the placeholder with the repository address and run

```sh
git init -b main
git add .github .gitignore README.md requirements.txt *.py source site exports
git commit -m "Add the NMC reference"
git remote add origin YOUR_REPOSITORY_URL
git push -u origin main
```

## Use the reference

- Start at **Topic map** for undergraduate, postgraduate, faculty and other material. Category totals overlap. **Documents** includes listings for which the underlying text could not be read. Use **Coverage & gaps** to download the records needing source checks.
- **Rules** shows selected, page-linked entries. Search for an ID such as R25-04, a clause, a term or an audience. Filter by context to separate earlier editions, consultations and status notices. The context and scope are editorial aids. The governing document, applicable cohort, amendments, specific conditions and subsequent notices must be checked before use.
- **Timelines** includes eight guided sequences and 20 groups of related documents. A date alone does not show supersession. In **Rules**, click a related date to open its record or its page number to check the passage. PDF page numbers start at the very first page, including front matter. Some viewers ignore page fragments.
- Try **R25-04** for the general attempt limit and its narrow exception, **R11-20** for PG guides, or **R33-13** for an attendance boundary where two passages need comparison. **Export CSV** retains the current filtered list and page links. The source window offers a citation and, after hosting, a shareable entry link.
- **Updates** shows observations from all areas, with separate open and reviewed views. Use the search box to filter by title or event key. New listings remain here until reviewed. Replaced files, missing files and edited listings trigger warnings. No software decision determines whether a regulation is in force.

## Coverage and operating limits

The initial catalogue dated 27 December 2026 includes 1,334 source records and 150 selected entries in 50 documents. This includes at least one entry for each of 42 files in the captured NMC rules index. It is incomplete at the clause level. Dates generally reflect listings, not commencement. Some supplementary curriculum files are undated. Historical MCI documents use the NMC archive. Official records can point to the same file. Two listings of the damaged 2023 CBME scan were indexed using local page recovery. OCR, titles and dates can contain errors.

The initial monitored set has 1,193 distinct links on 111 pages across What’s New with its news, notice and archive views, rules, circulars, the NMC Gazette, and UG and PG curricula. New archive structures, standalone pages, compendia, MCI indexes and older pages outside these feeds require manual reconciliation. The monitor detects changes to the title or date it captures for each URL. It does not discover every change to unrelated page text.

Every scheduled scan compares the SHA-256 digest for the 50 PDFs used in the register and checks up to 40 additional URLs in rotation. The initial additional set of 1,130 takes 29 successful scheduled scans to cycle through. Files without a complete baseline digest need manual checking. A changed hash can indicate a cosmetic edit. Compare text and page positions. The project stores source links and digests, not copies of the PDFs. Git history preserves prior catalogue text, not the prior bytes at an NMC URL.

An unavailable PDF is flagged and the rest of a scan can publish. Index fetch or parsing errors and large losses abort the scan, preserving the last deployment. Check the workflow log and site structure before retrying. If NMC limits automated access, reduce the schedule or use manual publication. The time badge warns after 48 hours without a fresh scan.

## Local maintenance

Use Python 3.12 with the dependencies installed. Run commands at the project root. Avoid Python's -O mode, which disables validation assertions.

```sh
python -m pip install -r requirements.txt
python build.py
python -m unittest -v
python monitor.py --rotate
python build.py
python review.py list
```

Running monitor.py writes observations to source/state.json. Omit --rotate to inspect the core only. To try a scan without changing the repository, use `python monitor.py --output trial.json`. The committed site/index.html is a portable starting copy. Rebuild locally to receive subsequent changes. Pages always builds from the source files.

### Review a new publication or change

1. Pull the latest main branch before editing. Check **Updates**, verify the original and follow related notices. Use the record and event identifiers to avoid matching by title alone.
2. Run `python review.py draft EVENT_KEY` with a real key from `python review.py list`. It creates draft-EVENT_KEY.json locally. Preserve the source URL. Fill in reviewer, date, reason and classification. Public output includes the reviewer label and reason. Use an editorial role if preferred. Keep personal and student data out of this project.
3. For a new listing, set the category codes U, P, F or O and give each code one or more topics. Confirm title, date and kind. A listing can be approved without a rule summary. For a provision, supply the document page count and paired notes and info arrays. For a changed PDF, recheck **every** affected note, incoming reference, page and timeline, including adjacent qualifications. Preserve IDs and note order. The tool checks the changed file again and drops outdated keyword indexes and duplicate-file associations. Confirmed changes may require a separate manual edit to other source records.
4. Set confirm to true only after verification. Run `python review.py apply draft-EVENT_KEY.json`. It updates local files and rebuilds, reverting source changes on a build failure. An unavailable PDF cannot be cleared while the latest check still shows a failure. A missing index entry remains in the historical catalogue. Do not mark it withdrawn without explicit evidence.
5. Run the tests, inspect the site and review the Git diff. Commit the updated source files and push through your normal review process. The next Pages build incorporates accepted changes. The observation history remains visible. Resolve concurrent edits before publishing.

### Add a page-linked entry to an existing PDF

Locate its ID in source/data.json. Append one array to notes and the matching object to info. Never renumber existing entries. Each notes row contains the one-based PDF page, printed locator, short topic and paraphrase. Each info row contains scope, editorial context and an array of related document IDs, PDF pages and descriptions. For a working example see r25, fourth entry. A missing links array should be written as an empty array. If adding a previously unindexed PDF verify the original, set pages, sha and check to the appropriate verified values, and run the build and tests. Update source/template.html only if changing the interface or guided sequences.

### Project files

- exports contains the catalogue, provision register and file-check list as CSV files. Each local build regenerates these worksheets. The live app also exports its filtered results.
- source/data.json holds the itemised catalogue, clause notes, topical assignments and timelines.
- source/watch.json holds the reviewed index baseline. source/state.json contains observation history and rotation progress. source/reviews.json stores signed-off editorial decisions.
- monitor.py reads only the approved NMC hosts. review.py prepares and applies editorial updates. build.py checks IDs, links, page ranges and references and builds site/index.html.
- .github/workflows/reference.yml schedules scans, records observations, tests the build and deploys GitHub Pages. It has no external messaging integrations or API keys.
