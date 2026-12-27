# Calorie Diary

A free, private calorie and macro tracker that runs in the browser. "Calorie Diary" is a working title.

The full plan is in [MASTER_PROMPT.md](MASTER_PROMPT.md). **Phases 1 to 5 of 6 are built**, apart from the gaps listed below.

## What works now

- Setup questions that calculate daily calories and macros, or enter your own targets
- Logging by photo or description, with questions, portions and a range you can check before saving
- Logging a past meal again in two taps
- Typing the numbers yourself, with one or more foods per meal
- Changing an amount and having its numbers rescale
- Barcode scanning (Open Food Facts) and food search (USDA)
- Favorites, a water counter, a weight log, charts and a logging streak
- Opening and logging offline, and installing to the home screen, once the app is hosted
- Backup with photos, restore, spreadsheet export and Delete everything
- Editing, deleting and undoing a delete
- Calories and macros left for today or any earlier day
- Light and dark themes, metric and US units

## Not finished

- Hosting. Everything is ready, but it has to be switched on once. See below.
- Checking AI numbers against the USDA database.
- Live tests of an AI estimate and of USDA food search. Barcode lookup has been tried live.
- Testing on a physical phone and in Safari.

## Open it on your computer

1. Install the LTS version of Node.js from <https://nodejs.org>.
2. Download this branch from GitHub (**Code → Download ZIP**) and unzip it.
3. Open a terminal in the unzipped folder and run:

   ```bash
   npm install
   ```

   ```bash
   npm run dev -- --host 0.0.0.0
   ```

4. Open the `Local` address it prints. To use your phone, connect it to the same Wi-Fi and open the `Network` address.

Each browser and address keeps its own separate diary, so the phone and computer won't share meals.

## Turn on real photo estimates

Without a key the app runs in **demo mode**: it always returns the same sample foods. To use real estimates with Google Gemini's free tier:

1. Create a key at <https://aistudio.google.com/apikey>. You must be 18 or older.
2. Copy the file `.dev.vars.example` and name the copy `.dev.vars`.
3. Open `.dev.vars` and set `AI_PROVIDER=gemini`, paste the key after `AI_API_KEY=`, and make up an access code after `APP_ACCESS_CODE=`.
4. Restart `npm run dev`. The app asks for the access code the first time.

For more than a few food searches an hour, get a free key at <https://fdc.nal.usda.gov/api-key-signup> and paste it after `USDA_API_KEY=`.

Never share `.dev.vars` or paste the key into a chat. Git ignores the file.

## Put it online and on your phone

GitHub hosts the app for free at <https://clipzfb02-crypto.github.io/m/>. To turn that on once, open **Settings → Pages** in this repository and set **Source** to **GitHub Actions**. Every change to `main` is then checked and published by `.github/workflows/website.yml`.

- **On an iPhone:** open the address in Safari, tap Share, then **Add to Home Screen**.
- **On Android:** open it in Chrome, tap the menu, then **Add to Home screen**.

Anyone with the address can use the app. Each person gets their own private, empty diary on their own device, and nobody else can see it. This version has no server, so:

- For photo and description estimates, each person adds their own free Google AI key the first time. The app shows how. The key stays on that device and is left out of backups.
- Food search uses USDA's shared trial key, which allows only about 10 searches an hour. Barcodes don't have that limit.

### With a server instead

Cloudflare's free plan can run the version with a server, where one AI key and an access code cover everyone you choose.

1. Create a free account at <https://dash.cloudflare.com>.
2. Go to **Workers & Pages → Create application → GitHub** and choose this repository.
3. Keep the name `calorie-diary`. Set the build command to `npm run build` and the deploy command to `npx wrangler deploy`, then select **Save and Deploy**.
4. In the new Worker's settings, add these as **secrets**, not plain variables, because a plain variable is removed by the next deploy: `AI_PROVIDER` (`gemini`), `AI_API_KEY`, `APP_ACCESS_CODE` and `USDA_API_KEY`. Without them the app stays in demo mode.

The access code stops strangers using your AI allowance, so make it long.

## Good to know

- **Your data stays in your browser.** A photo or description leaves it only when you ask for an estimate and have agreed to it. Food searches and barcode numbers go to USDA and Open Food Facts. Clearing browser data deletes the diary, so save a backup now and then.
- **Targets are estimates, not medical advice.** Never use them to work out insulin doses.
- **It is a web app.** It can't read Apple Health or appear in the App Store. A native version would be a separate project, and Apple charges a yearly developer fee.
- **What Gemini's free tier means.** Google may use what you send to improve its products, and people may review it. Its terms (effective March 23, 2026) describe professional or business use rather than consumer use, and require the paid tier for an app offered to people in the EEA, UK or Switzerland. Read them before letting anyone else use your copy: <https://ai.google.dev/gemini-api/terms>.
- **Food data** comes from USDA FoodData Central (public domain) and [Open Food Facts](https://openfoodfacts.org) (Open Database License). Both contain mistakes.
- **Photo estimates are guesses.** A photo can't show oil or depth. No accuracy has been measured yet, so check the amounts.

## For developers

| Command | What it does |
|---|---|
| `npm run dev` | Start the app for development |
| `npm test` | Calculation and storage tests |
| `npm run e2e` | Browser tests against the last `npm run build` and `npm run build:pages` (needs `npx playwright install chromium` once) |
| `npm run build:pages` | Build the version without a server, for GitHub Pages |
| `npm run check` | Every check, in order |

The server is in `worker`, and checks shared with the browser are in `shared`. Calculations live in `src/domain` with no browser code, storage in `src/data`, screens in `src/features` and shared parts in `src/ui`.

TypeScript is held at 6.0 because the lint tooling doesn't support 7 yet.
