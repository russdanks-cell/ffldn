# Future Factory

## Live ideas board (`/board`)

A live horizons wall for workshops. People scan a QR code and post ideas from their phones (no sign in, no app). Ideas appear live on the big screen in three horizon columns.

- Open `/board/` and press **Create board** to start a new session. You get three links: big screen, host controls, phone join (in the QR).
- Live sync uses the free public relay ntfy.sh. Everything is encrypted in the browser with a key that only exists in the links (after the `#`), so the relay never sees readable text. Messages are kept by the relay for about 12 hours: export on the day.
- Host controls: switch rounds, move, merge, split, hide ideas, export CSV / Pulse text / JSON / QR.
- Big screen: press `F` or double click for full screen. Progress bar across the top: Agitate // Post ideas, Innovate // Pick the top 3, Excite // What needs to be true.
- Host sign in: each board has a host passcode (set when you create it). Opening the host link signs that device in. On any other big screen, press `H` (or the faint "Host sign in" button bottom right) and enter the passcode. Phones never sign in.
- Smithers corner card (signed in only): Smithers: top 3, Spotlight, Refresh, Delete all. Star (pink halo, goes to the top) and bin on every idea. Delete one has a 5 second Undo. Delete all downloads a backup JSON first, then clears every screen and phone (a cleared marker stops old relay messages bringing ideas back).
- Rounds: Agitate (post ideas by horizon), Innovate (Smithers suggests the top 3 per horizon; the host can send a different idea forward, move ideas up, swap one in, or reset to Smithers, then Lock in), Excite / Clear for take-off (phones add one thing that would stop us and one that would supercharge it for each of the three ideas; lines show live with first names; Smithers: sort it puts the stoppers under Funding, Alignment, Handover with the best booster, flags and a Quick diagnosis).
- Footer on every page: orange F, LIVEBOARDS, BETA pill.
- Clear the board (host page, and Delete all on the big screen): Clear ideas (phones keep names) or Full reset (every phone forgets its name and posts). A backup JSON downloads first; the QR code stays the same.
- Sorted cards group the stoppers by theme from what people said (Budget, Time, People, Process, Tech and data, Leadership, Customers, Risk and rules), top 3 themes with counts and the strongest line, a Gap line if nobody says who runs it after the pilot, the best booster, and a Smithers read box (beta): Funding / Alignment / Handover ticks, two flags, a System A / System B split, and the FFLDN products that fit.
- Top 3 and What needs to be true (detail): Smithers groups similar ideas, writes one line each and picks the top 3 per horizon (stars weigh most). Screen 3 shows three cards with Funding, Alignment, Handover lines from the round 2 phone answers, two Smithers flags each, a host-only next step, and a Quick diagnosis strip.
- Save to Drive: PNG snapshot of screen 2 or 3. In Chrome or Edge the first save asks for the synced FFLDN Drive folder and remembers it; other browsers download the file.

### Smithers server (optional)

Set the address in Pulse > Sessions (copied host links carry it to the board), on the host page, or when creating a board. Until it is set, or if it can't be reached, Smithers uses rules (stars first, then group size, then most "we need" lines) and says so on screen.

The board calls two endpoints with JSON:

- `POST {server}/live-board/top3` with `{board, ideas:[{id,h,text,star,group,people,names,needs,merged}]}`. Return `{h:{H1:[{x:"one line", ids:[...]}], H2:[...], H3:[...]}}`.
- `POST {server}/live-board/sort` with `{board, cards:[{key,h,title,stops:[{id,text}],boosts:[{id,text}]}], flags}`. Return `{cards:[{key, funding:lineId|null, alignment:lineId|null, handover:lineId|null, booster:lineId|null, systemA:0-100, flags:[n,n]}]}`.
- `POST {server}/live-board/diagnose` with the same cards plus `ideas` (count). Return `{read:"one short read"}`.

The server must allow CORS from the board's address.

One self-contained file: `board/index.html`.
