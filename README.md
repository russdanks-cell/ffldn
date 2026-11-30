# Future Factory

## Live ideas board (`/board`)

A live horizons wall for workshops. People scan a QR code and post ideas from their phones (no sign in, no app). Ideas appear live on the big screen in three horizon columns.

- Open `/board/` and press **Create board** to start a new session. You get three links: big screen, host controls, phone join (in the QR).
- Live sync uses the free public relay ntfy.sh. Everything is encrypted in the browser with a key that only exists in the links (after the `#`), so the relay never sees readable text. Messages are kept by the relay for about 12 hours: export on the day.
- Host controls: switch rounds, move, merge, split, hide ideas, export CSV / Pulse text / JSON / QR.
- Big screen: press `F` or double click for full screen.

One self-contained file: `board/index.html`.
