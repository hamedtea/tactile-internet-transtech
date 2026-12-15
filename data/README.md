# Data

| File | Content |
|---|---|
| `raw/wos_tactile_internet_2026-11-13.txt` | Web of Science Core Collection export, 500 records for the topic search "tactile internet", exported on 13 November 2026 as *Tab-delimited*, *Full Record and Cited References*. |
| `record_ids.csv` | Accession number (UT), DOI, year, first author and title of the 500 records. |

## Reproducing the export

1. In Web of Science Core Collection, search **Topic = "tactile internet"**.
2. Choose **Export → Tab delimited file**, record content **Full Record and Cited References**
   (at most 500 records per export file; export more files for larger samples).
3. Put the file(s) in `data/raw/`. The loader reads every file and removes duplicates by UT.

## Licence note

The raw export contains Clarivate data. Clarivate's terms of use generally do not allow
full Web of Science records to be published. If this repository is **public**, remove
`raw/` (or add it to `.gitignore`) and keep only `record_ids.csv`. With the IDs, anyone
with Web of Science access can export the same records again.
