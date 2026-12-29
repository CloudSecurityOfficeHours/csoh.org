# Fetch Zoom Transcript

Pulls the VTT transcript of a CSOH meeting from your Zoom cloud recording, ready to hand to Claude (or another summarizer) for turning into a [`meetings.html`](../meetings.html) entry via [`add_meeting.py`](add_meeting.py).

This is the by-hand route to a recap, and no workflow runs it. The weekly publish workflow builds recaps from Zoom's own AI Companion summaries instead: see [BACKFILL_ZOOM_SUMMARIES_README.md](BACKFILL_ZOOM_SUMMARIES_README.md), which also compares the two tools. `backfill_zoom_summaries.py` imports this script for its Zoom sign-in and file-handling code, so a change to those functions here changes the weekly run too.

## One-time setup

### 1. Create the Server-to-Server OAuth app

1. Go to <https://marketplace.zoom.us/develop/create> → **Build App** → **Server-to-Server OAuth**.
2. Give it a name (e.g. `CSOH Transcript Fetcher`).
3. Under **App Credentials** note the **Account ID**, **Client ID**, and **Client Secret**.
4. Under **Scopes**, add (minimum). Zoom migrated to granular scopes - use these exact names:
   - `cloud_recording:read:list_user_recordings` - list a user's cloud recordings (VTT transcripts tied to recordings)
   - `cloud_recording:read:recording` - read a specific recording's metadata/files
   - `user:read:user` - identify "me" (may show as `user:read` in older UIs)
   - `meeting:read:list_summaries:admin` - list AI Companion meeting summaries across the account (optional, needed only for summary backfill)
   - `meeting:read:list_meetings:admin` - list past meetings across the account (optional, pairs with the above)
   - `meeting:read:summary:admin` - fetch the full text of a meeting summary (optional, needed only for summary backfill)
5. Under **Activation**, click **Activate your app**.

### 2. Store the credentials

Create a file named `.env` at the repo root with the three values from the app's credentials page:

```
ZOOM_ACCOUNT_ID=your-account-id
ZOOM_CLIENT_ID=your-client-id
ZOOM_CLIENT_SECRET=your-client-secret
```

`.env` is gitignored. Don't commit it. The script reads only these three keys from the file, and a variable already set in your shell wins over the file.

### 3. Confirm Zoom has cloud recording + auto-transcription enabled

On Zoom → Settings → Recording:

- **Cloud recording** → on
- **Audio transcript** → on (this is what generates the VTT this tool downloads)

Transcripts appear a few minutes to a few hours after the meeting ends, not instantly.

## Usage

### List what's available

```bash
python3 tools/fetch_zoom_transcript.py --list
```

Shows every recording in the last 14 days, whether it has a transcript, duration, and meeting ID.

### Fetch the most recent one

```bash
python3 tools/fetch_zoom_transcript.py --last
```

Downloads to `/tmp/csoh-transcripts/csoh-YYYY-MM-DD-transcript.vtt` and prints `OUTPUT=…` + meeting metadata. Read the path from the `OUTPUT=` line.

A transcript is everything said on the call, with speakers' names. The script creates `/tmp/csoh-transcripts/` readable by you alone (mode 0700) and writes the file with mode 0600. If something else already sits at that path (a symlink, a file, a directory owned by another user) the script stops and says so: remove it and run again.

### Fetch a specific date

```bash
python3 tools/fetch_zoom_transcript.py --date 2026-04-24
```

### Other flags

- `--days-back N` - widen the search window (default 14).
- `--months-back N`: search N months back instead. When it is given, `--days-back` is ignored.
- `--csoh-only`: keep only recordings that started on a Friday near the session's start time in US/Pacific. It applies to `--list`, `--last` and `--date`.
- `--target-hour H`: the Pacific hour that `--csoh-only` looks for (default 7).
- `--hour-slack M`: how many minutes either side of `--target-hour` still count (default 45).
- `--output /path/to/file.vtt`: override the output path. The file is still written with mode 0600, and anything already at that path is replaced, not written through.
- `--self-test`: check the credential, redirect and file rules against planted cases. Contacts nothing.
- `--user-id SOMEONE` - fetch a different user's recordings. Default `me` uses the S2S app's owner, i.e. **the Zoom account that created the app**.
- `--env-file /path/to/.env` - use a non-default `.env` location.

## End-to-end workflow (Saturday morning)

Inside a Claude Code session, just say something like:

> Pull last Friday's Zoom transcript and publish it to meetings.html.

Claude runs:

1. `python3 tools/fetch_zoom_transcript.py --last` → VTT file + meeting metadata.
2. Reads the VTT.
3. Writes a CSOH-style markdown recap (Quick recap + topic sections) to `/tmp/csoh-YYYY-MM-DD.md`.
4. Proposes `--tag` values from the existing tag vocabulary and runs `python3 tools/add_meeting.py /tmp/csoh-YYYY-MM-DD.md --tag …`.
5. Shows you the diff for review before commit.

If you prefer to run it by hand, stop after step 1 and paste the VTT into a chat for summarization.

## Where the credentials go

The client secret and the access token are sent only over https, and only to `zoom.us` or a host under it. If Zoom answers a download with a redirect to another host, the redirect is followed without the `Authorization` header; a redirect to plain http is refused.

## Troubleshooting

| Problem | Cause / Fix |
|---|---|
| `Missing env vars: ZOOM_*` | `.env` not present at repo root, or values blank. Create it as step 2 of the one-time setup shows. |
| `Zoom OAuth failed: HTTP 400 invalid_request` | Account ID, Client ID, or Client Secret mismatch. Copy-paste from the app settings page again. |
| `Zoom OAuth failed: HTTP 400 unsupported_grant_type` | The app isn't **activated**. Go back to the Zoom Marketplace app settings and click Activate. |
| `HTTP 403` on recordings list | Missing scope. Add the recording scopes listed in step 1 of the one-time setup to the app and re-activate. |
| `No recording with a transcript found for YYYY-MM-DD` | Either the meeting wasn't cloud-recorded, transcription is off, or Zoom hasn't finished processing it. Try again later or run `--list` to see what's actually available. |
| `Refusing to send Zoom credentials to ...` | The API returned a download address that is not https on `zoom.us`. The token was not sent. Run `--list` and try again; if it repeats, the response is wrong, not your setup. |
| `... exists and is not a directory owned by this user` | Something other than your own directory is at `/tmp/csoh-transcripts` (or `/tmp/csoh-backfill`). Remove it and run again. |
| `Selected meeting has no transcript file` | Transcription toggle was off for that specific meeting. Nothing to do retroactively - Zoom only transcribes during recording. |

## Requirements

- [Python version and how tools are run](README.md#running-the-tools)
- Standard library only, so there is nothing to `pip install`
- A Zoom plan that supports cloud recording and audio transcription (Pro or higher)
