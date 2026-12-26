# Pawstamp

**Turn a pet photo into a keepsake for someone who helped.** A family can thank a fosterer on adoption day, dedicate a digital postcard and try a gift to an animal-care fund in Malaysia. A shelter can make an invitation, share a QR code and test a budget. English and Bahasa Melayu are built in.

[Open the web demo](https://kirill228777666.github.io/pawstamp/) · [Evaluation notebook](research/Pawstamp.ipynb) · [Model card](MODEL.md) · [Pilot and money flow](PILOT.md)

Pawstamp is an independent prototype for [PetFinder.my AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good). All recipients, charges, sponsor funds, refunds and payouts are simulated. No accounts, payment credentials, tax receipts or live PetFinder.my endpoints are involved.

## Try it in 90 seconds

1. Open a new tab and choose a JPG, PNG or WebP of your own cat or dog, or try a sample. For an unseen example use [Mochi](examples/mochi.png). The foreground model runs in your browser, including on fresh photos. Use a frame if inference is slow or unavailable.
2. Name the pet, choose a stamp design and write a note. **Show original** and **Adjust** let you compare the image and edit the framing. Try [two dogs](examples/pair.png), use **Focus on a pet**, tap one dog and preview the new result. You can restore the full original.
3. Preview the postcard, pick a fund and try a declined gift. Check the sponsor balance. A successful RM 20 simulation with at least RM 10 left in the pool reserves RM 28.40 for that fund after the illustrative RM 1.60 fee.
4. Save the PNG card or stamp, share a smaller JPEG through your own chat app, or add the card to this browser's album. The app never sends a message on your behalf.
5. Open **View demo receipt** to test a payout or a refund. In **Funds**, inspect the balance and export events in integer sen. Open **Campaign kit** to create an adoption-day invitation or change assumptions in the budget planner.

The public site uses local IndexedDB. A fresh browser profile has an independent RM 30 demo pool. If persistent local storage fails, the ledger can run in tab memory. Clearing browser data clears locally saved cards. The server version below exercises the same ledger rules in SQLite and handles concurrent requests to the same book.

## Run locally

Use Node.js 22.18 or newer with built-in SQLite support. The local demo binds only to 127.0.0.1.

```sh
npm ci
npm run check
npm run build
npm start
```

Open [the local server](http://127.0.0.1:4189/). A second terminal can run `node tests/localhost.mjs 4189`. The development server, `npm run dev`, uses the local browser ledger.

| Build | Command | What it produces |
| --- | --- | --- |
| Static competition demo | `npm run static` | Serve the contents of `static/` at the origin root or any subdirectory |
| Offline | `npm run portable` | Open `portable/index.html` directly. It includes the model, runtime, art and fonts |
| API demo | `npm run build` | Serve `dist/` together with the included Node server or Worker |

The published static build is under `docs/`. The optional Worker uses a SQLite Durable Object per private sandbox and an IP burst limit. To try that separate variant without deployment run `npx wrangler dev --local` after the API build. See [operations](OPERATIONS.md) for limitations, browser tests and deployment checks.

## Reproduce the research

The browser model is checked into `src/ml/cutout.onnx` with its frozen predictor coefficients in `src/ml/policy.json`. No model download from a third-party service is needed to build the app.

```sh
python -m pip install -r research/requirements.txt
python research/reproduce.py smoke
python research/pilot.py
```

See the [research guide](research/README.md) to rebuild the sourced cohort, evaluate training checkpoints and retrain. The release includes the architecture, code, frozen decision, aggregate reports and browser parity measurements. Signed-in participants can run the [Kaggle notebook](https://www.kaggle.com/code/kiriller77/pawstamp-private-pet-cutouts-for-digital-giving) with the [model bundle](https://www.kaggle.com/datasets/kiriller77/pawstamp-pet-cutouts-ps-oi-01) and competition input attached.

## Use and attribution

Original software is [MIT](LICENSE), original written documentation is [CC BY 4.0](licenses/CC-BY-4.0.txt), and PS-OI-01 weights are provided under [Apache 2.0](licenses/APACHE-2.0.txt). See [credits](CREDITS.md) for the scope of each license, model sources, generated sample art, and third-party notices. The project includes no training photographs or raw competition data.
