# Architectures compared

Score = box volume (mm³) + 50 × vias + 5000 × copper layers. The target was to stay below 7999, the entry to
beat, so with one copper layer and no vias the whole assembly must fit in less than 2999 mm³.

The volumes below are envelopes from `model/compare.py`: outlines and heights of the real parts,
no routing. Only the chosen one was taken further.

| Layout | Box (mm) | Score | Result |
|---|---|---|---|
| A1: real USB-C receptacles, two at each end, on two facing levels | 21.79 × 34.5 × 3.76 | 7826.6 | a port collides with the DC jack |
| A2: the same with a smaller receptacle (JAE DX07B024JJ1) | 24.85 × 36 × 3.14 | 7809.0 | too crowded for the parts |
| B: real receptacles in one row | 47.49 × 19.8 × 3.76 | 8535.5 | over the limit |
| C: 2 × 2 folded tongues on an accordion flex | 19.55 × 18.65 × 7.73 | 7818.4 | five folds on three levels |
| **D: one flat row of folded tongues ("FrontFold")** | 49.05 × 22–26 × 2.25 | 7428–7869 | **chosen** |

## How the chosen box changed while it was being proven

| Step | Box (mm) | Score (calculated) | Why |
|---|---|---|---|
| First full model | 51.45 × 28.4 × 2.0 | 7922.4 | height set by the 2.0 mm spring contacts |
| Fully connected | 51.45 × 32.3 × 1.8 | 7991.3 | slimmer spring contacts allow a deeper, thinner box with room to route |
| Low floor | 51.45 × 32.3 × 1.5 | 7492.8 | only the USB tongues keep the full core; the board behind them drops to a lower level |
| **Final** | 51.45 × 32.3 × 1.545 | **7567.5, measured from the STEP file** | room for solder, and for the feet of the card socket |

All but the last are calculated from the model.

## Why FrontFold

- One single-layer flex carries everything. Its front edge folds around a steel core, and the fold itself
  forms the four device ports, so there are no receptacles and no vias.
- All parts are soldered flat, on one side, in one pass. Folding comes afterwards.
- It is only as thick as its thickest part.
