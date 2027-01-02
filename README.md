# Database internals

Illustrated guides to how databases work inside, and the file systems below them. Every claim links to a quote from its source, such as the official documentation or the source code.

| Guide | Covers | Source |
| --- | --- | --- |
| MongoDB | MongoDB 9.0.9 and WiredTiger | `guides/mongodb` |
| Elasticsearch | Elasticsearch 9.6.0 and Lucene 10.5.2 | `guides/elasticsearch` |
| PostgreSQL | PostgreSQL 19.0 | `guides/postgresql` |
| Redis | Redis 8.12.2 | `guides/redis` |
| Amazon S3 | Amazon S3 as documented on 1 January 2027 | `guides/s3` |
| File systems | File systems in general, then ext4, XFS and Btrfs on Linux 7.0, each compared with the others | `guides/file-systems` |

The site: https://dani-co-cn.github.io/database-internals/

## Build it on your computer

The pipeline uses Python 3.13.

```
pip install -r requirements.txt
python3 tools/build_site.py
python3 tools/check_site.py
python3 -m http.server 8000 --directory _site
```

Then open http://localhost:8000.

The build downloads the quoted source files at their pinned versions and looks up every quote in them. It stops if a quote is not there word for word. A few passages from tickets, papers and articles were copied by hand, because a script cannot or may not fetch those sites. They are in `guides/mongodb/copied` and `guides/s3/copied`, and the guides mark them.

Amazon S3 is a service and has no version number, so its guide quotes the AWS documentation as it is today. If AWS rewords a quoted sentence, the next fresh download makes the build stop, until somebody has checked that claim again. [AGENTS.md](AGENTS.md) explains how.

## Publishing

Every push to `main` builds, checks and publishes the site through [GitHub Actions](.github/workflows/publish.yml). Pull requests are built and checked, but not published. In the repository settings, **Pages > Source** must be **GitHub Actions**.

## Change or add something

[AGENTS.md](AGENTS.md) explains how topics, quotes and diagrams are written and how to add a database. It is written for coding agents, but works for people too.

## Licenses

The guides quote documentation and source code that belong to other people. Three of the larger sources, the MongoDB manual, the Elastic documentation and the Redis documentation, allow non-commercial use only. `site/notices.html` lists the sources and their licenses, and the fonts.

No license has been chosen yet for the text, drawings and code of this project itself.
