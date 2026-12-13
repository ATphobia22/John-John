# iCloud Drive access report — John-John collection

**Date:** 2026-11-28
**Question:** Can Muse inventory everything in Anthony Tucker's iCloud Drive ("leave nothing out") directly?
**Short answer:** No — there is no direct, persistent way for Muse to read iCloud Drive. Apple publishes no public iCloud Drive API, Muse has no iCloud Drive connector, and the paired iPhone exposes no file or iCloud Drive commands. A full inventory is only possible through a user-driven step (see "Exact next step" below).

## 1. Is there an iCloud connector?

**No.**

- `muse.connector_search` for "icloud" returned **no matches**. "iCloud Drive" only matched Google Drive.
- `/opt/hatch/connectors/` contains no iCloud entry. The only Apple connectors are Apple Health (`apple_healthkit`) and Apple Music (`apple_music`).
- `~/workspace/custom-connectors/` contains only `custom.google-maps-tiles` — nothing for iCloud.
- A grep across all connector docs finds "iCloud" only in the **IMAP Email** connector (`imap_email`, alias `icloud-mail`).

### What the IMAP connector does cover: iCloud Mail only

- It reads/sends mail for providers exposing IMAP/SMTP with an app-specific password, including iCloud Mail. Setup is through the secure connector form; Apple requires two-factor authentication before an app-specific password can be generated at account.apple.com.
- It does **not** touch iCloud Drive files, iCloud Photos, Notes, or any other iCloud data. Mail attachments (up to 25 MiB per message) are the only files it can reach, and only if they were emailed.

### Why no connector exists

Apple publishes no OAuth REST API for iCloud Drive (confirmed by web search, 2026-11-28). Unlike Google Drive, OneDrive, Dropbox, and Box — all of which have APIs and Muse connectors — iCloud Drive can only be reached by software running on a device that already syncs it (the Files app on iPhone, the iCloud Drive folder on a Mac/PC), or through Apple's own web app at icloud.com. Third-party tools that claim iCloud Drive access use unofficial libraries (e.g. pyicloud) or Apple's web endpoints with the user's Apple ID password + 2FA code; there is no supported server-side route, and any such route would need the user's live credentials and 2FA approval each session.

## 2. What the paired iPhone can expose

**Device:** iPhone 11 (iPhone12,1), device_id `fa5824ba-7b69-4bbf-bdb7-e458b356cda7`, online as of 2026-11-28 13:25 UTC. Checked via `device.list` + `device.describe` this session.

- **65 commands, none of them file-related.** The full command list covers: alarms, timers, Bluetooth scan, calendar, contacts, HomeKit, location/geofences, Apple Music, messages draft, reminders, and subscriptions.
- **Data sources:** calendar, contacts, health, location, reminders only. All permissions granted.
- **No Files app / iCloud Drive / local-storage command exists.** iOS exposes to Muse only calendar, contacts, health, location, reminders, and photos permission — not the filesystem. This matches the 2026-11-27 record: "Muse cannot search the iPhone's local storage from here; iOS exposes only calendar/contacts/health/location/reminders/photos."
- The `device-data` skill likewise covers only cached contacts and calendar events — no files.

So the phone cannot be used as a pipe into iCloud Drive either.

## 3. What was already tried (2026-11-27)

A targeted iCloud Drive search **was** done once, via a live browser task — not a connector:

- Signed in to https://www.icloud.com/iclouddrive as **beverlyat@icloud.com**, with a 2FA code the user supplied from his device. "Not Now" was chosen on Apple's "Trust this browser?" prompt (no trust setting changed). The search was read-only — nothing downloaded, moved, deleted, or changed.
- It searched for two specific filenames only (`search.sqlite3`, `googleanalytics-v3.sql`): **0 results** for both. A broader "sqlite" search returned only 5 items: a "sqlite" folder (iCloud Drive > Downloads > Tri-State PTDT > Window 11 version > TSM-Windows-Install-0.2.1 > tools > sqlite, containing only a sqlite-tools zip) plus SQLite 3.53.0400 zips.
- **No full inventory of iCloud Drive was ever done** — only those targeted filename searches. The contents of his iCloud Drive as a whole are unknown to Muse.
- The user's iCloud addresses on file: beverlyat@icloud.com and atphobia22@icloud.com (both verified as his via Muse Mail, 2026-11-26). Which Apple ID actually holds his iCloud Drive files is not recorded — the 2026-11-27 search used beverlyat@icloud.com.
- A pasted "iPhone 11 forensic investigation" guide (2026-11-27) proposed on-device searching via the Files app, Analytics Data/sysdiagnose export, and the App Privacy Report. Its own conclusion: no verified jailbreak/root for that firmware, and no step in it is recorded as done. It is a plan only, not access.

## 4. What IS accessible for the John-John collection (no user step needed)

- **Google Drive — connected.** Muse has a working Google Drive connector and has already searched it (e.g. 2026-11-27: only `posey_evidence_staging.sqlite` found for that query). A full Drive inventory can be done directly.
- **GitHub — connected.** The John-John repo itself (https://github.com/ATphobia22/John-John.git) and his other repos can be inventoried directly.
- **Workspace uploads — already here.** `~/workspace/user/files/` holds hundreds of files he has already shared into chat (uploads, photos, PDFs, zips). These can be inventoried directly.
- **iCloud Mail — connectable, mail only.** Via the IMAP connector with an app-specific password the user generates; useful only for emailed attachments, not Drive files.

## 5. Exact next step for a complete iCloud inventory

Muse cannot pull iCloud Drive on its own. One of these user-driven routes is required — in order of practicality:

### Option A (recommended): Move/copy from iCloud Drive to Google Drive on the iPhone
1. On the iPhone, open the **Files** app → **iCloud Drive**.
2. Select the folders/files to include (or select all), tap Share / Move, and copy them into **Google Drive** (Files app → Browse → Google Drive, if the Drive app is installed and signed in).
3. Tell Muse it's done. Muse then inventories Google Drive directly with its connected connector — no passwords, no 2FA, no browser sign-in.
4. Note: files stored as "Optimize Storage" placeholders download on access; very large folders may take a while to copy.

### Option B: Share files/folders straight into this chat
1. In the Files app → iCloud Drive, select files/folders and share them to Muse (or upload them here).
2. They land in `~/workspace/user/files/` and Muse inventories them directly.
3. Best for a bounded set of folders; impractical for a very large Drive in one go.

### Option C: Browser sign-in to icloud.com (Muse-driven, needs the user live)
1. The parent agent dispatches a live browser task to https://www.icloud.com/iclouddrive.
2. The user signs in with his Apple ID in the browser and approves the 2FA prompt on his iPhone (same as the 2026-11-27 session, which used beverlyat@icloud.com).
3. The browser task browses/downloads the Drive listing folder by folder and reports it back. This works but is slow, manual, and session-bound: Apple may ask for 2FA again, "Trust this browser" should be answered "Not Now" unless he wants the session persisted, and large folders must be downloaded in chunks (icloud.com web uploads/downloads cap at 10 GB per file).
4. No password is ever pasted into chat — sign-in happens in the browser only.

### Option D: Email the files to Muse
Send/forward files as attachments from an iCloud address (beverlyat@icloud.com or atphobia22@icloud.com) to Muse Mail. Practical only for a small number of files (25 MiB per message via IMAP; Muse Mail limits apply).

## 6. Caveats for "leave nothing out"

- **Completeness cannot be verified from Muse's side.** Even with Option A/B/C, Muse can only inventory what the user selects or what the browser session reaches. Files in app-specific iCloud containers (e.g. Pages/Numbers/Keynote private data, third-party apps that store in iCloud without exposing files to Drive), Recently Deleted items, and files under a *different* Apple ID would not appear unless explicitly included.
- **Ask which Apple ID holds the files** if there is any doubt (beverlyat@icloud.com was used in 2026-11-27; atphobia22@icloud.com is also his).
- **Do not ask for his Apple ID password, and do not use unofficial pyicloud-style tools with his credentials** without his explicit go-ahead in plain words — that would mean handing his Apple ID password + 2FA to an unofficial client, with account-lock risk. The browser route (Option C) keeps sign-in inside Apple's own pages.
- **Advanced Data Protection:** if enabled on his account, iCloud Drive is end-to-end encrypted and no third-party tool can read file contents at all — only Apple-signed-in devices and icloud.com can. (Not verified whether ADP is on for his account.)

## Bottom line

| Source | Direct Muse access? |
|---|---|
| iCloud Drive | **No** — no connector, no public API, no iPhone file command |
| iCloud Mail | Yes, via IMAP connector + user-generated app-specific password (mail only) |
| iPhone local storage | No — iOS exposes only calendar/contacts/health/location/reminders/photos |
| Google Drive | **Yes** — connected connector |
| GitHub (incl. John-John repo) | **Yes** — connected connector |
| Files already uploaded to chat | **Yes** — in `~/workspace/user/files/` |

**Recommended next step:** ask Anthony to copy his iCloud Drive folders into Google Drive from the Files app on his iPhone (Option A), or share them into chat (Option B). Until he does, the iCloud portion of "everything, leave nothing out" cannot be inventoried — only the Drive, GitHub, and already-uploaded portions can.
