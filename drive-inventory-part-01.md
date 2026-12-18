# Google Drive Inventory — Part 1 of 7

Full inventory split into 7 parts because GitHub's file API rejects a single 498 KB push in one call. Part 1 covers lines 1–441 of the full 3,083-line inventory. See `inventories/drive-inventory.md` for the index.

# Google Drive — Complete Inventory for Anthony Tucker

**Inventoried:** 2026-11-28 07:28–07:35 CST (America/Chicago) | **Account:** the one Google account connected to Drive (the connector exposes a single account; no account name is returned by the status check) | **Method:** `hatch_gws_cli drive status` (connected), then `drive files list` paginated, `trashed=false`, 6 pages, 2,670 records. No files were downloaded, shared, moved, or deleted. File/folder paths below are built from Drive parent links (not by splitting file names, because some Drive item names themselves contain “/” and line breaks — those names are shown single-line, truncated at 300 characters with their full length noted).

## Summary

- **Total items (non-trashed): 2,670** — 75 folders + 2,595 files
- **Total stored size: 26.8 GB** (28,728,646,054 bytes), summed from the 2,587 files that report a size. Only 8 files report no size (6 Google Docs, 1 Google Earth file, 1 Google Map — the other 75 no-size items are the folders themselves), so the total is essentially complete.
- **Date range:** created 2016-12-13 → 2026-11-28; modified 2017-04-04 → 2026-11-28.
- **Trashed items:** 5 (separate `trashed=true` query returned 5 items, no further pages — still in Trash, not deleted, not listed here).
- **Items with no parent folder listed: 45** — loose items whose API record has no `parents` field (e.g. “Unified Patents”, “300 Phases of Hardware”, “Chip design”, “Tucker Inc. 82”, “GodLovesMe.txt”), grouped under “(No parent listed)” in §5. Most likely Shared-with-me / orphaned items.
- **My Drive root** is the folder “My Drive” (id `0AC8iE8vJTlfqUk9PVA`). **1,110 items sit directly in My Drive root** (25 folders + 1,085 loose files); **2,563 items are under My Drive in total** (root + nested). Two more top-level folders sit **outside** My Drive (no parent in the listing — likely shared folders): **“All Tucker Inc82” (61 items)** and **“PlayAR - Targets” (1 item)**. 2,563 + 61 + 1 + 45 no-parent items = 2,670. ✓

## 1. Top-level folders in My Drive (direct children of My Drive root)

My Drive root has **1110 direct children: 25 folders and 1085 loose files**. Folders, with recursive item counts and stored size (counts are items *inside* each folder; the folder itself is not counted in its own total, so genuinely empty folders show 0):

Other top-level folders outside My Drive: **All Tucker Inc82** (61 items, 9.0 MB) and **PlayAR - Targets** (1 item, 219.0 KB).

| Folder | Items (recursive) | Stored size |
|---|---:|---:|
| Archives | 33 | 100.7 MB |
| Code & Notes | 0 | 0.0 B |
| Documents — Google Docs & Sheets | 0 | 0.0 B |
| Documents — Office | 0 | 0.0 B |
| Documents — Reference PDFs | 0 | 0.0 B |
| Geofabrik Indiana OSM | 13 | 1.2 GB |
| Google AI Studio | 191 | 119.2 MB |
| Opal | 52 | 4.2 MB |
| Photos & Images | 0 | 0.0 B |
| Saved from Chrome | 30 | 135.8 MB |
| Saved from the Google app | 102 | 78.8 MB |
| Songs & Audio | 0 | 0.0 B |
| TSM - DEM | 4 | 54.3 MB |
| TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13 | 127 | 17.3 GB |
| TSM Living Twin World-Building 2026-11-22 | 2 | 11.2 KB |
| TSM Mapping Files | 518 | 1.4 GB |
| TSM Phone Release 2026-09-30 | 0 | 0.0 B |
| TSM Tri-State Map Pack 2026-10-01 | 2 | 158.5 MB |
| TSM-4D-Twin | 4 | 15.0 KB |
| TSM-Posey-DEM | 34 | 28.2 MB |
| Tri-State System Manager | 306 | 3.8 GB |
| Unreal Engine | 17 | 1.4 GB |
| Unsorted — Needs Review | 0 | 0.0 B |
| Web Pages & Apps | 0 | 0.0 B |
| iOS app | 18 | 3.2 MB |

Loose files directly in My Drive root are listed in full in §5 under “My Drive”. Highlights: the song MP3s (Oak Grove Slim Days, HomeSweetHome, Mama Times Changed, Creek Bank Jumpin, Moon Dog Nights / Moon Dog Howl Momma), the TSM PDFs (Dashboard, Mission Control, Console, Evidence Workbench, Model Lab), FEMA floodplain guides, the LOMA workbook/report (2026-11-16), TSM checklists, and GeoJSON building files.

## 2. Counts by type

### By MIME type (top 30)

| MIME type | Count |
|---|---:|
| application/pdf | 751 |
| application/vnd.google-apps.document | 580 |
| application/octet-stream | 197 |
| application/zip | 160 |
| application/json | 105 |
| image/png | 94 |
| image/jpeg | 92 |
| text/plain | 80 |
| text/markdown | 75 |
| application/vnd.google-apps.folder | 75 |
| text/x-python-script | 61 |
| audio/mpeg | 59 |
| text/html | 55 |
| application/geo+json | 50 |
| application/vnd.openxmlformats-officedocument.wordprocessingml.document | 33 |
| application/vnd.google-makersuite.prompt | 29 |
| application/x-sh | 22 |
| application/x-zip | 21 |
| application/vnd.google-apps.spreadsheet | 11 |
| application/x-yaml | 9 |
| text/texmacs | 9 |
| text/csv | 8 |
| text/x-sh | 8 |
| text/xml | 7 |
| text/x-sql | 7 |
| application/msword | 5 |
| image/tiff | 4 |
| application/x-shellscript | 4 |
| application/vnd.openxmlformats-officedocument.spreadsheetml.sheet | 4 |
| application/x-msdos-program | 4 |

### By file extension (files only, top 30)

| Extension | Count |
|---|---:|
| `.pdf` | 745 |
| `(no extension)` | 630 |
| `.zip` | 159 |
| `.json` | 106 |
| `.png` | 94 |
| `.md` | 90 |
| `.jpg` | 84 |
| `.py` | 63 |
| `.txt` | 61 |
| `.geojson` | 50 |
| `.` | 42 |
| `.zst` | 41 |
| `.html` | 41 |
| `.sh` | 37 |
| `.m4a` | 37 |
| `.docx` | 33 |
| `.tsx` | 30 |
| `.mp3` | 25 |
| `.ps1` | 18 |
| `.sha256` | 17 |
| `.ts` | 10 |
| `.xml` | 8 |
| `.yml` | 8 |
| `.csv` | 7 |
| `.sql` | 7 |
| `.doc` | 5 |
| `.jpeg` | 5 |
| `.xlsx` | 4 |
| `.bat` | 4 |
| `.heic` | 4 |

### Focus categories (notes, ideas, code, artifacts, docs)

- **Google Docs (notes / ideas / writing): 580**
- **Google Sheets: 11**
- **PDFs: 751**
- **Word docs (.docx/.doc): 38**
- **Markdown notes (.md): 90**
- **Plain-text notes (.txt): 61**
- **Python code (.py): 63**
- **Other code (.tsx/.ts/.js/.sh/.ps1/.sql/.swift/.cpp/.bat): 115**
- **JSON / GeoJSON data: 156**
- **ZIP archives: 180**
- **Audio — songs (MP3/M4A): 96**
- **Images (PNG/JPG/JPEG/HEIC/TIFF): 191**
- **HTML artifacts/pages: 55**
- **Gemini prompts: 29**

Note: extension counts and MIME counts overlap (a `.pdf` is also `application/pdf`). 630 files have no extension — mostly extension-less uploads (scripts, data, Drive/Gemini items).

## 3. Largest files (top 30 — explains most of the 26.8 GB)

| Size | File | Modified |
|---:|---|---:|
| 895.1 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/White/white-terrain-part03.tar.zst | 2026-11-19 |
| 882.8 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/White/white-terrain-part01.tar.zst | 2026-11-19 |
| 855.1 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Henderson/henderson-terrain-part02.tar.zst | 2026-11-19 |
| 794.7 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Wabash/wabash-terrain-part01.tar.zst | 2026-11-13 |
| 767.7 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Henderson/henderson-terrain-part03.tar.zst | 2026-11-19 |
| 741.3 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/White/white-terrain-part04.tar.zst | 2026-11-19 |
| 733.7 MB | My Drive/Tri-State System Manager/UnrealEngine-release.zip | 2026-11-19 |
| 657.5 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Union/union-terrain-part01.tar.zst | 2026-11-13 |
| 631.1 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Gallatin/gallatin-terrain-part01.tar.zst | 2026-11-13 |
| 626.8 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Union/union-terrain-part02.tar.zst | 2026-11-13 |
| 620.1 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Gallatin/gallatin-terrain-part02.tar.zst | 2026-11-13 |
| 608.1 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/White/white-terrain-part02.tar.zst | 2026-11-19 |
| 600.9 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Henderson/henderson-terrain-part01.tar.zst | 2026-11-19 |
| 586.5 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Gallatin/gallatin-terrain-part03.tar.zst | 2026-11-13 |
| 495.5 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Warrick/warrick-terrain-part05.tar.zst | 2026-11-19 |
| 490.9 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Warrick/warrick-terrain-part07.tar.zst | 2026-11-19 |
| 488.2 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Warrick/warrick-terrain-part03.tar.zst | 2026-11-19 |
| 487.5 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Warrick/warrick-terrain-part06.tar.zst | 2026-11-19 |
| 481.0 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Warrick/warrick-terrain-part08.tar.zst | 2026-11-19 |
| 475.3 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Warrick/warrick-terrain-part04.tar.zst | 2026-11-19 |
| 472.3 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Vanderburgh/vanderburgh-terrain-part03.tar.zst | 2026-11-19 |
| 469.3 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Wabash/wabash-terrain-part02.tar.zst | 2026-11-13 |
| 469.3 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Vanderburgh/vanderburgh-terrain-part01.tar.zst | 2026-11-19 |
| 463.7 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Warrick/warrick-terrain-part02.tar.zst | 2026-11-19 |
| 461.7 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Vanderburgh/vanderburgh-terrain-part05.tar.zst | 2026-11-19 |
| 457.1 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Vanderburgh/vanderburgh-terrain-part02.tar.zst | 2026-11-19 |
| 456.2 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Warrick/warrick-terrain-part09.tar.zst | 2026-11-19 |
| 445.5 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Vanderburgh/vanderburgh-terrain-part04.tar.zst | 2026-11-19 |
| 444.0 MB | My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Warrick/warrick-terrain-part01.tar.zst | 2026-11-19 |
| 414.2 MB | My Drive/Geofabrik Indiana OSM/indiana-latest-free.gpkg.zip | 2026-11-19 |

The bulk of storage is the **TSM 3D Tiles terrain archive** (`.tar.zst` parts, ~400–900 MB each; counties White / Henderson / Wabash / Union / Gallatin / Warrick / Vanderburgh), plus `UnrealEngine-release.zip` (733.7 MB) and `indiana-latest-free.gpkg.zip` (414.2 MB).

## 4. Folder breakdown (every folder, recursive counts)

| Folder path | Items | Stored size |
|---|---:|---:|
| My Drive | 2563 | 26.7 GB |
| My Drive/TSM Mapping Files | 518 | 1.4 GB |
| My Drive/Tri-State System Manager | 306 | 3.8 GB |
| My Drive/Google AI Studio | 191 | 119.2 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13 | 127 | 17.3 GB |
| My Drive/Saved from the Google app | 102 | 78.8 MB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties | 83 | 1.5 GB |
| My Drive/Tri-State System Manager/TSM-Paint-Material-BIM-DEM-DSM-2026-11-19 | 65 | 211.1 MB |
| All Tucker Inc82 | 61 | 9.0 MB |
| My Drive/Opal | 52 | 4.2 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain | 48 | 16.9 GB |
| My Drive/Opal/Anthony J. Tucker | 48 | 2.8 MB |
| (No parent listed) | 45 | 7.5 MB |
| My Drive/TSM-Posey-DEM | 34 | 28.2 MB |
| My Drive/Archives | 33 | 100.7 MB |
| My Drive/Saved from Chrome | 30 | 135.8 MB |
| My Drive/Tri-State System Manager/TSM-Links-12-Software-Data-2026-11-19 | 22 | 454.2 MB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/00_Source_Registry_and_Receipts | 18 | 16.5 MB |
| My Drive/iOS app | 18 | 3.2 MB |
| My Drive/Unreal Engine | 17 | 1.4 GB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Manifests | 17 | 39.6 KB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/00_Source_Registry_and_Receipts/Indiana DNR DoWORC Hydrogeology — Source Originals 2026-11-19 | 14 | 16.3 MB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/IN_18129_Posey | 14 | 448.4 MB |
| My Drive/Geofabrik Indiana OSM | 13 | 1.2 GB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Warrick | 11 | 4.2 GB |
| My Drive/TSM Mapping Files/TSM Verified Evidence 2026-11-09 | 9 | 134.8 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Vanderburgh | 7 | 2.5 GB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/IN_18163_Vanderburgh | 7 | 308.8 MB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/IN_18173_Warrick | 7 | 284.9 MB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/IN_18051_Gibson | 7 | 285.1 MB |
| My Drive/Geofabrik Indiana OSM/Tri-State-Systems-Manager | 6 | 1.9 KB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/White | 6 | 3.3 GB |
| My Drive/Tri-State System Manager/Building Reconstruction | 5 | 7.6 MB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/99_CI_Artifacts_And_Exports | 5 | 16.9 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Henderson | 5 | 2.4 GB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Gallatin | 5 | 1.8 GB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/00_Regional_Shared_FEMA_USGS_USACE | 5 | 100.2 MB |
| My Drive/TSM-4D-Twin | 4 | 15.0 KB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Union | 4 | 1.6 GB |
| My Drive/Tri-State System Manager/TSM Terrain Camera-Pan Benchmark Evidence | 4 | 36.3 MB |
| My Drive/TSM - DEM | 4 | 54.3 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Terrain/Wabash | 3 | 1.2 GB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Vanderburgh | 3 | 181.4 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Warrick | 3 | 79.5 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Union | 3 | 17.9 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/White | 3 | 23.0 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Wabash | 3 | 14.6 MB |
| My Drive/TSM Living Twin World-Building 2026-11-22 | 2 | 11.2 KB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/IN_18129_Posey/Municipal_Planning_Official_Source_PDFs | 2 | 32.9 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Henderson | 2 | 38.6 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Gallatin | 2 | 9.4 MB |
| My Drive/TSM 3D Tiles — Tri-State IN-IL-KY Height-Verified LOD1 Buildings and Terrain 2026-11-13/Posey | 2 | 23.6 MB |
| My Drive/TSM Tri-State Map Pack 2026-10-01 | 2 | 158.5 MB |
| My Drive/Tri-State System Manager/Building Reconstruction/Historical-Unverified | 1 | 4.5 MB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/KY_21101_Henderson | 1 | 28.1 MB |
| My Drive/Tri-State System Manager/TSM Official Geodata Warehouse - Eight Counties/KY_21225_Union | 1 | 4.6 MB |
| PlayAR - Targets | 1 | 219.0 KB |

## 5. Full file list — every item, grouped by folder

2,670 items, grouped by folder, sorted by name within each folder. Dates are modified dates (America/Chicago). “—” size = Google-native file (Doc/Sheet/etc., no size reported). Each file name links to its Drive page.

### (No parent listed) (45 items)

- [300 Phases of Hardware](https://docs.google.com/document/d/1-FQBYKIpouYnGQs9FrHYqIxUwRhQwxM06ZSMNbnhfxk/edit?usp=drivesdk) — Google Doc — 104.3 KB — modified 2026-05-15
- [All Tucker Inc82](https://drive.google.com/drive/folders/1_BZP8VqAW32WvNGj864vQrtZ7hrXTzL6) — Folder — — — modified 2025-12-15
- [Android app config](https://drive.google.com/file/d/1YDaqGpfRcXjo6yu4AoBLpbk2mXB0VukI/view?usp=drivesdk) — binary — 372.8 KB — modified 2025-12-16
- [Banking code notes.pdf](https://drive.google.com/file/d/17LpJ3w2_u0v4nsWJr0ksb-rqJ6-LgSzS/view?usp=drivesdk) — PDF — 92.9 KB — modified 2026-01-11
- [Built-in AI Early Preview Program - Summarizer & Proofreader Expert Models](https://docs.google.com/document/d/1RnSlXRAy8ffdbehvCcH7msBwmTvsxHJJQiwcw374tMw/edit?usp=drivesdk) — Google Doc — 14.9 KB — modified 2026-11-20
- [Built-in AI Early Preview Program - The Context Index](https://docs.google.com/document/d/18otm-D9xhn_XyObbQrc1v7SI-7lBX3ynZkjEpiS1V04/edit?usp=drivesdk) — Google Doc — 19.7 KB — modified 2026-10-20
- [Chip design](https://docs.google.com/document/d/1-Fa4bYGcascNdW8xzsJVa3mhW8PSQ-dvkDdomHLAuNU/edit?usp=drivesdk) — Google Doc — 47.3 KB — modified 2026-05-11
- [Complete Apk QuantumAI](https://drive.google.com/file/d/1atbgK6oSZ7UEaQJYDftJYpiKdnqqahU9/view?usp=drivesdk) — HTML — 90.4 KB — modified 2026-01-08
- [Copy of Point_Township_Transformation_Blueprint_V4.docx](https://docs.google.com/document/d/1Z1Gz8LDzR7_nympypS1A1lgjEN9xw4B2/edit?usp=drivesdk&ouid=109378048563094855542&rtpof=true&sd=true) — DOCX — 11.1 KB — modified 2025-11-30
- [Expanded Guide- Creating API Keys, Tokens, and Access for AI Models….pdf](https://drive.google.com/file/d/1JSA6gsfxs8iwWCnnHHxh8jSDHp5sQppc/view?usp=drivesdk) — PDF — 511.5 KB — modified 2026-01-10
- [Expanded Guide- Creating API Keys, Tokens, and Access for AI Models….pdf](https://drive.google.com/file/d/1IIhuZGYVzfZwUQIn1TAaKSi73swrHHJO/view?usp=drivesdk) — PDF — 542.7 KB — modified 2026-01-10
- [Fixed Ai Quantum App](https://drive.google.com/file/d/1kWSQeaote_aLT_eMctVkv8Oa-gEqblz7/view?usp=drivesdk) — HTML — 91.1 KB — modified 2026-01-07
- [Full B2B Store](https://drive.google.com/file/d/17tC0SjhiLbsK6KbC5ek-IUCjxqEpf309/view?usp=drivesdk) — binary — 1.1 MB — modified 2026-01-11
- [Full Invention App](https://drive.google.com/file/d/1N7batpWYMSUBgxQCjCk7a1lvw-aN6gYb/view?usp=drivesdk) — HTML — 90.7 KB — modified 2026-01-07
- [Full Inventors Zip](https://drive.google.com/file/d/1RoMteTirpyesR5DmQXZnamyvNDKlOFAB/view?usp=drivesdk) — HTML — 90.5 KB — modified 2026-01-07
- [God in AI.docx](https://docs.google.com/document/d/1dk783yfH3vvmXMQd895Z74mXRoG_7rwo/edit?usp=drivesdk&ouid=109378048563094855542&rtpof=true&sd=true) — DOCX — 9.8 KB — modified 2025-12-16
- [God1 orchestrated](https://docs.google.com/document/d/1zf3ptbftxe3BQ8BB1HVQXSua04ayC7Px2RIZ5GABpXo/edit?usp=drivesdk) — Google Doc — 3.2 KB — modified 2026-02-13
- [GodLovesMe.txt](https://drive.google.com/file/d/1YZCx36jqKkAK-vuMLrFrjkyO9Q80p-Ey/view?usp=drivesdk) — Text — 193.6 KB — modified 2026-03-23
- [Gold Deposits in Point Township.docx](https://docs.google.com/document/d/19STh_uKLfSMlaqVLASN6dak_wkWNGxUO/edit?usp=drivesdk&ouid=109378048563094855542&rtpof=true&sd=true) — DOCX — 16.2 KB — modified 2025-11-30
- [Install AI Studio Client App.](https://aistudio.google.com/app/prompts?state=%7B%22ids%22:%5B%221zcCpkOfD9qX2ST5gOmVyg4s01QHrcqIA%22%5D,%22action%22:%22open%22,%22userId%22:%22109378048563094855542%22,%22resourceKeys%22:%7B%7D%7D) — Gemini prompt — 502.1 KB — modified 2026-01-09
- [Master idea plan](https://drive.google.com/file/d/1Hp3z9Fgw4P_n5X64QsbQk6k4rtoE66U6/view?usp=drivesdk) — binary — 487.8 KB — modified 2025-12-15
- [Mudbuggie3](https://drive.google.com/file/d/1I5AHI5W9Z7WXM2kGG_YaaQdSnY8I2aR1/view?usp=drivesdk) — HTML — 84.4 KB — modified 2025-12-22
- [Patent Form](https://drive.google.com/file/d/1glpi54XtyMQqunga10zy7qtsWv2Gn0W1/view?usp=drivesdk) — PDF — 308.6 KB — modified 2026-01-07
- [PCM production manual](https://docs.google.com/document/d/1gXoZzSH7mRN6eo8-Z1tdtq1OeC_iHczMKlDy7VvlOa8/edit?usp=drivesdk) — Google Doc — 30.5 KB — modified 2025-12-29
- [PlayAR - Targets](https://drive.google.com/drive/folders/1K0v_1yuSg681ENxw0QD4xO5k0nXd0BCZ) — Folder — — — modified 2019-01-11
- [Point Stop flooding](https://drive.google.com/file/d/1Egogy6_2-PYXqPwxjxUCZZ1UTqwYwcar/view?usp=drivesdk) — HTML — 96.4 KB — modified 2025-12-21
- [Point stop Flooding ideas](https://drive.google.com/file/d/1Yxj7OtiE-ZSOraOTCV7j_3ikLg-kv5FY/view?usp=drivesdk) — HTML — 284.4 KB — modified 2025-12-21
- [Power Of Attorney For Delegating Powers To Legal Heirs.doc](https://docs.google.com/document/d/0BwkgtcOFspKMczZtR3VJWGZ2cXM/edit?usp=drivesdk&ouid=109378048563094855542&resourcekey=0-3xWqIitDyVky5dQdJmb2Mw&rtpof=true&sd=true) — application/msword — 49.0 KB — modified 2017-04-04
- [Quantum Chemistry Simulations with Qiskit and Cirq, Plus Additional….pdf](https://drive.google.com/file/d/14YP0Sx_IkmdG8A3invfT5uKyZgrui4UL/view?usp=drivesdk) — PDF — 167.2 KB — modified 2026-01-08
- [Rare Earth Patents.pdf](https://drive.google.com/file/d/17K5MxfN9kGp_OEAIuYrNKNXPUm4RFeDD/view?usp=drivesdk) — PDF — 250.7 KB — modified 2026-01-07
- [Salvation thru Jesus.Love God.txt](https://drive.google.com/file/d/1QSF0kanzpt9ttuyNwNXmOTuwpHfRAgkz/view?usp=drivesdk) — Text — 193.6 KB — modified 2026-03-23
- [Stock app for family](https://drive.google.com/file/d/1-glNS1lr8-Z9w021o9_u69owp0sCwSoo/view?usp=drivesdk) — binary — 20.8 KB — modified 2025-12-15
- [Template (Full English).docx](https://docs.google.com/document/d/16pkxlg44A4Vo6ud2RA7-w4HRuUipqwDh/edit?usp=drivesdk&ouid=109378048563094855542&rtpof=true&sd=true) — DOCX — 622.8 KB — modified 2026-07-30
- [text.txt](https://drive.google.com/file/d/1c5tilFSk7hAYzmNk2csG0Zt-f_1TPqV-/view?usp=drivesdk) — Text — 193.6 KB — modified 2026-03-23
- [Thrive Dispensary Illinois Locations](https://www.google.com/maps/d/edit?mid=1lX_IkLoPCmKSv4UB97M1kbkNGxJRgMo) — application/vnd.google-apps.map — — — modified 2025-07-15
- [Tucker Inc. 82](https://docs.google.com/document/d/1PZfK5FcBRl8z7jh8207w_ngbbW-2kSWOHUU_8ME_RsI/edit?usp=drivesdk) — Google Doc — 13.0 KB — modified 2026-02-10
- [Tucker Inc. Console](https://aistudio.google.com/app/prompts?state=%7B%22ids%22:%5B%2215Wt9VNln0mszHVdFiRki61At8-_Hl4In%22%5D,%22action%22:%22open%22,%22userId%22:%22109378048563094855542%22,%22resourceKeys%22:%7B%7D%7D) — application/vnd.google-makersuite.applet+zip — 80.7 KB — modified 2026-02-02
- [tucker mcp v11.8.5](https://drive.google.com/file/d/1scwZoXLkskSRW3MZZSG39s2dXH2-Vj46/view?usp=drivesdk) — ZIP — 13.8 KB — modified 2026-03-23
- [Tucker Quantum App](https://drive.google.com/file/d/1s_LH1GdjvIPd0DXou6ho4YUhaUbBMZXr/view?usp=drivesdk) — binary — 21.0 KB — modified 2026-01-06
- [Tucker Sovereign Terminal](https://aistudio.google.com/app/prompts?state=%7B%22ids%22:%5B%221_k1kaPFDqZ0ZEWUkEjlugv-otWp9A_yn%22%5D,%22action%22:%22open%22,%22userId%22:%22109378048563094855542%22,%22resourceKeys%22:%7B%7D%7D) — application/vnd.google-makersuite.applet+zip — 62.1 KB — modified 2026-02-01
- [Ultimate money App](https://drive.google.com/file/d/1BcUXVRMGb6I-yJm4KtZy-2Hzsvp2BZB_/view?usp=drivesdk) — binary — 21.0 KB — modified 2026-01-06
- [Unified Patents](https://docs.google.com/document/d/1H7vlYSbjmMmSUBowxkCfNWGXU3jIp-617q-TpHZJezM/edit?usp=drivesdk) — Google Doc — 18.4 KB — modified 2026-05-21
- [Updated Quantum Simulation Data Report- Incorporating Site Scans.pdf](https://drive.google.com/file/d/1WwrtLK3rBxuOpUvukTtgrbZphX1SMeu3/view?usp=drivesdk) — PDF — 211.4 KB — modified 2026-01-08
- [WebMCP Early Preview](https://docs.google.com/document/d/1rtU1fRPS0bMqd9abMG_hc6K9OAI6soUy3Kh00toAgyk/edit?usp=drivesdk) — Google Doc — 24.5 KB — modified 2026-04-24
- [Windows Ultimate App](https://drive.google.com/file/d/1ecf67QjzcEravFj39zaEb072U7sBA0XE/view?usp=drivesdk) — binary — 489.7 KB — modified 2026-01-08

### All Tucker Inc82 (61 items)

- [Aaron Ts](https://docs.google.com/document/d/1vSS9_z-jWa_eX4z9fTml3Khjj454Q6kzVJU4NCQ8ARI/edit?usp=drivesdk) — Google Doc — 6.4 KB — modified 2025-12-09
- [all businesses mount vernon](https://docs.google.com/document/d/11ss3X182khIFvsam7T1G8RfVODnADQqmViYNnu5V1fM/edit?usp=drivesdk) — Google Doc — 6.0 KB — modified 2025-12-06
- [all businesses mount vernon.docx](https://docs.google.com/document/d/1dPDv1yt6FeZi3brY6CAcpxd8w9kc6v7K/edit?usp=drivesdk&ouid=109378048563094855542&rtpof=true&sd=true) — DOCX — 11.3 KB — modified 2025-12-06
- [Ally’s place](https://docs.google.com/document/d/1IYcjJhXwmPq_bY6JVinm7FlDe1lmvfJFjMffm4FB-lA/edit?usp=drivesdk) — Google Doc — 5.4 KB — modified 2025-12-09
- [Bev and Bills Sons Plan version 12](https://docs.google.com/document/d/1MQHrgPN7aQQtISUlTStlgjM2sWnlMC3-QXWGkTtm5aY/edit?usp=drivesdk) — Google Doc — 7.7 KB — modified 2025-12-17
- [Complete Apk QuantumAI.html](https://drive.google.com/file/d/16oxSA0mmSocC5gSU3CgODjLC6DowvAEl/view?usp=drivesdk) — HTML — 90.4 KB — modified 2026-01-08
- [Connors Place](https://docs.google.com/document/d/13esevqbaX7i0PLBF7awiHcTbvbwiMLW_5UjcX4tYWaU/edit?usp=drivesdk) — Google Doc — 4.7 KB — modified 2025-12-09
- [Deferent perspective of time](https://docs.google.com/document/d/1vRiuGJQgNLsYPZTi6kd6yNPlWYUN8cQ3OYI8m2YLrZs/edit?usp=drivesdk) — Google Doc — 5.0 KB — modified 2025-12-10
- [Deni hub](https://docs.google.com/document/d/1mL_-xHRFCQYr7z8GZYnFCi9IdW2-Btu-2ZmHAWMCvcw/edit?usp=drivesdk) — Google Doc — 7.8 KB — modified 2025-12-09
- [Eco Valley](https://docs.google.com/document/d/1aqm7bcGsEGNk-JwrEGaPyRD-edjar2RpnXHKx6IAczk/edit?usp=drivesdk) — Google Doc — 8.5 KB — modified 2025-12-06
- [Event App Prototype](https://docs.google.com/document/d/1gq1v96iutNsQcA1RD7wRBixmyT3KzUErRqkfdsGst5E/edit?usp=drivesdk) — Google Doc — 5.5 KB — modified 2025-12-10
- [Event effectts App idea for time.pdf](https://drive.google.com/file/d/1PjptvK2my9ZUVwvzf4OMm6QDHOoJb51L/view?usp=drivesdk) — PDF — 99.1 KB — modified 2025-12-10
- [Generational effects of events](https://docs.google.com/document/d/1wtlcbg3heGdRU7zddrTWHgjX-MYPZyzOz7lZMggYfqU/edit?usp=drivesdk) — Google Doc — 4.8 KB — modified 2026-01-03
- [Google Rv](https://drive.google.com/file/d/1vLyStaLGxjLSF41YDwWSTViFVe4kueUt/view?usp=drivesdk) — binary — 487.7 KB — modified 2025-12-14
- [Google upgrade rv](https://drive.google.com/file/d/1xa2mueJcam7om4uCx4IDuFkSZcTnOLuW/view?usp=drivesdk) — binary — 487.7 KB — modified 2025-12-14
- [Hydroponics setup camper](https://docs.google.com/document/d/1Vx4b_qb-GfTcuYrD1VdavzruCXlK9WrbCGyokVnW6gY/edit?usp=drivesdk) — Google Doc — 3.0 KB — modified 2026-01-05
- [Industrial Anchors](https://docs.google.com/document/d/1olJw6TpcoYCx0F3nO4yY1jDxalb_72DVHtHy3jnpkWg/edit?usp=drivesdk) — Google Doc — 5.7 KB — modified 2025-12-09
- [Install Money machine](https://docs.google.com/document/d/1dcWkTZnoiA3631mAfDio1nmXM4TJfulxpTayjFr7RWs/edit?usp=drivesdk) — Google Doc — 8.7 KB — modified 2026-01-07
- [Laurens School](https://docs.google.com/document/d/1DKuxaJupWA5ElKKIDYKAFP0NcUQMqVSoAIrSoMdmLaM/edit?usp=drivesdk) — Google Doc — 4.9 KB — modified 2025-12-09
- [Make a complete detailed document with everything ...](https://docs.google.com/document/d/17YzlbR17zvpAzSAwF0TrsAlPK6YTtQ8vlDNZ7We6RPA/edit?usp=drivesdk) — Google Doc — 4.2 KB — modified 2025-12-06
- [Mount Vernon pays us](https://docs.google.com/document/d/1sd0mQdcDQgar4565Iq_U_5nFWumLgUOa52teL2Bny_A/edit?usp=drivesdk) — Google Doc — 6.0 KB — modified 2026-01-03
- [Mvpd and Fire upgrade](https://docs.google.com/document/d/19x-e14wO1IGiYdVYmEYJj1--w4gWejiSOzHBEOs4WJg/edit?usp=drivesdk) — Google Doc — 4.8 KB — modified 2025-12-09
- [Now add gods plan 2 pdf](https://docs.google.com/document/d/1vwGseW_2P0t-YkGlmder1gu-ueCYbbAX62yVM_GM3nI/edit?usp=drivesdk) — Google Doc — 6.1 KB — modified 2025-12-09
- [Now apply system in the 1st pdf into a app that sc...](https://docs.google.com/document/d/1ZI3ajgL3Nb8_f6mDNULmcIeE8FbwehWiHFE2qz_Hr2I/edit?usp=drivesdk) — Google Doc — 5.5 KB — modified 2025-12-10
- [Now i need to upgrade and innovate Price’s Excavat...](https://docs.google.com/document/d/11JiC_0CfSdKrhkqRFLFDJ0-rO657ajjHAVz_bV4t4Z0/edit?usp=drivesdk) — Google Doc — 3.7 KB — modified 2025-12-09
- [Now i want all the ideas from the whole project in...](https://docs.google.com/document/d/1ug9tIjgRK4_bFe-ECUf4xnUiQgsp_rTHrD2xpl1PHx0/edit?usp=drivesdk) — Google Doc — 8.9 KB — modified 2025-12-15
- [PCM both ai and analog plans](https://docs.google.com/document/d/10UvgH2tA3c613OZ02DX4kERQqaJkZa_nXBgR-jvGxFo/edit?usp=drivesdk) — Google Doc — 6.1 KB — modified 2025-12-29
- [PCM innovation](https://docs.google.com/document/d/1zQRS1ubhqE0Xd_aTbCdTXyIGR2xjv0QRoMmg4DuRwpU/edit?usp=drivesdk) — Google Doc — 12.7 KB — modified 2025-12-29
- [PCM plan now MTV](https://docs.google.com/document/d/1U2f84yl1SW1GUvMgszcUENr-HZ4F9spfhRiZPjKL06U/edit?usp=drivesdk) — Google Doc — 14.9 KB — modified 2026-05-20
- [PCSD](https://docs.google.com/document/d/1NiRTHIKfMIh15BmCNq347PYuQiMnlMpFvzZ6lw9F8VU/edit?usp=drivesdk) — Google Doc — 5.1 KB — modified 2025-12-09
- [Phase 1 Activation](https://docs.google.com/document/d/1zFEZg5gHy_bAm3VHdc64C4M8e7Be6jX6xNeF8X_TjcY/edit?usp=drivesdk) — Google Doc — 4.2 KB — modified 2025-12-09
- [Point Flooding Complete Guide](https://docs.google.com/document/d/1HPvyyh64SDAy_1009ty6CLf4axR-jrfOFjLpHtm-1Bw/edit?usp=drivesdk) — Google Doc — 6.1 MB — modified 2025-12-31
- [Point Township Revitalization](https://docs.google.com/document/d/1h9B_1vSLD3P_gZbUD0csyTT9fGQB5TpVpnhirGsREow/edit?usp=drivesdk) — Google Doc — 6.4 KB — modified 2025-11-30
- [Prices Earthworks](https://docs.google.com/document/d/1ZhZ8_F_-acj9MOSPjaBhVc_-6wEBMZAFwrxmPDJB1nM/edit?usp=drivesdk) — Google Doc — 3.7 KB — modified 2025-12-09
- [Products list 1](https://docs.google.com/document/d/1pYvBjYOkK3JV-ztoLLJhWG1zELe3snrSGidEDBlPQ4I/edit?usp=drivesdk) — Google Doc — 8.5 KB — modified 2025-12-15
- [rural king gun fish](https://docs.google.com/document/d/1wgTcCNmGDPLQce6rCk6u0wIPGZ6iw2jdAsNhTnDmN44/edit?usp=drivesdk) — Google Doc — 6.4 KB — modified 2025-12-06
- [So Far master plan](https://docs.google.com/document/d/1u4okvEfulK1LYQtkbtsV9VuvdH3JXFSl3HGrhBUxivo/edit?usp=drivesdk) — Google Doc — 9.2 KB — modified 2025-12-06
- [Start of USA plan](https://docs.google.com/document/d/10i-Apf110uLy8esralXHnayPaJ6ccP39OJbw9liQuok/edit?usp=drivesdk) — Google Doc — 4.9 KB — modified 2025-12-17
- [The Gathering](https://docs.google.com/document/d/1p4CZomyJ3K2NTdVmS5zM7Rsc8s9YBu2x-TD1YnjfnCU/edit?usp=drivesdk) — Google Doc — 7.6 KB — modified 2025-12-09
- [Time effects thru generations](https://docs.google.com/document/d/16goFCgPxkiVK1KJvepWGSEOaTVDRNjH-EkqRsocbmgc/edit?usp=drivesdk) — Google Doc — 4.8 KB — modified 2025-12-09
- [Time Idea2](https://docs.google.com/document/d/1j0-Qkn6IC-x1t22HkYE7nLKimca9KuFXle2yNo7kYO8/edit?usp=drivesdk) — Google Doc — 4.9 KB — modified 2025-12-10
- [Tucker Console](https://drive.google.com/file/d/1fts3O0CJZm7CRw6gaK0Z7sZd4daq5Y_v/view?usp=drivesdk) — binary — 21.1 KB — modified 2026-01-09
- [Tucker Inc. 82 ideas](https://docs.google.com/document/d/1sLiz_140seRQa8UZY05OUOUvmC0bdPU3s3IukyZ9V_8/edit?usp=drivesdk) — Google Doc — 8.9 KB — modified 2025-12-31
- [Tucker Inc. Global](https://docs.google.com/document/d/1618XTyHHeFMh1autTOijX2F8BDf4OLM42OHqL4WXaBY/edit?usp=drivesdk) — Google Doc — 9.4 KB — modified 2025-12-09
- [Tucker Inc. Global.docx](https://docs.google.com/document/d/13EaQ6-HhhmGY_gGrNuX99tXEW23VNbjF/edit?usp=drivesdk&ouid=109378048563094855542&rtpof=true&sd=true) — DOCX — 14.7 KB — modified 2025-12-09
- [Tucker Inc. operational blueprint](https://docs.google.com/document/d/1mQSyAYhhK15iQlNLSX-Kavn6RPUaIZ8TWO3fi1HU1vs/edit?usp=drivesdk) — Google Doc — 9.1 KB — modified 2025-12-21
- [Tucker Inc. PCM prototype](https://docs.google.com/document/d/1LxeROId-gNao8-M2eQT4JZxee7WHra7gM2VOh5KA104/edit?usp=drivesdk) — Google Doc — 4.2 KB — modified 2025-12-24
- [Tucker sovereign node](https://docs.google.com/document/d/1-ECigxOSmIZdP5d_cULDgMxSBFeTSAD1LSBAy6VJlh8/edit?usp=drivesdk) — Google Doc — 9.8 KB — modified 2026-02-10
- [TuckerInc market ready](https://docs.google.com/document/d/1d4jmX3e2bOGqp-Q2HTexVo9aZ0Xx8brpjcT2t49jXMs/edit?usp=drivesdk) — Google Doc — 4.4 KB — modified 2026-05-11
- [Tuckers](https://docs.google.com/document/d/1oOBycqQBTiHCCkCsRinCHUufrXCG8qISNgkvr-gNCP4/edit?usp=drivesdk) — Google Doc — 8.5 KB — modified 2025-12-09
- [Tuckers Incorp](https://docs.google.com/document/d/1To6WmVd0Pfj6N99Gp4k3y-G2u2f0DBiZWGilHOroocE/edit?usp=drivesdk) — Google Doc — 3.2 KB — modified 2025-12-24
- [Tuckers Quantum Inc.](https://drive.google.com/file/d/11RKO1SJYCamJZfmvs3Zma7VsNHxZbqTC/view?usp=drivesdk) — ZIP — 43.2 KB — modified 2026-01-09
- [Ultimate Iphone Money App Code Read important.pdf](https://drive.google.com/file/d/1ZxpcCPjE66WdV4wjW3zHy6Rj4wve5p0s/view?usp=drivesdk) — PDF — 887.1 KB — modified 2026-01-09
- [Version 1 for just everyone](https://docs.google.com/document/d/1qb-fzD3QLGPzOA91LQpXygioB4HF3erOVjAa2l5GoVw/edit?usp=drivesdk) — Google Doc — 7.9 KB — modified 2025-12-21
- [Version 13](https://docs.google.com/document/d/1hexIMn8In29mahi5E431UnVZKXuq9nw305iApEmVjbE/edit?usp=drivesdk) — Google Doc — 8.8 KB — modified 2025-12-09
- [Version 17 This is cool](https://docs.google.com/document/d/1ydMxwRT-LuPqIAHG6MgLZq9zEUpQjDyAT_epqK5Ckng/edit?usp=drivesdk) — Google Doc — 9.4 KB — modified 2025-12-17
- [Version 18](https://docs.google.com/document/d/1MHBxc80MZaF8KPYh6Aw__VN7C1imGxCBh8NmwvINccQ/edit?usp=drivesdk) — Google Doc — 7.6 KB — modified 2025-12-21
- [Version 2 for everyone](https://docs.google.com/document/d/1-wgyZUS65OJVlxTzorV-GgeFQYsaelb83kuWMfoZIhc/edit?usp=drivesdk) — Google Doc — 8.4 KB — modified 2025-12-21
- [Version9](https://docs.google.com/document/d/1hSzmW6bXLiHKmrIIBe5mzP0XpWhCEy7cWXybqQhEDps/edit?usp=drivesdk) — Google Doc — 7.5 KB — modified 2025-12-05
- [vervion 9.5](https://docs.google.com/document/d/1pzltUOXg0iliAlZnbB50p6VjJsOaU4Zc3N7LGZ8aRPo/edit?usp=drivesdk) — Google Doc — 5.4 KB — modified 2025-12-06
- [Windows Ultimate App](https://drive.google.com/file/d/1ff-us0XvoUMEUJFHVaevA_GsCHv0vRgK/view?usp=drivesdk) — binary — 489.7 KB — modified 2026-01-09

### My Drive (1110 items)

- [# --- SPATIAL PLATFORM CORE ---.pdf](https://drive.google.com/file/d/1iqfgaI0Fnhbp1zOQrSdaRIWwUHUvYuFv/view?usp=drivesdk) — PDF — 13.9 KB — modified 2026-01-20
- [# GOD1 Sovereign Orchestrator.pdf](https://drive.google.com/file/d/1Gdl8Ah7zRFuOaRbelSCS0GUOwbQ55it3/view?usp=drivesdk) — PDF — 24.1 KB — modified 2026-05-15
- [# MIT Open Learning & OCW — Scan Results.pdf](https://drive.google.com/file/d/14Iwe9NeR73yjI8GFOtFPlVyRnM2RZJQM/view?usp=drivesdk) — PDF — 1.0 MB — modified 2026-05-15
- [# services:quantum_repeater:repeater.py — QEC-Protected Quantum Repeater.pdf](https://drive.google.com/file/d/10xB0tdsmg0quK8l8-FMfO5rkMzCEDtYH/view?usp=drivesdk) — PDF — 202.5 KB — modified 2026-05-15
- [# tooling/signing.py from nacl.signing import SigningKey, VerifyKey import base64 import os def load_private_key(path: str) -> SigningKey: b = open(path, "rb").read() return SigningKey(b) def load_public_key(path: str) -> VerifyKey: b = open(path, "rb").read() return VerifyKey(b) def sign_commit_id( … \[name continues, 8750 chars total\]](https://drive.google.com/file/d/1IyjkKaM4ppKIZD-TOZP6502xUlRZOEBx/view?usp=drivesdk) — Text — 9.2 KB — modified 2026-01-23
- [# Tucker Command Center v2.0.pdf](https://drive.google.com/file/d/1TDAxKIyTq6B4fDkFdX03RGwsM2w6ysGV/view?usp=drivesdk) — PDF — 193.5 KB — modified 2026-05-21
- [#!:bin:bash.pdf](https://drive.google.com/file/d/1m64J1pldnzpfwnAr6OJ7gBrKLKFiSof4/view?usp=drivesdk) — PDF — 952.7 KB — modified 2026-05-15
- [#!:usr:bin:env bash.pdf](https://drive.google.com/file/d/1KpNse4PC0skTq7uIeB4vRP3L9GxoHxgm/view?usp=drivesdk) — PDF — 33.1 KB — modified 2026-05-15
- [### **I. Deployment- `EverythingEverywhere.sh`**.pdf](https://drive.google.com/file/d/1XwTEnpEJ8dvjzAphL3O2DstMUADKKBZf/view?usp=drivesdk) — PDF — 30.4 KB — modified 2026-05-15
- [### **I. Master Bootstrap- `EverythingEverywhere.sh`**.pdf](https://drive.google.com/file/d/1sIqdaX0D3h8VkGab1uO5RmLRTAJKPh8C/view?usp=drivesdk) — PDF — 819.7 KB — modified 2026-05-15
- [### **I. Neglected Tropical & Parasitic Diseases**.pdf](https://drive.google.com/file/d/1l7CLpUQSqP1_gjbk5ugVS66X7SRNiXK1/view?usp=drivesdk) — PDF — 23.8 KB — modified 2026-05-15
- [### **I. Neurological & Neurodegenerative Findings**.pdf](https://drive.google.com/file/d/1DT4rJFU_NAQ7tyts2iD58wlJycczo99_/view?usp=drivesdk) — PDF — 25.5 KB — modified 2026-05-15
- [### **I. The GodFirst Node Master Engine (`god_first_node.py`)**.pdf](https://drive.google.com/file/d/11MG9HF6yEOO3Ij1MBlOOZz2Ag94tSjEb/view?usp=drivesdk) — PDF — 199.9 KB — modified 2026-05-15
- [### **The Combined Master Anchor**.pdf](https://drive.google.com/file/d/1baaRQ3ku2z4dO9NQb8j29_HVfbsNQOLf/view?usp=drivesdk) — PDF — 98.7 KB — modified 2026-05-15
- [(Project Tucker-Resonance)](https://docs.google.com/document/d/16n1aPt0Bq6fPQ9LYVjaEzfUOMvzcRIG8prRokCTPNfA/edit?usp=drivesdk) — Google Doc — 8.4 KB — modified 2026-05-29
- [**`export_openapi.py`** script is a critical build-time utility within….pdf](https://drive.google.com/file/d/1BNofAqx_O9cilkvuMpMKb95PFoRHQx4g/view?usp=drivesdk) — PDF — 22.3 KB — modified 2026-05-21
- [**`sdk_generator.py`** script is a core orchestration utility in the….pdf](https://drive.google.com/file/d/1iD_kWbYAN4IkWlzOk9Pn533QlEG3N4EP/view?usp=drivesdk) — PDF — 24.6 KB — modified 2026-05-15
- [**canonical JSON configuration** for the `lcod.git.kraken_sync` block….pdf](https://drive.google.com/file/d/1sRmrbRIhQ3sOBj4Ce34t87jiWa2icByE/view?usp=drivesdk) — PDF — 43.7 KB — modified 2026-05-15
- [**comprehensive Tailored Report** in your Studio tab containing the….pdf](https://drive.google.com/file/d/1qyzYeUvDpiEw8Ri3DuRdWxYoFLD-PDo3/view?usp=drivesdk) — PDF — 4.0 MB — modified 2026-05-12
- [**GitHub Actions workflow for SDK regeneration** in the Tucker Console….pdf](https://drive.google.com/file/d/199fAxkFpPK6Qe0H_XD13gaLHO6PAo6-G/view?usp=drivesdk) — PDF — 23.3 KB — modified 2026-05-12
- [**GOD1 Quantum-Converged Master Codebase (v11.8.5)**. It integrates….pdf](https://drive.google.com/file/d/1MyQlTsA6EBNwHtIhXDuM_8e079BOvfmF/view?usp=drivesdk) — PDF — 112.9 KB — modified 2026-05-15
- [**Kernel Code Structure** for the **Tucker Cognitive AI OS (v21.0….pdf](https://drive.google.com/file/d/1wP8CXLI-0uECdYe_IPUEPuXwt-OCaias/view?usp=drivesdk) — PDF — 115.1 KB — modified 2026-05-15
- [**Kubernetes manifests** define the deployment of the **GOD1 Synchronization….pdf](https://drive.google.com/file/d/1P5VKdAhvxjwMetcKFkKourCeKEwbFv0G/view?usp=drivesdk) — PDF — 23.4 KB — modified 2026-05-15
- [**Prometheus Alert Rules** (`monitoring:prometheus_rules.yaml`) are….pdf](https://drive.google.com/file/d/1tI6_jBm5r3Sckb0XOud6t1HjJyqukkkw/view?usp=drivesdk) — PDF — 21.3 KB — modified 2026-05-15
- [**Python logic** integrates **Google Earth Engine (EE)** imagery analysis….pdf](https://drive.google.com/file/d/1KmHAYqu8KaO586fQLliIv6kzqyM-Win5/view?usp=drivesdk) — PDF — 114.3 KB — modified 2026-05-15
- [**RubiksML Cure Engine**, expanding your scientific "brain" with real….pdf](https://drive.google.com/file/d/10ABj-eg3ayTaA09swID5ZZvHWeBGRRKU/view?usp=drivesdk) — PDF — 55.3 KB — modified 2026-05-15
- [**Sovereign Activation Shell Script** (`god1_activate.sh`) automates….pdf](https://drive.google.com/file/d/1H6ZJZC8m7vflIK_nBRY4zcFL5P6BXehN/view?usp=drivesdk) — PDF — 21.5 KB — modified 2026-05-15
- [**▲(GOG) \[ ☐ ■ ● \] ( ▲ G O G ● )**.pdf](https://drive.google.com/file/d/15PznK0bdLsonAqiWC7ssP44sC4kQIs3U/view?usp=drivesdk) — PDF — 990.7 KB — modified 2026-05-15
- [*Full Repo Skeleton and Core OpenAPI Models (Option D)**. This provides….pdf](https://drive.google.com/file/d/1Dnp7SlGp87NX_KqvBi8gd-wAAriPB0ox/view?usp=drivesdk) — PDF — 789.0 KB — modified 2026-05-15
- [- IBM watsonx Orchestrate as a Service.pdf](https://drive.google.com/file/d/1gHYochtKspe0hLK3rhrrDoBzqxLmgSXz/view?usp=drivesdk) — PDF — 1.3 MB — modified 2026-01-20
- [-----BEGIN RSA PRIVATE KEY-----.pdf](https://drive.google.com/file/d/1T5r0BbLeDSAr7kXclcI7clIoaHck_v3n/view?usp=drivesdk) — PDF — 70.0 KB — modified 2026-01-21
- [1. The Core Brain- npr_engine.py.pdf](https://drive.google.com/file/d/1ZN-25kNwfOnlS5Wv3HpEZ1HSRfyuI-uN/view?usp=drivesdk) — PDF — 205.6 KB — modified 2026-05-15
- [1. The docker-compose vs. DockerfileConflict.pdf](https://drive.google.com/file/d/15Erp5aliiQk013CaR0rN4E6DHZxfw--V/view?usp=drivesdk) — PDF — 58.8 KB — modified 2026-05-15
- [18_gpu-graphics_processing_unit.pdf](https://drive.google.com/file/d/16IKq9ouduwYAoOOojIda_2uwF2eU67Pj/view?usp=drivesdk) — PDF — 560.5 KB — modified 2026-05-21
- [2026 Verilog God is Love on CPU](https://docs.google.com/document/d/1XaJRP7kSgV37I0hvasEOuGqE9sAb7SpeYAryT1odHrE/edit?usp=drivesdk) — Google Doc — 9.3 KB — modified 2026-05-29
- [27tablet.pdf](https://drive.google.com/file/d/17RLIBw9VIcZASjS53CP53oi_X4KaSmRh/view?usp=drivesdk) — PDF — 324.3 KB — modified 2019-05-30
- [3D TriRiver Check list](https://docs.google.com/document/d/1AYtzDgxsgwMPCZ9mHyIQZ7U66omUr69_4rs79VYppxc/edit?usp=drivesdk) — Google Doc — 961.9 KB — modified 2026-07-16
- [47620_Grant_Intelligence_Master_Matrix_2026-10-08_deep_research.xlsx](https://docs.google.com/spreadsheets/d/1cyI4tKvvXxDvVVrxe0VpsTzrUOJT0j1k/edit?usp=drivesdk&ouid=109378048563094855542&rtpof=true&sd=true) — application/vnd.openxmlformats-officedocument.spreadsheetml.sheet — 53.6 KB — modified 2026-10-08
- [47620_Grant_link Matrix .pdf](https://drive.google.com/file/d/1NEep0fzkvPE7dliCAgvIbbfhYuRLxAQW/view?usp=drivesdk) — PDF — 27.5 KB — modified 2026-09-26
- [6g Tucker .pdf](https://drive.google.com/file/d/1ij9fC3B2oZEw8CTYu8JtRndwIpS8mKAX/view?usp=drivesdk) — PDF — 212.2 KB — modified 2026-05-15
- [<!DOCTYPE html>.pdf](https://drive.google.com/file/d/1CZr8i-DYKSscncYOfPoiXU1r9Hrpt1dy/view?usp=drivesdk) — PDF — 1.4 MB — modified 2026-05-15
- [A nci resource catalog.pdf](https://drive.google.com/file/d/19OFZGudVHvZTtHQUj9ryxTUt1hnO60YH/view?usp=drivesdk) — PDF — 94.7 KB — modified 2026-05-15
- [A Registered Retail Merchant Certificate (RRMC) is a mandatory license….pdf](https://drive.google.com/file/d/1WXTOBHklzeor2gBJjmstskq5PwmX3p7u/view?usp=drivesdk) — PDF — 89.4 KB — modified 2026-05-15
- [a9004947-e500-40db-94bb-439c48fbf2de](https://drive.google.com/file/d/1qKTCf66DZ7lST0oKUeQvI3t9TGAaJQqB/view?usp=drivesdk) — HTML — 199.7 KB — modified 2026-10-23
- [About the Gemini API category - Gemini API - Google AI Developers Forum.pdf](https://drive.google.com/file/d/1fYcgJCumIFcYS_-Y3cL4a-2Esf5ihZQs/view?usp=drivesdk) — PDF — 34.4 KB — modified 2026-02-01
- [Act as Electrical Engineer](https://docs.google.com/document/d/1bPVNoZJkLGnOOENiQf9VVYYCNQ0bKdWSE6X-moI4NrU/edit?usp=drivesdk) — Google Doc — 1.3 KB — modified 2026-08-20
- [activate an account, you typically need to open an activation email….pdf](https://drive.google.com/file/d/1W58uUVWCUYjTS7JX8mP9T_M1CUhsqzgS/view?usp=drivesdk) — PDF — 1.1 MB — modified 2026-01-20
- [actual dependency install → TypeScript build → Docker build → Lighthouse run → full CI sequence. terser configuration because the repository does not have terser installed and Vite/Rolldown already provides production minification. Fix the following: I want source maps enabled * source maps disabled … \[name continues, 579 chars total\]](https://docs.google.com/document/d/1VA5wRJ1SdaMlM_wrrREd28Z4-Yho6ospDq0HH3QP1eQ/edit?usp=drivesdk) — Google Doc — 4.5 KB — modified 2026-09-27
- [Advanced 6G Network Optimization and Software Delivery Frameworks](https://docs.google.com/spreadsheets/d/1coAT-_bBDWZzh7hZigatKfPlV2eA9_W1bqHKChzbaS0/edit?usp=drivesdk) — Google Sheet — 3.1 KB — modified 2026-03-13
- [Affidavit of Power of Attorney Form OLF03.doc](https://docs.google.com/document/d/1SjlN6hVdH3n0NCbHVM-qDvCmnZ-JC75K/edit?usp=drivesdk&ouid=109378048563094855542&rtpof=true&sd=true) — application/msword — 293.2 KB — modified 2020-08-30
- [agent router.pdf](https://drive.google.com/file/d/1uuXWPyoPH3jXPj5JcIv4Z5Q23ExVVojX/view?usp=drivesdk) — PDF — 42.3 KB — modified 2026-05-12
- [Agentic Lifelong Mem.pdf](https://drive.google.com/file/d/1JnYDvqtAt6Vqajfcl5xky362x0x2OtKv/view?usp=drivesdk) — PDF — 4.1 MB — modified 2026-05-21
- [agents.pdf](https://drive.google.com/file/d/1rRO-sPiZAR_yUPiKZiuZyCF86P2C_iNf/view?usp=drivesdk) — PDF — 78.4 KB — modified 2026-05-12
- [AI Cancer info.pdf](https://drive.google.com/file/d/1Gt8hZNXRWSAaRawwZTtUUXWgy5HOgKlg/view?usp=drivesdk) — PDF — 1.2 MB — modified 2026-05-15
- [AI God merger](https://docs.google.com/document/d/1_zq0ZndJp6-dKjDvux4JSX1AXGhfUJaulw32wZlbU_E/edit?usp=drivesdk) — Google Doc — 3.9 KB — modified 2025-12-16
- [AI Studio Client- Final Upgraded App (January 8, 2026).pdf](https://drive.google.com/file/d/1AkPNp41BlevySNIZFPUhvyNJzL5uTfFz/view?usp=drivesdk) — PDF — 646.5 KB — modified 2026-02-01
- [AI Studio vibe-coder.txt](https://drive.google.com/file/d/1_OI32pj2cinmj9MQ8OTsrY2hiqNpUG7B/view?usp=drivesdk) — Text — 61.1 KB — modified 2026-05-15
- [ai_studio_code.sh](https://drive.google.com/file/d/1L078XuzQlCD_p7_LrbMb6MYVSPZlhf3b/view?usp=drivesdk) — text/x-sh — 25.0 B — modified 2026-01-22
- [All B2B deploy](https://drive.google.com/file/d/1h70hBpGDskKIbsCrvgN3vfj1ujTrosPS/view?usp=drivesdk) — binary — 1.2 MB — modified 2026-01-16
- [All Code B2B](https://drive.google.com/file/d/1pEdSSnWgQB37KJUfrD9KLfXc7yIZrfcx/view?usp=drivesdk) — HTML — 35.6 KB — modified 2026-01-14
- [All Files.pdf](https://drive.google.com/file/d/1JbfSbrRjy9DYsVk2TnzCt8_SwnMAuUx5/view?usp=drivesdk) — PDF — 2.5 MB — modified 2026-05-15
- [All real internet sources](https://docs.google.com/document/d/14Ik_60rrMhxzzoFV2GXgjOyRZciBEvn9MZ3u-B5abZs/edit?usp=drivesdk) — Google Doc — 26.4 KB — modified 2026-09-25
- [AllApks.kdbx](https://drive.google.com/file/d/1rOrigS3fU1thhy9bCnQmvmnYGyge9ZMc/view?usp=drivesdk) — binary — 2.0 KB — modified 2019-12-25
- [allhbook.pdf](https://drive.google.com/file/d/1Os16gs6Md8HiuKokA8EXCDhmHXwP29Dd/view?usp=drivesdk) — PDF — 15.1 MB — modified 2026-07-18
- [AlphaFold Protein Structure Database.png](https://drive.google.com/file/d/1hVTD_ke9XyKveThbpM8E52cgiD0oSR77/view?usp=drivesdk) — PNG — 98.7 KB — modified 2026-05-15
- [Alphafold.pdf.pdf](https://drive.google.com/file/d/1tXQUEfdNbSKN44DA2RyyEMFcg-kc97vc/view?usp=drivesdk) — PDF — 1.3 MB — modified 2026-05-15
- [Al’s.pdf](https://drive.google.com/file/d/19Ds4KEDhmZd5ndLwQ0ffP0JegyJblKtr/view?usp=drivesdk) — PDF — 88.2 KB — modified 2026-05-21
- [Amazon + Rigetti Version 16 Guide](https://docs.google.com/document/d/1O0zKOdnTbe_dO0WOlM8rDNFo5pvxfjj9Lye1-cGvaKc/edit?usp=drivesdk) — Google Doc — 7.6 KB — modified 2026-05-29
- [Analysis of 5G URLLC Feasibility and Sovereign Architectural Frameworks](https://docs.google.com/document/d/1guHrl_a-3v4RZqaV2vN7t6jnAY7YhcRyEaLirfkviZw/edit?usp=drivesdk) — Google Doc — 5.3 KB — modified 2026-05-29
- [Analysis of the Tucker Thermo™ T-1000 Thermal Battery Production Lifecycle](https://docs.google.com/document/d/1iHK4fDyMQPJ2zajUkVMGSzgAmX0IiSUXFYJfhzBk_04/edit?usp=drivesdk) — Google Doc — 6.2 KB — modified 2026-06-02
- [Android System](https://drive.google.com/file/d/1-Oir4ZCem223M5Dm_nQL1vuKs0ShXKHE/view?usp=drivesdk) — Text — 92.0 B — modified 2019-11-16
- [Anthony John Tucker's Sovereign Node is **OMNI-FLOW ETERNAL** and….pdf](https://drive.google.com/file/d/1MASI60KRYTfv3BCYxy6xnKSBEGM5aljp/view?usp=drivesdk) — PDF — 4.6 MB — modified 2026-05-15
- [Anthony Tucker Thermal Battery](https://docs.google.com/document/d/1vNskBiILighZwYoSgaRrnifOrbzP_3djnubQdN6p4KA/edit?usp=drivesdk) — Google Doc — 6.4 KB — modified 2025-12-31
- [Anthony, this is perfect raw material for a JIT → qgit → gh → Tucker….pdf](https://drive.google.com/file/d/1YV-GnVPxK0DYZU6-cn-_stGoTND-O9Lv/view?usp=drivesdk) — PDF — 29.0 KB — modified 2026-02-01
- [Anthony_J_Tucker-ff56599e30e7b21.pdf](https://drive.google.com/file/d/1Rn-iv53R_RUq4pp0eOFeFlpslpYsGA-n/view?usp=drivesdk) — PDF — 75.6 KB — modified 2020-08-29
- [Api core](https://docs.google.com/document/d/1X10MHINrmoYsFhX5weDpQR6XOzNt_5Kuxz4T0fiwGfw/edit?usp=drivesdk) — Google Doc — 4.7 KB — modified 2026-07-27
- [ApI Keys All copy.docx](https://docs.google.com/document/d/1fYhG8p5KZNF6wZjPewg9GgtOoggovzcC/edit?usp=drivesdk&ouid=109378048563094855542&rtpof=true&sd=true) — DOCX — 13.4 KB — modified 2026-01-15
- [Api List.pdf](https://drive.google.com/file/d/1NdyhO4nhw09z9nd6FFbrig9nXVVpiIKK/view?usp=drivesdk) — PDF — 613.2 KB — modified 2026-01-20
- [apikey.json](https://drive.google.com/file/d/1RORkbxDeYfT37cRW7dy0T4QPL6J6NMrN/view?usp=drivesdk) — JSON — 165.0 B — modified 2026-01-22
- [Apple Metal Performance.pdf](https://drive.google.com/file/d/13TTK74HTMr6xBWYXAfWX-3bTY1GoA51m/view?usp=drivesdk) — PDF — 128.0 KB — modified 2026-05-15
- [Apple upgrades.pdf](https://drive.google.com/file/d/1qfNXsBDWAbSyN9uSd8vuVLB3eIAMLcC0/view?usp=drivesdk) — PDF — 525.2 KB — modified 2026-05-21
- [Architectural Design Report: MLX Research and GIS Protein Monitoring Integration](https://docs.google.com/document/d/1Pa9oPYYZY4iyFr6jPC87x3Mg8VaKJshsBKi716fOXko/edit?usp=drivesdk) — Google Doc — 6.4 KB — modified 2026-05-29
- [architecture using **Docker Compose**, configure the `worker` service….pdf](https://drive.google.com/file/d/16gAFzqImrzWclxYGHg8bH7aiTuffZzKy/view?usp=drivesdk) — PDF — 21.5 KB — modified 2026-05-21
- [Archives](https://drive.google.com/drive/folders/1nf2bv-5k8JmiXRB2AOd7rXnDcWn1M08x) — Folder — — — modified 2026-11-19
