# Running the demo

## Build boundaries

- **Pages** serves `docs/` on the main branch. Site files come from `npm run static`. Publish the exact contents of `static/` with `.nojekyll` and preserve relative asset paths. The site uses IndexedDB. No API is required. All network requests are ordinary same-site static assets. A host may retain normal access logs including the campaign URL.
- **Portable** is one self-contained HTML file. The model and runtime are embedded. Opening the file on the desktop needs neither a network nor a server. Invitations can be tried locally. Link and QR delivery require an HTTP(S) deployment. Storage behavior for local files varies between browsers.
- **Server** serves `dist/` and `/api/demo`. Node's SQLite version binds to loopback by design. Cloudflare's alternate Worker serves the same static assets plus a sandbox per Durable Object. The local Worker emulator is enough to run the integration tests. No account or payment credentials are required.

The editor needs a recent browser with Canvas 2D and JavaScript. ONNX uses the WebAssembly SIMD backend with one thread. The editor offers **Use frame now** after 2.2 seconds and falls back on model failure. The runtime uses blob module and WASM URLs. Preserve support for these locally created resources when embedding. Test on representative devices before any production rollout.

## Data minimization

Photo and message rendering use local canvases. The app accepts PNG, JPG and WebP up to 16 MiB, minimum 40 pixels per dimension, maximum 40 megapixels and aspect ratio ≤10. The full editor caps the long side at 1,800 pixels. The foreground model consumes 320 × 320 RGB. Downloaded cards are newly drawn PNGs or a smaller JPEG. They include visible user text and the visible photograph. A frame may also show the background. Review the picture before sharing. Messaging is always user-initiated.

The optional local album saves a high-resolution stamp and postcard to IndexedDB when explicitly requested. Remove saved cards through **My album**. File downloads and copies already shared are outside the app. A failed storage grant leaves the download available. The static site stores its demonstration book on the device. Language and a random sandbox ID use local browser storage.

In the optional API build, the random book ID is present in a same-site header. Requests convey only a command ID and action plus an approved fund, amount and expected match, or the target gift ID. No name, photo, text or payment credential belongs in this interface. The server demonstration is designed for fictional records. Node prunes books older than 30 days at startup. The Worker expires old rows on the next access. Neither is a hard deletion deadline for inactive backups.

## Integrity of the simulation

Amounts are integer sen. Sponsors match up to RM 10 on a successful gift while a RM 30 sandbox budget lasts. A replay of the same command returns the existing result. A mismatched replay, stale quote, closed receipt or exhausted budget cannot duplicate a payout. Book capacity is 90 events with at most 45 initial gift or decline events. There is a per-book limit of 12 new events per rolling minute. The Worker additionally configures a burst limit of 60 API requests per IP per minute. Client state and reviewer controls are intentionally available for testing. They cannot authorize actual money. See [the pilot prerequisites](PILOT.md).

## Verification

Run the following from the repository root. Start the server in one terminal and the tests in a second terminal. The test scripts use independent local demo books.

```sh
npm ci
npm run check
npm run build
npm run portable
npm start
```

```sh
node tests/localhost.mjs 4189
python -m pip install playwright==1.66.1
python -m playwright install chromium firefox
python tests/browser.py --browser chromium --out .local/desktop --axe --shots --fresh examples/mochi.png
python tests/browser.py --browser firefox --width 390 --height 844 --out .local/phone --fresh examples/mochi.png
python tests/browser.py --browser chromium --url file --width 320 --height 690 --axe --out .local/offline
python tests/focus.py --photo examples/pair.png --out .local/focus --w 360 --h 800 --ms --axe
python tests/recovery.py --out .local/recovery
python tests/large_photo.py --out .local/large-check.json
python tests/test_pilot.py
```

The tests use only a loopback service or the local HTML. The [large image checks](evidence/large-photo.json) generate four synthetic patterns including a 4,032 × 3,024 input. They check 200 positions per pattern against independent area-integration arithmetic and compare the final model-input hashes across browsers. The banded resizer limits intermediate readback. The platform may still allocate a decoded image, so files near the 40-megapixel cap can be expensive on a phone. They cover totals, idempotency, concurrency, a stale sponsor quote, binary image exports, EXIF removal, payment decline, refund, payout, storage denial, model skip, interrupted acknowledgement, mobile widths, local album, accessible names, bilingual layouts, reversible focus and saved invitation images. Automated accessibility findings cannot establish complete WCAG conformance. Touch emulation cannot substitute for physical phone testing.

If an API request is interrupted, retry the same details to reuse its command ID. Check **Funds** before entering a different gift. In-memory fallback disappears with the tab. For a full demo book use a fresh profile. Do not erase a user's stored cards as part of testing.
