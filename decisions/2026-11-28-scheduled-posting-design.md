# scheduled posting through a GitHub Actions queue

- **Date:** 2026-11-28
- **Requested by:** project owner
- **Area:** process

## Feedback

Share finished shorts on a schedule to TikTok, Instagram and other social media, in a way that
can be extended, with users scheduling by talking to the app while their computers are closed.
The owner then asked for a free, open-source tool, then tried Postiz running locally, and
finally chose GitHub Actions: a scheduled workflow that pulls what we want to share from a
place we define and publishes it.

## Decision

**The queue is GitHub issues; the clock is a scheduled GitHub Actions workflow.** No laptop or
server has to be on, and it costs nothing (Actions minutes are free on public repos).

1. `touro-shorts schedule <edit> <time> <channels> [--yes]` (on a user's machine, `publish.py`):
   - Without `--yes`, it only prints the plan. Claude shows it to the user and adds `--yes`
     only after they confirm: a post is public.
   - It uploads the latest render to a **private draft release** (visible to repo members only,
     never committed). It then opens an issue labelled `scheduled`, with the plan as JSON:
     time (UTC), channels, caption, release, video.
   - The caption comes from the edit's `"post": {"caption": "..."}` (1..2200 characters).
2. `.github/workflows/publish.yml` runs every 15 minutes and calls `touro-shorts publish`. It posts
   every due plan, comments the result, and relabels the issue `posted` (and closes it) or
   `failed`.
3. **Cancel** by closing the issue. **Change** by closing it and scheduling again.

**Safe by construction:**
- **Never twice:** the workflow never retries, and a partly failed post becomes `failed` for a
  person to look at. A concurrency group stops two runs from overlapping.
- **Only the repo's people:** the repo is public, so an issue counts only when its author is the
  owner, a member or a collaborator.
- **Time:** it must name its time zone and lie in the future.
- **Keys:** they are GitHub Actions secrets. Errors on the public issue never include them, and
  the Instagram token is sent in headers, never in a URL.

**Platforms (extendable):** a platform is one function in `publish.PLATFORMS`: (video, caption)
→ post id.
- **Instagram (built):**
  - It creates a Reels container and uploads the file's bytes directly (Meta's resumable
    upload), so no public video link or storage service is needed. It then waits for
    processing and publishes.
  - It needs a professional Instagram account linked to a Facebook Page, and a Meta app.
  - Secrets: `IG_USER_ID`, and `IG_ACCESS_TOKEN` from a Meta Business system user (it doesn't
    expire, so nothing has to rotate it).
- **TikTok (next, not built):** the same pattern with the Content Posting API (direct post, file
  upload, so no verified domain). Two things are needed first:
  1. **A TikTok developer app**, and its review before posts can be public. Unreviewed apps
     post privately only.
  2. **A way to store its rotating login.** TikTok's access token lasts 24 hours and its
     refresh token can change, so the workflow must store the new one. That needs a
     fine-grained token allowed to update repo secrets, a decision of its own.

**Known limits:**
- **Late or missed runs:** GitHub runs scheduled workflows late under load (minutes,
  occasionally more) and may drop a run; the next run posts anything overdue.
- **Inactive repos:** scheduled workflows switch off after 60 days without repo activity.
- **Public queue:** on the public repo, the queue issues, and so the captions and times, are
  visible before posting. The videos are not.

**Considered and rejected:**
- **Postiz** (open source), run locally from `deploy/postiz/`: built first, then replaced. It
  posts only while the laptop is on, Instagram and TikTok need its media on a public link, and
  GitHub Actions can't reach it.
- **A paid posting service** (Buffer, Ayrshare): not free.
- **A Claude Code routine as the clock:** a research preview; Actions already runs our CI.

**Sources:**
- [Instagram resumable upload](https://developers.facebook.com/documentation/instagram-platform/content-publishing/resumable-uploads)
- [Instagram content publishing](https://developers.facebook.com/docs/instagram-platform/content-publishing/)
- [TikTok content sharing guidelines](https://developers.tiktok.com/doc/content-sharing-guidelines)
- [GitHub Actions scheduled runs (community)](https://github.com/orgs/community/discussions/185355)
- [Postiz](https://github.com/gitroomhq/postiz-app)
