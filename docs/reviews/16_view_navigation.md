# Paired replay · reading the surface and navigating locally

**Three issues reproduced and closed.** I opened the previews offline in Chromium 158 with Playwright. The initial file (`de3dea3fce6d`) and revised file (`029983d0cb19`) passed [the browser checks](../../tests/browser_pairs.py) at nine widths.

1. **Old readings hid current depth.** On preview `7efe7708abbd`, open `#1086.912.4.8.6.1` and select A (13,4). The gold marker showed the first reading of 1 over the current depth of 3. The second dwell at (12,4) also deepens its neighbor. A separate read of the packed grids found 143 distinct records out of 19,068 in which the first site changes depth and the second action ends elsewhere. These records have unequal frequency in the pairs. The revised marker and readout both show 3. The log preserves 1. I also checked the sweep over A (12,4) on `#970.912.1.1.6.1` and the two-digit marker on `#1001.912.2.1.6.1`.
2. **Keyboard shortcuts.** With A focused at (13,4), Alt+Left previously moved to (12,4). Modified arrows now leave the cursor alone. Ordinary arrows inspect one cell with the stage unchanged. Tab reaches each zoom button, grid and policy.
3. **Example label.** Selecting “Custom comparison” by hand changed only the label. It now appears as a disabled placeholder when the controls yield a custom comparison.

All 450 center taps on A matched at 320 and 375 CSS pixels in initial touch emulation. The new Enlarge control increases the 320-wide cell from 9.83 to 32.8 pixels. At 320, 375, 730 and 1366 the enlarged map kept the cursor visible through Home, End, two full horizontal traversals and a stage change without widening the page.

The local file restored valid stage and display fragments. Five malformed fragments returned to the default. Missing decompression support and a damaged compressed block hid the replay and offered recovery guidance. I saw no page exceptions or remote requests.
