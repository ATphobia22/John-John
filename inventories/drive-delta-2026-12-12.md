# Google Drive Delta Since 2026-11-28

**Verified:** 2026-12-12 | **New / Modified Items:** 14 items

| Modified | Title | Type | Size | Drive Link |
|---|---|---|---|---|
| 2026-12-11 | `TSM` | Google Doc | 6,416 B | [Open](https://docs.google.com/document/d/1b68eotoZRm-bgHP4VOUYLftdEKi4GnSpOyW5mJdDmYY/edit) |
| 2026-11-30 | `Aws Indiana S3.pdf` | PDF | 35,326 B | [Open](https://drive.google.com/file/d/1Aj8btrvOblgwBCaPetp5UV7QcQjrBGjc/view) |
| 2026-11-30 | `KY-IL-Fabrics-2026-11-30` | Folder | — | [Open](https://drive.google.com/drive/folders/1coiLfxwwo0RCWZ50CIW__8Yn3xOtlxUT) |
| 2026-11-30 | `gallatin-il_manifest.json` | JSON | 515 B | [Open](https://drive.google.com/file/d/1H2SxBRk9MB3rKLkOKB5ouXBkLCMyl2K4/view) |
| 2026-11-30 | `white-il_manifest.json` | JSON | 541 B | [Open](https://drive.google.com/file/d/1HdcYYMk1yZE-m3qlFGu0JWY3f3ALdSOO/view) |
| 2026-11-30 | `wabash-il_manifest.json` | JSON | 447 B | [Open](https://drive.google.com/file/d/1VuwH0rVSO1wagZNx9ZEOlFmzV6v_psc4/view) |
| 2026-11-30 | `henderson-ky_manifest.json` | JSON | 617 B | [Open](https://drive.google.com/file/d/1NDcI3QWh-LA2rhoblbaBampgXCMrRS1o/view) |
| 2026-11-30 | `union-ky_manifest.json` | JSON | 584 B | [Open](https://drive.google.com/file/d/1tfcQc6mPd7vNCppgvsPZOhjc_VapPkim/view) |
| 2026-11-30 | `ky_il_index.json` | JSON | 248 B | [Open](https://drive.google.com/file/d/19_FnB0wLXOhHL6GNuWWpFghUPOFVpClo/view) |
| 2026-11-30 | `tri_state_counties.json` | JSON | 3,358 B | [Open](https://drive.google.com/file/d/1VeImXAiGr7k-LyX6gIigXp7hLwbQf2Ey/view) |
| 2026-11-30 | `nfhl_probe.json` | JSON | 2,430 B | [Open](https://drive.google.com/file/d/1y4MBkl3gWoscG2JFmdxVBe3flyqjtozl/view) |
| 2026-11-30 | `ilhmp_manifest.json` | JSON | 2,154 B | [Open](https://drive.google.com/file/d/1kDSwOG-GXchXd0frTFH4QQu2HJvEXsbH/view) |
| 2026-11-30 | `kyfromabove_probe.json` | JSON | 2,301 B | [Open](https://drive.google.com/file/d/16sY9IOVDZU5UHK979fHYsfh1NGLkpnYx/view) |
| 2026-11-29 | `Template (Full English).docx` | DOCX | 637,734 B | [Open](https://drive.google.com/file/d/16pkxlg44A4Vo6ud2RA7-w4HRuUipqwDh/view) |

### Key Technical Highlights from `TSM` (2026-12-11)
- `server/tiles/martin.config.yaml`: Configures `maplibre/martin` to serve `nfhl_features`, `posey_buildings_reconciled`, and local PMTiles archives (`posey_nfhl_effective.pmtiles`, `mount_vernon_lod2_footprints.pmtiles`).
- `tsm-console/src/lib/maplibre-worker-init.ts`: Fixes Vite + GitHub Pages subpath CSP worker resolution (`?worker&url`).
- `tsm-console/src/lib/tileset-state-contract.ts`: Enforces `EXT_mesh_features`, `EXT_structural_metadata`, and `B/D/C/T/S/R` state-word parity across all 23,082 Posey County buildings before retiring Three.js in favor of Babylon.js 9.26.1.
- Track 2 (`scripts/geospatial/itzi_flood_bridge.py`): Bridges screening diffusion-wave sketches with Itzï 2D Saint-Venant / SWMM drainage coupling under TSM's fail-closed `GAGE_DATUM` vs. `NAVD88` gate.
