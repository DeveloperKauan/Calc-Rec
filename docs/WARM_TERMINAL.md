# Warm Terminal — visual redesign of v0.10

## Visual direction

Reference supplied by the user: warm near-black surfaces, amber highlights, compact outlined cards, minimal charts, a watchlist and a highlighted analytical note. The original visual mark is a compass instead of a copied mascot. The 12 routes and computational engines remain unchanged.

## Dashboard

- Ibovespa and watchlist are derived from the bundled B3 closing snapshot of 2026-12-01, not live quotes.
- Historical chart compounds the existing monthly replay records for the selected policy and period, resetting to R$10,000 for each range. It is explicitly historical and hypothetical.
- The donut illustrates the Risk Desk sample: 30% ITUB4, 30% PETR4, 30% VALE3 and 10% cash, not personal holdings.
- The research note uses the existing NEFIN replay statistics.
- Mobile: responsive single-column dashboard, swipeable navigation, readable chart labels and condensed watchlist.

## Tokens

Background #100f0b; card #17150f; border #322c22; text #f2e9d7; muted #b1a692; amber #e6a050; positive #a7bd83; negative #e58a7d.

## Running

Open index.html, or use the original local server instructions in START_HERE.md. No changes to provider configuration. Build: python tools/build.py. Test: npm test; python -m unittest discover -s tests -p 'test_*.py'; python tests/browser_warm.py.

## Verification

361 JS and 141 Python tests passed; 36 route checks across three widths, chart controls and original browser smoke tests passed. No live provider, Safari/iOS or permanent deployment validation performed. The scientific release remains v0.10.0; this is a UI variant.
