# Editing and running your profile

## What you edit, and what is automatic

| You edit | Fetched automatically (never type these) |
|---|---|
| `profile-config.json` | avatar, pinned repos and their order, descriptions, topics, languages, stars, followers, repo count, contributions, commits, pull requests, streaks, LeetCode numbers |
| Any text in `README.md` **outside** the `SYNC` markers | Everything **between** `<!--SYNC:x:START-->` and `<!--SYNC:x:END-->` |

Don't edit `assets/generated/`; it is redrawn on every sync.

## Deploy (once)

With git, from the folder where you unzipped the package (`yg-profile`):

```bash
git clone https://github.com/Yami-gaur04/Yami-gaur04.git
cp -R yg-profile/. Yami-gaur04/
cd Yami-gaur04
git rm --ignore-unmatch profile.json assets/cover.svg assets/stats.svg assets/shooter.svg
git add -A
git commit -m "New comic profile"
git pull --rebase && git push
```

Without git: on the repo page use **Add file → Upload files** and drag in everything except `.github`.
Then open `.github/workflows/profile.yml`, click the pencil, paste the new file's contents and commit.
Do the workflow **last**, so the first sync sees all the new files. Delete the four old files listed above.

Then:
1. **Actions → Update profile → Run workflow**.
2. Wait for the green tick and reload your profile.
3. If the push step says permission denied: **Settings → Actions → General → Workflow permissions → Read and write**.

No secret is needed. GitHub provides `GITHUB_TOKEN` to the workflow.

## When things update

| Change | How it reaches the profile |
|---|---|
| Edit config, scripts or workflow | Sync starts on push |
| Someone stars the profile repo | Sync starts on that event |
| Pin, unpin, reorder, commits, new repo, description or topics, followers, stars elsewhere, new avatar | Next scheduled sync (every 6 hours), or **Run workflow** |
| Small round avatar above the Connect buttons | Loaded from `github.com/Yami-gaur04.png`, so it follows GitHub's image cache and needs no sync |

Nothing here is real time. GitHub can start scheduled runs late, and its image cache can take a few more minutes.
GitHub pauses schedules in a public repo after 60 days with no repository activity. Re-enable it under **Actions**.
A sync that finds no changes makes no commit.

## Common edits (`profile-config.json`)

- **Name, headline, tagline, speech bubble, introduction:** the fields of the same name.
- **Highlights, scrolling banner:** `highlights`, `ticker`.
- **Current cards:** `interests` (`label`, `title`, `text`).
- **Skills:** add to a group or add a group under `skills`. Unknown names get a spark mark instead of a logo.
- **Links:** `links`.
- **Colours:** set `theme` to `comic` or `portfolio` (your website's colours), or edit `themes`.
- **Animation:** `animation.enabled`, `rocket_seconds`, `ticker_seconds`.
- **Repos to keep out of the no-pins fallback:** `hide_repos`. Pinned repos always show.

Keep the JSON valid: double quotes, no trailing commas.

## Project cards

- Cards follow your **pinned** repos (up to 6). With nothing pinned, the 4 most recently pushed are shown.
- Description: the repo's **About** text, or else the first paragraph of its README.
- Tech stack: repo languages and topics, so add topics to get chips like FastAPI.
- Picture: the repo's custom **Social preview** (repo Settings). Without one you get a comic panel.
- Card titles are the repository names.

## Stats and privacy

- Only public data is meant to be shown. Private contributions count only if you turn on
  **Include private contributions** in your profile settings.
- Streaks are calculated from the last year of the contribution calendar.
- LeetCode uses an unofficial endpoint. If it fails, the last good numbers stay. "Verified" appears only
  when LeetCode itself returns the 50-day badge.

## Optional

**A different token.** If a run shows that pins or contributions can't be read with the built-in token,
create a fine-grained token with read-only access to public repositories and save it as the repository
secret `PROFILE_TOKEN`. Never paste a token into a file.

**Sync right after pushing to another repo.** Add a workflow there that calls
`gh api repos/Yami-gaur04/Yami-gaur04/dispatches -f event_type=profile-sync`
with `GH_TOKEN` set from a secret holding a token that has Contents write access to the profile repo only.

## If a sync fails

The old profile stays as it is. Open the failed run under **Actions** and read the last lines.

Local check (no network): `python3 scripts/test_sync.py`
