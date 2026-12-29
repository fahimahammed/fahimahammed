<!-- shataranji-guide -->
# Shataranji profile

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="preview/header-dark.svg" />
  <img src="preview/header-light.svg" width="100%" alt="A woven rug that reads Your Name, Backend Developer" />
</picture>

Turn your GitHub profile into shataranji, the handwoven rugs of Rangpur, Bangladesh. Clone it, fill in one file, and push. GitHub draws the rest and updates it twice a day.

See it live on [@fahimahammed](https://github.com/fahimahammed).

## Set it up

You need a **public, empty** repo with the same name as your username, such as `rahim/rahim`. [Create it here](https://github.com/new) and don't tick any of the boxes. If you already have a profile README, use [the one-file way](#already-have-a-profile-readme) instead.

**1. Clone the template.** Use your own username in place of `USERNAME`, here and in step 3.

```bash
git clone --single-branch -b template https://github.com/fahimahammed/fahimahammed.git USERNAME
cd USERNAME
```

**2. Open `config.json` and put in your details.**

```json
{
  "name": "Your Name",
  "role": "Designation",
  "about": "I build fast, reliable APIs for small businesses.",
  "timezone": "Asia/Dhaka",
  "links": {
    "Portfolio": "https://example.com",
    "LinkedIn": "https://www.linkedin.com/in/USERNAME",
    "Email": "you@example.com"
  },
  "stack": {
    "Frontend": ["TypeScript", "React", "Next.js"],
    "Backend": ["Node.js", "Express", "PostgreSQL"],
    "Tools": ["Docker", "Git", "GitHub"]
  }
}
```

**3. Push it to your profile repo.**

```bash
git branch -m main
git remote set-url origin https://github.com/USERNAME/USERNAME.git
git add -A
git commit -m "Set up my profile"
git push -u origin main
```

That's it. In a minute or two this guide is replaced by your own profile. You can follow the run in the **Actions** tab.

**To change something later,** edit `config.json` on GitHub and commit. Your profile redraws itself.

## What goes in config.json

Leave out anything you don't want.

| Option | What to write |
| :-- | :-- |
| `name` | Your name in Latin letters. Without it, the name on your GitHub profile is used. |
| `role` | A short line under your name. |
| `about` | A few words about you. Markdown works. |
| `timezone` | Your timezone, such as `Asia/Dhaka`. It decides which day the motif shows as today. Without it, UTC is used. |
| `links` | A button for each link. Empty ones are skipped. |
| `stack` | Your tools in groups. Three groups fit side by side. |
| `sections` | Only the sections you want, such as `["header", "stack", "motif"]`. |

Logos come from [Simple Icons](https://simpleicons.org). A tool without a logo shows its initials.

## What you get

| Section | What it shows |
| :-- | :-- |
| `header` | Your name and role, woven in when the page loads |
| `about` | Your introduction and link buttons |
| `stack` | Your tools as tiles, coloured by group |
| `activity` | Your year on GitHub, streaks, total contributions and stars |
| `motif` | Today's pattern, richer on busier days, with the six days before it |
| `languages` | Your top languages by commit, from public repos |
| `visitors` | A rug that visitors sign with their own tile |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="preview/stack-dark.svg" />
  <img src="preview/stack-light.svg" width="100%" alt="Example tech stack rug" />
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="preview/year-dark.svg" />
  <img src="preview/year-light.svg" width="100%" alt="Example contribution rug with streaks and totals" />
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="preview/motif-dark.svg" />
  <img src="preview/motif-light.svg" width="100%" alt="Example motif of the day" />
</picture>

## Already have a profile README?

Keep it, and add the rugs around what you wrote. There is nothing to clone. In your profile repo, choose **Add file**, then **Create new file**. Name it `.github/workflows/rug.yml`, paste this in, and change the name, role, timezone and stack:

```yaml
name: Profile rug

on:
  schedule:
    - cron: "5 0,12 * * *"    # 12 AM and 12 PM, in UTC
  workflow_dispatch:          # the "Run workflow" button
  issues:
    types: [opened]           # a visitor signs the rug

permissions:
  contents: write
  issues: write

jobs:
  rug:
    if: github.event_name != 'issues' || startsWith(github.event.issue.title, 'weave:')
    runs-on: ubuntu-latest
    concurrency:
      group: profile-rug
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.repository.default_branch }}
      - uses: fahimahammed/fahimahammed@template
        with:
          # Change these four
          name: Your Name
          role: Backend Developer
          timezone: UTC
          stack: |
            Frontend: TypeScript, React, Next.js, Tailwind
            Backend: Node.js, Express, PostgreSQL, Redis
            Tools: Docker, Git, GitHub, VS Code
```

Commit it, open the **Actions** tab, choose **Profile rug** and press **Run workflow**.

## Good to know

- **Add your own text** to the README anywhere outside the `<!-- rug:... -->` markers. You can also move a whole block, markers included, to change the order.
- **Update at your own midnight and noon** by changing the `cron` line in `.github/workflows/rug.yml`, which is always in UTC. For Dhaka (UTC+6), use `5 6,18 * * *`. Runs can start a little late.
- **Remove a visitor** by deleting their entry in `rug/visitors.json`. The tile goes away on the next run.
- **Visitors sign by opening an issue**, so you may get a notification for each one. Use `sections` without `visitors` if you don't want that.
- **If a run fails**, open it in the **Actions** tab. The error says what to fix, such as a missing comma in `config.json`.
- **If a run can't push**, open **Settings**, then **Actions**, then **General**, and allow **Read and write permissions** for workflows.

## License

[MIT](LICENSE)
