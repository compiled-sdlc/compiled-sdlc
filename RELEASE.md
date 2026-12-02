# Publishing a release

A release is two archives under one version: a snapshot of this repository at
the release tag, and a data deposit. **The data deposit is not in the
repository** — it is tens of megabytes of run records — and has to be built and
attached to the archived release by hand. The paper's availability statement
names both, so a release whose deposit has not been uploaded promises something
that does not exist.

## Build the deposit

```sh
make eval        # ensure data/eval-summary.json and figures/ are current
make deposit     # sanitize, assemble, scan, and zip in one step
```

`make deposit` names the zip after the current tag, so the tag and the archive
cannot drift apart. It refuses to emit anything if any file in the assembled
archive carries an absolute path, a username, a hostname, a private address, an
e-mail address or anything credential-shaped --- the sanitizer guarantees the
run records, and this gate extends that guarantee to the derived results, the
review packet and the ledger. Model and executor identifiers are deliberately left
in: they are the apparatus, and an archive that hid them could reproduce
nothing.

## Publish

The GitHub–Zenodo auto-sync is kept **off**, so that publishing a release cannot
mint a source-only version. The deposit and the snapshot go up together or not
at all.

1. Confirm auto-sync is off for this repository in Zenodo's GitHub settings.
2. Run `make audit`, push `main`, then create an annotated tag `vX.Y.Z` on the
   pushed commit and push the tag.
3. Build both archives for the tag:
   - `make deposit` → `data/compiled-sdlc-data-vX.Y.Z.zip`
   - `git archive --format=zip --prefix=compiled-sdlc-vX.Y.Z/ vX.Y.Z` →
     `data/compiled-sdlc-source-vX.Y.Z.zip`
4. Run the leak scan (`infra/scan_deposit.py`) over the unpacked contents of
   both archives.
5. On Zenodo, open the existing record under the concept DOI and choose **New
   version**. Upload **both** archives, set the version metadata to `vX.Y.Z`,
   and publish.
6. Check the new version's landing page lists both archives before treating
   the availability statement as true.

## What the statement promises

Keep these in step. The statement names, in the deposit: sanitized run records
for every executed cell, the evaluation summary, the figures, the calibration
record, the review timings and key, the cache-neutral and rate-sweep tables, and
the exclusion ledger. If any of those is not in the archive, either add it or
remove it from the statement.
