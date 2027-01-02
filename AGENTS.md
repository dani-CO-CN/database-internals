# Instructions for coding agents

This repository holds illustrated guides to how databases work inside, and the pipeline that publishes them to GitHub Pages. Today it covers MongoDB with WiredTiger, Elasticsearch with Lucene, PostgreSQL, Redis, Amazon S3, and the Linux file systems ext4, XFS and Btrfs. More databases will follow.

## The rule that matters most

**Every claim must be traceable to its source.** A source is official documentation, source code at a pinned version, a book, a paper, or a ticket in the vendor's tracker.

- Never write a claim from memory. Find the sentence in the source first, then write.
- Quote the exact words behind each claim. The quote must support the whole sentence, not only a part of it. If it covers half, split the sentence or add a second quote.
- If no source supports a claim, leave the claim out. If a question is open, say in the text that no source answers it.
- If the documentation and the code disagree, follow the code of the pinned version and say so in the text.
- Do not weaken a check, a quote or a pinned version to make the build pass.

A script can only prove that a quote exists. It cannot prove that the quote supports the claim. After every edit, print the topic with its quotes and read each pair as a skeptic would:

```
python3 guides/mongodb/build.py -r journal
```

## Commands

```
pip install -r requirements.txt
python3 tools/build_site.py          # download sources, check all quotes, build _site/
python3 tools/build_site.py --fast   # look and layout only: skips the quote check
python3 tools/check_site.py          # links, source numbers, opens the pages in Chrome
python3 -m http.server 8000 --directory _site
```

Run `build_site.py` without `--fast` and then `check_site.py` before you finish. Both must end without errors. The line `params missing [...]` in the MongoDB output is a note, not an error.

## Where things are

| Path | What it is | Edit by hand? |
| --- | --- | --- |
| `guides.json` | The list of databases. The home page, the menus and the search come from it | yes |
| `guides/ID/content/*.txt` | The text, quotes and diagrams of a guide | yes |
| `guides/ID/page.html` | The page of a guide: styles, diagram engine, simulation on its first screen | yes |
| `guides/ID/srclib.py` | Pinned source versions, and how an alias becomes a file | yes |
| `guides/ID/build.py` | Turns the content into `topics.json` and checks the quotes | rarely |
| `guides/mongodb/params.json`, `guides/*/settings.json` | Settings lists, written by `params.py` and `settings.py`. These need full checkouts of the sources, so run them only when a version changes | no |
| `guides/postgresql/xrefs.json` | Titles of cross-references in the PostgreSQL manual, also written by `settings.py` | no |
| `guides/mongodb/copied/`, `guides/s3/copied/` | Short passages from sites that a script cannot or may not fetch, copied by hand | only to add a passage |
| `guides/s3/pages.json` | Fingerprints of the AWS pages on the day they were read, written by `build.py --read` | no |
| `site/` | Home page template, notices, fonts and their licenses | yes |
| `tools/` | Download, build and check scripts | yes |
| `.sources/`, `_site/`, `guides/*/topics.json` | Generated, and ignored by git | never |

## How a topic is written

```
@ journal | The journal | Durability and recovery
sum: **One bold sentence with the main point.** [[M|exact words]] One or two more sentences. [[M|other exact words]]
src: M=m:core/journaling W=w:arch-logging
rel: checkpoints, recovery
par: journalCommitInterval
# plain
A paragraph in plain words. [[M|exact words from the source]]
# ops
- **Advice for operators.** Why it matters. [[M|exact words]]
# dev
- **Where it is in the source code.** What it does. [[W|exact words]]
# scene
(the diagram, in YAML)
```

- The first line is the topic id, the title and the section. The order of the sections is `ORDER` in `build.py`.
- `src:` gives a short name to each source file. The kinds (`m:`, `w:`, `r:` and so on) are listed at the top of `srclib.py`. In the Elasticsearch, PostgreSQL, Redis, S3 and file systems guides, a short name is one character. In the Elasticsearch and S3 guides, `~` stands for a space in a path.
- `[[M|exact words]]` cites a source. The words must be in one sentence of the source, after formatting marks are removed. To see how the script reads a file: `python3 guides/mongodb/srclib.py -gjournal m:core/journaling`.
- `rel:` lists related topics. `par:` lists settings by name. They must exist in the settings list.
- `{checkpoints}` links to a topic and prints its title. `{checkpoints|a checkpoint}` prints your own words.
- MongoDB guide: every sentence needs a citation. `[[-]]` marks a sentence that claims nothing, such as a comparison, an example set-up or a pointer to another topic. Do not use it to get a claim past the check. Write `¦` for a `|` inside a quote.
- Elasticsearch, PostgreSQL, Redis, S3 and file systems guides: every paragraph, bullet and diagram step needs at least one citation. Still cite every claim in it. A quote cannot contain `|`.
- PostgreSQL guide: `[[C@shared_buffers|exact words]]` names the entry of the manual that holds the sentence. Use it for sentences that occur many times, such as "This parameter can only be set at server start."
- PostgreSQL, Redis, S3 and file systems guides: a line that starts with two spaces and `- ` is a bullet of the second level.

### Diagrams

- `rows` places the boxes, `nodes` describes them, and `steps` changes them one at a time.
- Box kinds (`k`): `actor`, `strip` (a row of cells), `gauge`, `line`. Without `k` it is a plain box.
- Colors (`c`) have fixed meanings: `dirty` is changed or not safe yet, `disk` is safe on disk, `mem` is in memory or being read, `idle` is neutral, `ghost` is gone or not used.
- Cells are separated by `|`. A `.` is an empty cell. A mark after a cell sets its state: `*` dirty, `+` on disk, `^` being read, `~` deleted.
- A step has its text `t`, the highlighted boxes `on`, arrows `fl: "a>b"`, changes `set`, and boxes that appear `show`.

## Style

- Plain words and short sentences. Explain a term where it first appears.
- Explain the mechanism step by step: what happens, in which order, and why. A thin summary is not enough.
- Keep the layers complete, down to the file system: how ext4, XFS, ZFS and Btrfs behave matters to readers.
- Say which case a statement covers. Example: on a replica set, the MongoDB journal mostly holds inserts into the oplog, but a standalone server journals the writes to all collections.
- Pages must work at a width of 360 px, with the keyboard, in the light, dark and outline themes, and with reduced motion.

## Add a database

1. Create `guides/ID/` with `content/`, `srclib.py`, `build.py`, `page.html` and a settings list. Start from the Elasticsearch guide.
2. Pin every source to a tag or commit in `srclib.py`, and add its address to `BASE`.
3. Add the entry to `guides.json`. `scene` is the topic whose diagram plays on the home page. Pick the one about the write log, so that the databases can be compared.
4. Add the new sources and their licenses to `site/notices.html`, and the guide to the table in `README.md`.

If a database already has a good guide elsewhere, link it under `elsewhere` in `guides.json`.

## Move a guide to a newer version

Change the version in `srclib.py`, and also in the links that `build.py` writes and in the text of `page.html`. Then build. Each quote that no longer matches is a claim to check again, because the behavior may have changed too. Do not only replace the words.

## The S3 guide: pages without a version

S3 is a service. Its documentation has no version, and its server code is not public. So the S3 guide differs in three ways:

- The AWS pages (`u:`, `w:`, `h:`) are read as they are today. `READ` in `srclib.py` is the day when somebody read them. The other sources are pinned to a tag or commit as usual.
- `build.py` compares each AWS page with its fingerprint in `pages.json`. The note `page changed since ...` names the topics that quote the page. Read these topics against the new page. A quote that is gone is an error, as everywhere.
- After you have checked every changed page: set `READ` to today, also in `page.html` and `README.md`, then run `python3 tools/fetch_sources.py` and `python3 guides/s3/build.py --read`. Do not run `--read` to silence the note.

Pages on `aws.amazon.com` may not be collected by a script, so the sentences from there stand in `guides/s3/copied/posts/`. The pages on `docs.aws.amazon.com` are licensed for reuse. If no source says how S3 does something inside, the text says so. Do not fill the gap with guesses about how such systems usually work.

## The file systems guide

This guide is about the file systems themselves: first what they have in common, then what is special about ext4, XFS and Btrfs compared with the others. How a database behaves on a file system belongs in the guide of that database. The parts that only this guide has:

- **`# versus`** compares a topic with the two other file systems. Every topic in the sections ext4, XFS and Btrfs must have it, and the other sections must not. The comparison needs quotes for both sides.
- **`see:`** lists topics of other guides, such as `see: postgresql/fs-xfs`. The build checks that they exist.
- **Tables.** Lines that start with `| ` form a table. Its first line holds the headings and needs no quote. All rows need the same number of cells, and a cell with no text is not allowed. On a phone each row becomes a card.
- **Source kinds:** `k:` kernel documentation, `c:` kernel code, `n:` Linux man pages, `e:` e2fsprogs (manual pages and code), `x:` xfsprogs (manual pages and code), `d:` the description of the XFS format on disk, `b:` Btrfs documentation. The versions are at the top of `srclib.py`. The two XFS repositories are read from a mirror on GitHub, because git.kernel.org refuses the download script.
- **If a feature is missing** in one of the file systems, no sentence says so in most cases. Then quote the place where it would have to be, and mark the sentence as a conclusion.
- `python3 guides/file-systems/build.py -f 05_xfs.txt` checks one chapter and writes nothing. `settings.py` writes the list of mount and format options, and needs full checkouts of the sources.

## Licenses

- Never commit third-party source files. The pipeline downloads them. Only the quotes appear on the site.
- Keep the site non-commercial. The MongoDB manual (CC BY-NC-SA 3.0 US), the Elastic documentation (CC BY-NC-ND 4.0) and the Redis documentation (CC BY-NC-SA 4.0) require it. The AWS documentation is CC BY-SA 4.0, and the description of the XFS format is CC BY-SA 3.0.
- Do not copy text or drawings from dbinternals.dev or other guides.

## Publishing

`.github/workflows/publish.yml` runs on every push to `main` and on every pull request. It downloads the sources, checks every quote, builds the site and checks it. Only `main` is published. If a check fails, the old site stays online. To publish again without a change, run the workflow by hand from the Actions tab.
