# RRG_METHODOLOGY.md

## RRG-Style Relative Strength & Momentum
This terminal uses an open-source, **RRG-style** moving-average ratio approximation (not proprietary JdK code):

1. **Relative Strength**:
   $$\text{RS}_t = 100 \times \frac{P_{i,t}}{P_{b,t}}$$
   For World RRG in `USD` mode, both $P_{i,t}$ and $P_{b,t}$ are converted to USD daily before resampling.
2. **RS-Ratio (10/30 SMA)**:
   $$\text{RS-Ratio}_t = 100 \times \frac{\text{SMA}_{10}(\text{RS})_t}{\text{SMA}_{30}(\text{RS})_t}$$
3. **RS-Momentum (9 SMA)**:
   $$\text{RS-Momentum}_t = 100 \times \frac{\text{RS-Ratio}_t}{\text{SMA}_{9}(\text{RS-Ratio})_t}$$
4. **Warm-up & Short Windows**: Standard calculation requires `38` periods (`30 + 9 - 1`). Instruments with `< 39` periods use a proportional window fallback and are tagged `dataStatus = "short_window"` (`<39p` badge in UI).
5. **Quadrant Classification** (`100.00` boundary rule: `>= 100` is positive):
   - **Leading**: `RS-Ratio >= 100` and `RS-Momentum >= 100`
   - **Weakening**: `RS-Ratio >= 100` and `RS-Momentum < 100`
   - **Lagging**: `RS-Ratio < 100` and `RS-Momentum < 100`
   - **Improving**: `RS-Ratio < 100` and `RS-Momentum >= 100`
6. **Timeframes & Partial Candles**: Weekly (`W-FRI`) and Monthly (`ME`) closes are resampled from daily series. Trailing incomplete buckets (`bucket_date > latest_daily_date`) are tagged `isPartial: true` and excluded unless **Include partial candles** is toggled On.
