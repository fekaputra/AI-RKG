# AIRISP-KG release files (2026-12-18)

Gzipped (`gzip -n -9`, so the bytes are reproducible). Everything else in `profile_kg/data/` regenerates from
`profiles.jsonl` without model calls (docs/kg_construction.md, steps 3 and 3b).

| File | What | Uncompressed | SHA-256 (uncompressed) |
|---|---|---|---|
| `profiles.jsonl.gz` | the AIRISP-typed system descriptions of the 2,502 records (step 1d output; the model answers) | 21 MB | `bf4fa8d647450e6f9e81175a57470713430c0d64cf348a9c8eb9f892d68267ec` |
| `airisp-kg.nt.gz` | the KG: ontology layer + 2,497 cases + 12,064 risk patterns, 471,022 triples (`build_kg.py`) | 73 MB | `f7eaa6d3c95ad0b8e69be1b688ed3f930396ab09707631319deb5feac57e998f` |
| `shapes.ttl.gz` | the 12,064 SHACL pattern shapes, one per risk pattern (`pattern_shapes.py --all`) | 17 MB | `d7e6932cdae03e200d421a4538bc833fb0c064ef94ee920068569bda9125a4cd` |

Regenerate from the profiles:

```
mkdir -p profile_kg/data/retype_all
gunzip -c profile_kg/release/profiles.jsonl.gz > profile_kg/data/retype_all/profiles.jsonl
.venv/bin/python -I profile_kg/flatten.py && .venv/bin/python -I profile_kg/map.py
.venv/bin/python -I profile_kg/pattern_shapes.py --all
.venv/bin/python -I profile_kg/build_kg.py --validate
```

Licence: derived from the AI Incident Database (CC BY-SA 4.0) and the AI Vulnerability Database (MIT).
