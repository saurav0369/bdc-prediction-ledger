# figures

| File | What it is |
|:--|:--|
| `spiral.py` | Renders the 3D pictures of the front page with Blender: `banner.webp`, `risk.webp` and `sealed.webp` |
| `charts.py` | Draws the two charts of the front page, `ranking-*.svg` (animated) and `accuracy-*.svg`, for light and dark screens |
| `figure1.py` | Draws Figure 1 of the [results page](../docs/RESULTS.md) |
| `paper_figures.py` | Draws the paper's figures |

**How to read a disc.** One pillar is one loan. Its height is the average value its lenders give it, as a share of cost. Its place is the forecaster's risk: riskiest at the centre, safest at the rim, with the same area for every loan. A loan that fell below 70% drops to its value of the next quarter and lights up. Where a forecaster gave many loans the same risk, the ones that fell are spread evenly within that group. Blue and magenta are only the lighting.

The committee's disc has 292 loans instead of 316, because it did not answer for every loan.
