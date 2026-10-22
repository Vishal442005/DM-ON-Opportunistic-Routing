# Empirical Trace Provenance: IEEE INFOCOM 2006 (CRAWDAD)

The macro-scale routing evaluations utilize the canonical CRAWDAD IEEE INFOCOM 2006 empirical mobility contact trace.

### Trace Specifications:
* **Dataset Name:** `haggle-one-infocom2006-complete.tsv`
* **Source:** CRAWDAD repository (`crawdad.org/cambridge/haggle/`)
* **Collection Event:** 98 mobile iMote nodes carried by attendees at IEEE INFOCOM 2006 in Barcelona, Spain.
* **Duration:** 4 consecutive days of empirical encounters.
* **Contact Events:** **341,202 verified pairwise contacts**
* **MD5 Checksum:** `3f41b418186ea4ed7baa3d8e777c26cd`
* **Format:** Tab-separated values (TSV) containing `[timestamp, node_u, node_v, status]`.

### Verification:
To verify trace integrity before execution:
```bash
md5sum /path/to/haggle-one-infocom2006-complete.tsv
# Output must match: 3f41b418186ea4ed7baa3d8e777c26cd
```
