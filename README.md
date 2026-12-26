# Calorie Diary

A free, private calorie and macro tracker that runs in the browser. "Calorie Diary" is a working title.

The full plan is in [MASTER_PROMPT.md](MASTER_PROMPT.md). **Phases 1 and 2 of 6 are built.**

## What works now

- Setup questions that calculate daily calories and macros, or enter your own targets
- Logging by photo or description, with questions, portions and a range you can check before saving
- Logging a past meal again in two taps
- Typing the numbers yourself, with one or more foods per meal
- Changing an amount and having its numbers rescale
- Editing, deleting and undoing a delete
- Calories and macros left for today or any earlier day
- Light and dark themes, metric and US units

## Not built yet

Food search, barcodes and saved meals (3), weight, water and charts (4), offline use, home screen install, backup and restore (5), and online hosting (6).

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

Never share `.dev.vars` or paste the key into a chat. Git ignores the file.

## Good to know

- **Your data stays in your browser.** A photo or description leaves it only when you ask for an estimate and have agreed to it. Clearing browser data deletes the diary, and there is no backup until phase 5.
- **Targets are estimates, not medical advice.** Never use them to work out insulin doses.
- **It is a web app.** It can't read Apple Health or appear in the App Store. A native version would be a separate project, and Apple charges a yearly developer fee.
- **What Gemini's free tier means.** Google may use what you send to improve its products, and people may review it. Its terms (effective March 23, 2026) describe professional or business use rather than consumer use, and require the paid tier for an app offered to people in the EEA, UK or Switzerland. Read them before letting anyone else use your copy: <https://ai.google.dev/gemini-api/terms>.
- **Photo estimates are guesses.** A photo can't show oil or depth. No accuracy has been measured yet, so check the amounts.

## For developers

| Command | What it does |
|---|---|
| `npm run dev` | Start the app for development |
| `npm test` | Calculation and storage tests |
| `npm run e2e` | Browser tests against the last `npm run build` (needs `npx playwright install chromium` once) |
| `npm run check` | Every check, in order |

The server is in `worker`, and checks shared with the browser are in `shared`. Calculations live in `src/domain` with no browser code, storage in `src/data`, screens in `src/features` and shared parts in `src/ui`.

TypeScript is held at 6.0 because the lint tooling doesn't support 7 yet.
