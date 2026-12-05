# MACRO//FLOW — Fully Automated G10 Divergence Terminal

This bundle runs **100% automatically** with zero manual spreadsheet updates.

## Setup (3 Minutes, Free)
1. Create a new GitHub repository and upload all files from this folder (including `.github/workflows/update-macro.yml`).
2. Go to **Settings → Pages → Build and deployment**, select **Deploy from a branch (`main` / `/root`)**, and save.
3. Your live dashboard URL (`https://<your-username>.github.io/<repo-name>/`) will automatically:
   - Pull live FX spot rates & 30-day momentum from **Frankfurter ECB API** in every visitor's browser.
   - Run `.github/workflows/update-macro.yml` every 6 hours to fetch central bank policy rates & CPI into `data/macro-data.json`, which `index.html` loads automatically.

## Sharing Privately with 15–50 Members
- **Option A (Built-in Passcode):** Enable the **Group Passcode Gate** inside the **AI Weekly Prompt & Sync** tab.
- **Option B (Enterprise Email OTP, Free up to 50 Users):** Put your GitHub Pages site behind **Cloudflare Pages + Cloudflare Access** and add your 15–50 members' email addresses.
