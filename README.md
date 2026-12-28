# Shataranji profile

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="preview/header-dark.svg" />
  <img src="preview/header-light.svg" width="100%" alt="A woven rug that reads Your Name, Backend Developer" />
</picture>

Turn your GitHub profile into shataranji, the handwoven rugs of Rangpur, Bangladesh. You add one file, and GitHub does the rest. There is nothing to install.

See it live on [@fahimahammed](https://github.com/fahimahammed).

## Set it up

1. **Open your profile repo.** It is the public repo with the same name as your username, such as `rahim/rahim`. If you don't have one, [create it](https://github.com/new) and tick **Add a README file**.
2. **Add one file.** Choose **Add file**, then **Create new file**. Name it `.github/workflows/rug.yml`, paste this in, and change the name, role and stack:

```yaml
name: Profile rug

on:
  schedule:
    - cron: "23 0 * * *"      # every night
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
          # Change these three
          name: Your Name
          role: Backend Developer
          stack: |
            Frontend: TypeScript, React, Next.js, Tailwind
            Backend: Node.js, Express, PostgreSQL, Redis
            Tools: Docker, Git, GitHub, VS Code
```

3. **Run it.** Commit the file, then open the **Actions** tab, choose **Profile rug** and press **Run workflow**. Your profile is ready when the run turns green.

It then updates itself every night. Text you have already written in your README stays as it is.

## What you get

| Section | What it shows |
| :-- | :-- |
| `header` | Your name and role, woven in when the page loads |
| `stack` | Your tools as tiles, coloured by group |
| `activity` | Your year on GitHub, streaks, total contributions and stars |
| `motif` | A new pattern every day, richer on busier days |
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

## Options

All of these are optional and go under `with:`.

| Option | What to write |
| :-- | :-- |
| `name` | Your name in Latin letters. Without it, the name on your GitHub profile is used. |
| `role` | A short line under your name. |
| `stack` | One group per line: `Group name: Tool, Tool, Tool`. Three groups fit side by side. |
| `sections` | Only the sections you want, such as `header, stack, motif`. |

Logos come from [Simple Icons](https://simpleicons.org). A tool without a logo shows its initials.

## Good to know

- **Add your own text** anywhere outside the `<!-- rug:... -->` markers. You can also move a whole block, markers included, to change the order.
- **Remove a visitor** by deleting their entry in `rug/visitors.json`. The tile goes away on the next run.
- **Visitors sign by opening an issue**, so you may get a notification for each one. Leave `visitors` out of `sections` if you don't want that.
- **If a run can't push**, open **Settings**, then **Actions**, then **General**, and allow **Read and write permissions** for workflows.

## License

[MIT](LICENSE)
