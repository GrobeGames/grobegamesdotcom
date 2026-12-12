---
name: grobe-release
description: How a change to grobegames.com gets pushed, merged and goes live (this repo, GrobeGames/grobegamesdotcom, served by GitHub Pages). Use this skill whenever the user asks to push, merge, ship, release, deploy, publish or "make live" a website change, asks whether a change is live yet, or a pull request's checks show red, even if they only say "push it", "merge it", "ship it" or "put it on the site". It covers the go-ahead to get, the branch and pull request, which checks matter (Cloudflare's "Workers Builds" check always fails on pull request branches), merging, confirming the deploy, and the report.
---

# Releasing a grobegames.com change

The site goes live about a minute after main changes. Every change reaches main through a pull request,
merged with a merge commit. Follow the steps below, then finish with the report.

## First: get a clear go-ahead for this merge

Merging to main is outward-facing: the change goes live at once. Only the owner's words about that
change count as the go-ahead: "merge it", "push it live", "ship it". A yes to a different question
("yes, put the smiles back") is not one. The session's permission check blocks a merge without that
go-ahead, and the owner then has to approve the exact command, so ask plainly. Put the question in its
own line, and name the pull request and its effect:

> Merge pull request #18 into main? It goes live on grobegames.com about a minute later.

Pushing to a `claude/...` branch and opening a pull request need no go-ahead. Neither changes the site.

## How the site is served

- The `CNAME` file points grobegames.com at GitHub Pages. GitHub's built-in "pages build and deployment"
  job publishes every push to main.
- Cloudflare also builds each push: "Cloudflare Pages", and a Worker called `grobegamesdotcomtwo`.
- The repo is public, so commit no personal names, email addresses or private details.
- **Main moves on its own.** An Instagram publisher commits `social: host media for ...` to main often.
  A working branch is usually behind, which is fine: those commits only add files under `social/`.

## Steps

1. Work on the session's `claude/...` branch. If its last pull request has merged, bring it up to date
   first: `git fetch origin main && git merge --ff-only origin/main`.
2. Commit, then catch up with main: `git fetch origin main && git merge --no-edit origin/main`.
   Merge, never rebase: the branch's earlier commits are already in merged pull requests.
3. Push the branch and open the pull request. The repo has no PR template. Write a short body: what
   changes, how it was checked, and the attribution lines.
   ```bash
   gh api repos/GrobeGames/grobegamesdotcom/pulls -f title="..." -f head=<branch> -f base=main -F body=@pr.md --jq .html_url
   ```
4. Read the checks on the branch's last commit:
   ```bash
   gh api repos/GrobeGames/grobegamesdotcom/commits/<sha>/check-runs --jq '.check_runs[] | "\(.name): \(.status)/\(.conclusion)"'
   ```
   - **Cloudflare Pages** must succeed. If it fails, the change broke something: stop and fix it.
   - **Workers Builds: grobegamesdotcomtwo** fails on every pull request branch and has done so since at
     least PR #8. It isn't caused by the change, and it passes on main. Don't let it block a merge, but do
     mention it in the report, so a red cross doesn't worry anyone.
   - The pull request should merge cleanly: `gh api repos/GrobeGames/grobegamesdotcom/pulls/<n> --jq .mergeable_state`
     says `clean` (`unstable` only reflects the Workers check).
5. With the go-ahead, merge with a merge commit, as every earlier pull request was:
   ```bash
   R=GrobeGames/grobegamesdotcom; gh api -X PUT repos/$R/pulls/<n>/merge -f merge_method=merge -f sha=$(gh api repos/$R/pulls/<n> --jq .head.sha) -f commit_title="Merge pull request #<n> from GrobeGames/<branch>" -f commit_message="<one line>" --jq '{merged, sha: .sha[0:7]}'
   ```
6. Confirm the deploy. Cloud sessions can't load grobegames.com (the network proxy refuses it), so
   check through GitHub. The Pages run for the merge commit should end `completed/success`, and every
   check on the merge commit should pass, the Workers one included:
   ```bash
   gh api "repos/GrobeGames/grobegamesdotcom/actions/runs?branch=main&per_page=3" --jq '.workflow_runs[] | "\(.head_sha[0:7]) \(.status)/\(.conclusion)"'
   gh api repos/GrobeGames/grobegamesdotcom/commits/<merge-sha>/check-runs --jq '.check_runs[] | "\(.name): \(.conclusion)"'
   ```
7. Bring the local branch up to date (step 1), ready for the next change.

## Cloud-session gotchas

- `gh pr ...` and anything else that uses GraphQL is refused. Use `gh api` REST calls, as above.
- `git fetch --depth=1 origin <branch>` makes that commit a shallow boundary, and ancestor checks then
  fail even when the history is fine. Run `git fetch --unshallow origin` first.
- A push can print "RPC failed; curl 56 Connection reset" yet still succeed. Check with
  `gh api repos/GrobeGames/grobegamesdotcom/branches/<branch> --jq .commit.sha` before retrying.

## Report to the owner

Keep it short and lead with the answer:

- What is live now, with the pull request link, and a reminder to hard refresh grobegames.com if it
  still shows the old version.
- How the deploy was checked: the Pages run and the checks on the merge commit. Mention the Workers
  check on the branch if it showed red.
- Anything not live yet, such as a merge waiting for the owner's approval.

Other Grobe Games repos keep their own release steps in their `CLAUDE.md`.
