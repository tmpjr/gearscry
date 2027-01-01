# Plan: gearscry web app

Status: proposed, 2026-12-31.

## Goal

Choose a game version, enter a character (or paste an armory link), see gear,
stats and talents, and compare items. No accounts and no database.

## Decisions

| Area | Choice | Why |
|---|---|---|
| Frontend | React, TypeScript, Vite | Builds to static files |
| UI | Tailwind CSS and shadcn/ui | Accessible select, combobox, card and table components that you own and can restyle |
| Data fetching | TanStack Query | Caching, loading and error states |
| Backend | Python 3.15, FastAPI, Mangum | Typed responses; runs locally and on Lambda |
| Hosting | S3 and CloudFront | Static site |
| API | API Gateway HTTP API and Lambda (arm64) | Costs nothing when idle |
| Data source | Official Battle.net API | Permitted, unlike reading web pages |
| Infrastructure | AWS SAM | One template for both halves |
| CI/CD | GitHub Actions with an AWS OIDC role | No long-lived AWS keys |

If a dependency does not support Python 3.15 yet, use 3.14.

## Why a backend is needed

- The armory page sends no CORS header, so a browser on another site cannot read it.
- The Battle.net client secret must stay on a server.

## Why the official API

The [Blizzard API terms](https://www.blizzard.com/en-us/legal/a2989b50-5f16-43b1-abec-2ae17cc09dd6/blizzard-developer-api-terms-of-use)
forbid scraping outside the API. The current CLI reads armory pages, which is a
bigger problem for a public website than for a personal script.

Obligations that shape the app:

- Refresh or delete stored data within 30 days.
- Name Blizzard as the data source, without implying endorsement.
- No paid features, charges or donation prompts.
- No Blizzard trademarks in the app name or URL.
- 36,000 API calls per hour.

## Architecture

    Browser --> CloudFront --+--> S3 (React build)
                             +--> /api/* --> API Gateway --> Lambda (FastAPI)
                                                               +--> Battle.net API

One domain for site and API, so no CORS setup. The client ID and secret live in
SSM Parameter Store.

## API

| Route | Returns |
|---|---|
| `GET /api/character?game=&region=&realm=&name=` | Gear, stats, talents |
| `GET /api/realms?game=&region=` | Realm list for the picker |
| `GET /api/items/search?game=&q=` | Item matches |
| `GET /api/items/{id}?game=` | Item stats |

The response shape follows the current JSON export. Comparison runs in the
browser. Saved character and gear history move to `localStorage`, with a 30-day
expiry on stored character data.

## Layout

    backend/    FastAPI app, Battle.net client, tests
    frontend/   Vite React app
    infra/      SAM template
    armory.py   CLI and Claude skill, unchanged

## Phases

Each is one or more `feature/*` branches with a PR into `dev`.

0. **Prove the data.** Register a Battle.net API client. For all five versions,
   fetch one character's equipment, stats and talents, and look up its items.
   Stop and revisit the design if a version fails.
1. **Backend.** Token handling, the routes above, tests against saved responses.
2. **Frontend.** Version picker, character form, link paste, gear view,
   shareable URLs. Mobile first.
3. **Compare.** Item search and side-by-side differences.
4. **Deploy.** SAM stack, HTTPS, custom domain, GitHub Actions, API throttling,
   a budget alert, privacy and attribution text.

## Risks

From a [community report](https://us.forums.blizzard.com/en/blizzard/t/wow-forever-api-what-works-so-far-plus-a-ts-client/60334)
(no Blizzard reply; Forever API undocumented), not yet tested here:

- Forever equipment, statistics and specializations work with `profile-forever-{region}`.
- Characters appear only from level 10, after logging out.
- **Many Forever items are missing from the item API** (about half in two
  samples), and item search is unreliable. Comparison may not work for Forever.
  Options: compare only items the API returns, or let users enter stats by hand.

Using Wowhead from the website is not planned: its terms have not been checked.

## Cost

Approximate us-east-1 monthly cost at hobby traffic, excluding the domain.

| Option | Monthly | Notes |
|---|---|---|
| S3, CloudFront, Lambda | about $0 to $2 | Within the CloudFront and Lambda free allowances |
| Fargate with a load balancer | about $35 | Smallest ARM task $7, load balancer $16 or more, public IPv4 $11 |

**Use Lambda.** Fargate becomes worth another look with steady heavy traffic or
long-running requests. FastAPI keeps that move easy.

Sources: [Lambda](https://aws.amazon.com/lambda/pricing/),
[CloudFront](https://aws.amazon.com/cloudfront/pricing/),
[Fargate](https://aws.amazon.com/fargate/pricing/),
[load balancer](https://aws.amazon.com/elasticloadbalancing/pricing/),
[IPv4](https://aws.amazon.com/vpc/pricing/).

## Not in the first version

Accounts, AI upgrade advice (adds per-request cost), dungeon and quest upgrade
suggestions.

## Needed from you

- A Battle.net developer client (phase 0). Keep the secret out of git and chat.
- The AWS account and domain to use.
