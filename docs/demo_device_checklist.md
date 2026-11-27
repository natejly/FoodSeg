# Demo app on-device checklist

Run top to bottom on a real iPhone/iPad. Server: `python -m server` on the laptop (prints `IP:8765`); phone and laptop on the same Wi-Fi.

1. **Connect.** Scan tab > gear (Settings) > enter `IP:8765` > Test. Expect a green health result; the iOS "local network" prompt appears the first time (allow it). A wrong address shows an error, not a crash.
2. **Scan (LiDAR).** Settings: depth = LiDAR (LiDAR device only). Press record. Expect the tab bar to disappear, the frame counter to climb, the point cloud to build on the right, and speed warnings if you move too fast. Stop. The tab bar returns and the scan appears in the scan list.
3. **Scan (TrueDepth).** Settings: depth = TrueDepth. Press record. Expect a countdown before frames start, then the same recording behaviour. On a device without TrueDepth you get a "not available" alert. Settings are locked while recording.
4. **Upload.** Scan list > scan > Upload. Expect a progress bar, then the meal screen. Upload with the server stopped shows a readable error.
5. **Result.** Meal screen shows the stage moving uploaded > sending > queued > running > fetching > done (FakeRunner: seconds), then items with name, grams, kcal and totals. Null values show "—", never 0. Failed shows the error and a Retry button.
6. **Rename.** Tap an item > rename > Save. Expect totals to recompute after a moment.
7. **Delete.** Delete an item inside a meal: it disappears and totals recompute.
8. **Log.** Log tab: newest meal first with thumbnail, time, kcal ("—" if none) and stage. Pull to refresh. Tap opens the meal. Swipe left to delete a whole meal; it vanishes and stays gone after refresh. Empty log shows "No meals yet".
9. **Dashboard.** Dashboard tab: bar chart with 7 days (empty days are zero bars), today's protein/carb/fat bars, and today's meals list (tap opens the meal). Pull to refresh. With no meals, "No data yet".
