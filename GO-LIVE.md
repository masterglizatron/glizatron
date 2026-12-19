# Putting Pitchside Odds online (free, about 15 minutes)

The site is hosted on **GitHub Pages**. GitHub also runs a job twice a day that fetches fresh odds and republishes the site. You don't need to install anything; it's all done on github.com.

**Cost:** free. **You need:** a GitHub account and your key from the-odds-api.com.

## 1. Create a GitHub account
Sign up at https://github.com (free plan). Your username will be in the site's address.

## 2. Create a repository
1. Click **+** (top right) → **New repository**.
2. Name: `oddsboard` (or anything you like).
3. Choose **Public**. GitHub Pages is only free for public repositories. Your code is visible, but your API key stays secret (step 5).
4. Leave "Add a README" **unticked**, then click **Create repository**.

## 3. Upload the site
1. Extract `oddsboard-site.zip` somewhere you can find it, such as your Desktop.
2. On the new repository's page, click the **uploading an existing file** link.
3. Open the extracted folder, select **everything** inside it, **including the `.github` folder**, and drag it onto the GitHub page.
4. Click **Commit changes**.
5. Check the repository now shows a `.github` folder. If it doesn't, click **Add file → Create new file**, type `.github/workflows/deploy.yml` as the name, paste in the contents of that file from the zip, and commit.

## 4. Turn on GitHub Pages
**Settings** → **Pages** (left menu) → under "Build and deployment", set **Source** to **GitHub Actions**.

## 5. Add your API key as a secret
**Settings** → **Secrets and variables** → **Actions** → **New repository secret**
- Name: `ODDS_API_KEY`
- Secret: your key from the-odds-api.com

Never put the key in `config.js` on GitHub; anyone could read it there.

## 6. Publish
**Actions** tab → **Update odds and publish** (left) → **Run workflow** → **Run workflow**.
After 1–2 minutes it shows a green tick. Your site is at:

`https://YOUR-USERNAME.github.io/oddsboard/`

(The link is also on **Settings → Pages**.)

From then on it updates automatically at 09:00 and 17:00 UTC: that's UK time in winter and an hour later in summer. GitHub sometimes starts scheduled runs a few minutes late.

## Good to know
- **API budget:** each update uses 1 request per league: 7 a run, about 430 a month on the 500-request free plan. Each manual **Run workflow** also uses 7. To update more often, cut leagues in `config.js` or upgrade your Odds API plan, then change the times in `.github/workflows/deploy.yml`.
- **Changing the site:** edit a file on GitHub (pencil icon) or upload a new version. The site republishes automatically, and that doesn't use API requests.
- **If updates stop:** check the **Actions** tab. A red cross shows the error; a run that didn't happen may mean GitHub paused the schedule, which the Actions tab lets you re-enable.
- **Odds movement / dropping odds** start empty and fill in as prices change between updates.
- **Your own domain (optional):** buy one (about £10 a year), then add it in **Settings → Pages → Custom domain** and follow GitHub's DNS instructions.
