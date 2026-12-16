# Oncology in Simple Terms website

The website for the YouTube channel "Oncology in Simple Terms" / "Oncología en términos sencillos" (@Oncologyinsimpleterms). It is a plain static site: English home page at `/`, Spanish at `/es/`, and one page for every video and Short at `/v/<video-id>.html`. No server and no database.

## How it stays up to date

A GitHub Action (`.github/workflows/update-site.yml`) runs every 30 minutes. It:

1. runs `scripts/fetch_videos.py`, which checks the channel and updates `data/videos.json`;
2. runs `scripts/build.py`, which rebuilds the pages from `templates/` and that file;
3. commits the changes (only when something changed) and publishes the site.

So a new upload shows up on the site on its own, usually within 30 to 60 minutes. For an instant refresh, open the repo's Actions tab, pick "Update site" and press "Run workflow".

Series and language are guessed from the title (for example "pulmón" means lung, accents and Spanish words mean Spanish). If a video lands in the wrong place, add a line to `data/overrides.json`, for example:

```json
{ "VIDEO_ID": { "series": "breast", "lang": "es" } }
```

Series keys: `lung`, `breast`, `myeloma`, `anemia`, `cervical`, `blood`, `channel` (the intro videos). Anemia titles are matched by words like anemia, hemoglobin, iron or hierro, or by an episode number out of 11 ("3/11"). Anything filed under More topics is looked at again on every run, so a new rule also moves older uploads. A diagnosis appears on the site only after it has at least one video.

### Without the API key, renamed older videos won't sync

Without a key the script reads YouTube's public feed, which lists only the newest 15 uploads. New videos still appear, and nothing is ever removed, but if you rename a video that is older than the newest 15, the site keeps the old title. With the free YouTube Data API key (step 4 below) the script reads every upload, so renames, Shorts detection and removals all sync.

## One-time launch steps (you do these)

1. Create a free GitHub organization named `oncologyinsimpleterms` (github.com/organizations/plan, Free plan), then inside it a public repository named `oncologyinsimpleterms.github.io`. Public is best: GitHub Actions minutes are free for public repos.
2. Upload everything in this folder to the repo, including the hidden `.github` folder and `.nojekyll` file (on a Mac, press Cmd+Shift+. in Finder to see hidden files).
3. In the repo go to Settings → Pages → Build and deployment → Source, and choose "GitHub Actions". Then open the Actions tab and run "Update site" once. The site will be at https://oncologyinsimpleterms.github.io/
4. Optional but recommended: in Google Cloud Console create a project, enable "YouTube Data API v3", create an API key and restrict it to that API. In the repo go to Settings → Secrets and variables → Actions → New repository secret, name it `YT_API_KEY`, and paste the key. The free quota is far more than this needs.
5. Later, for your own domain: buy the domain, add it under Settings → Pages → Custom domain, set the DNS records GitHub shows you, then change `baseUrl` in `site.json` to the new address (for example `"https://www.oncologyinsimpleterms.com"`). Every link, the sitemap and the share tags follow that one line.
6. Tell search engines: add the site in Google Search Console and in Bing Webmaster Tools, and submit `https://<your address>/sitemap.xml` in both.

## Files

- `site.json`: the site address (`baseUrl`) and an optional Google Analytics ID (`ga`, leave `null` for none).
- `data/videos.json`: every video and Short. `data/overrides.json`: your manual fixes.
- `templates/`: page layouts. `assets/`: styles, scripts, logo pieces, share image.
- `scripts/fetch_videos.py`, `scripts/build.py`: the two steps above. Both use only standard Python 3.11.
- `scripts/make_assets.py`: one-time helper that made the logo images; not needed again.

To preview on your computer: open a terminal in this folder, run `python3 scripts/build.py`, then `python3 -m http.server 8000` and visit http://localhost:8000. Double-clicking `index.html` also works.

The site never names a person, clinic or place. Footer line: "From a hematologist and oncologist with more than 20 years of experience." Every page carries the education-only note.
