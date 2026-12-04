import Foundation

/// Every tunable of the live coverage guide, in ONE place.
///
/// PROVISIONAL defaults, reconciled on 2026-12-03 (track MAIN/realkit) with the two documents that define the capture
/// rule: docs/LOW_RING.md (L: what to capture on a plate, and the stop criterion "item coverage of the seeable surface
/// >= 0.95") and the "App constants" tables of docs/BAYES_FUSION.md (B-prov = Amendment 5, the provisional table the core
/// was first written from; B-final = the table after the DEV check, which says the state is labelled "surface covered",
/// never "complete"). Rule of the reconciliation: a value is changed only when BOTH documents agree on a different value.
/// None did, so no number below changed; docs/COVERAGE_UI.md section 4 lists every constant with its source and, where a
/// source differs from the value used, why the value stayed. Source tags in the comments: O = owner brief, D = chosen
/// here without a calibration source (calibrate on real scans with pipeline/eval/coverage_reader.py).
///
/// Platform independent: Foundation only, so this file compiles into the app and into the Linux test package.
struct CoverageConfig: Codable, Equatable {

    // MARK: Voxel map
    /// Voxel edge (m). B-prov, B-final: 4 mm block. O.
    var voxelSize = 0.004
    /// Hard cap on stored voxels. When full, existing voxels still accumulate evidence but no new voxel is
    /// inserted and `capHit` is reported (never a crash, never unbounded growth).
    var maxVoxels = 400_000
    /// Depth pixel step (2 = every 2nd pixel in both axes).
    var pixelStep = 2
    /// Minimum ARKit depth confidence kept (0 low, 1 medium, 2 high). B-prov, B-final: >= 2 (the owner brief said medium).
    var minConfidence = 2
    /// Depth range kept (m). B-prov, B-final: 0.15-0.8 m.
    var minRange = 0.15
    var maxRange = 0.80

    // MARK: Region of interest (vertical cylinder around the plate)
    var roiRadius = 0.20
    /// Height of the ROI above the table plane (m); applied when the table plane is known.
    var roiHeight = 0.15
    /// Insertion band around the ROI centre height, used before and independent of the table estimate so an early
    /// wrong table estimate can never reject real table points: [centre.y - below, centre.y + above] (m).
    var insertBelowCentre = 0.15
    var insertAboveCentre = 0.30
    /// Half size (depth pixels) of the central window used for the centre / median range (33 x 33 like the recorder).
    var centreWindowHalf = 16
    var minCentrePixels = 30

    // MARK: Table plane (lowest dense layer of ROI voxels) and food region
    /// The table is the lowest height layer (voxel layers of `voxelSize`) whose `tableLayerBins` neighbours hold at
    /// least max(tableMinVoxels, tableMinShare x all ROI voxels) voxels.
    var tableLayerBins = 2
    var tableMinVoxels = 100
    var tableMinShare = 0.03
    /// Voxels more than this below the table plane are ignored (noise below the table), in m.
    var tableBelowMargin = 0.010
    /// Food region = voxels whose lower face is at least this far above the table plane (m). Note: a plate surface counts as food.
    var foodMinHeight = 0.006
    /// The dominant flat horizontal surface above the table (a plate: one height layer, +-`dishSlabHalfLayers`, holding at
    /// least `dishSlabShare` of all counted voxels above the table) is not food: its voxels are neither counted nor drawn.
    /// Without this, the huge, easily covered plate surface dominates the food voxel set. 0 disables.
    var dishSlabShare = 0.20
    var dishSlabHalfLayers = 1

    // MARK: Direction bins (view direction point -> camera)
    /// Azimuth bins about the vertical (3 elevation bands x azimuthBins must fit in 32 bits: azimuthBins <= 10).
    /// B-prov, B-final: 8 azimuth bins.
    var azimuthBins = 8
    /// Elevation of the camera as seen from the point: band 0 below `lowElevationDeg`, band 1 up to
    /// `highElevationDeg`, band 2 above. B-prov, B-final: < 30, 30-55, >= 55 deg. L: the low ring is about 8 frames at 20 deg
    /// elevation about the dish centre, which is band 0 for every food voxel (seen from a voxel the camera is lower still).
    var lowElevationDeg = 30.0
    var highElevationDeg = 55.0

    // MARK: Per-voxel score
    /// score = min(1, count / fullCount, distinctBins / fullBins). Full (green) = count >= fullCount and
    /// distinctBins >= fullBins.
    /// `fullCount`: B-prov 10 (kept); B-final 20 with direction bins not required; L has no count. Only one document speaks
    /// for 20, so it is NOT adopted; record the voxel dump (Settings) and re-score offline with `voxel_scores(full_count=20)`.
    /// `fullBins`: B-prov 3 and B-final "if used, >= 3" (kept).
    var fullCount = 10
    var fullBins = 3
    /// Voxels seen fewer times than this are tentative (usually depth flying pixels): they are neither drawn nor
    /// counted in any share, but they are reported in the summary. Single-observation voxels are never counted.
    var minVoxelObservations = 2
    /// A voxel with fewer than `fullCount` observations must also have at least this many of its 6 face neighbours
    /// occupied (any count) to be counted or drawn: isolated voxels are depth flying pixels, a real surface is a sheet.
    /// 0 disables the test.
    var minNeighbours = 2
    /// A voxel next to a full voxel counts as covered (see CoverageAnalysis: depth noise spreads a surface over extra layers).
    var dilateFull = true

    // MARK: Blind-spot sectors (food seen from the LOW band)
    /// A sector (azimuth bin of the voxel position about the ROI centre) with fewer food voxels is "unobserved"
    /// and does not take part in the completion test.
    var minSectorVoxels = 40
    /// A food voxel counts as low-seen when it has a band-0 observation whose view azimuth bin is within this many
    /// bins of its own sector (the camera was on that side of the food).
    var lowAlignTolBins = 1
    /// A sector is low-seen when at least this share of its food voxels is low-seen. D (0.5 sits between the 0.2-0.3 a
    /// mid-elevation-only scan reaches and the 0.8-0.95 a low ring reaches in the synthetic scenes). The sector check is
    /// what L (the low ring removes the blind spot) and B-final (density alone is not a stop signal) ask for.
    var lowShareFull = 0.50

    // MARK: Completion
    /// completion = (share of food voxels at full score) x (mean over occupied sectors of min(1, lowShare / lowShareFull))
    ///              x (share of camera azimuth bins visited) x min(1, foodVoxels / minFoodVoxels).
    /// The surface counts as COVERED (the user-visible label; never "complete": B-final) when completion >= threshold AND
    /// every occupied sector is low-seen AND the camera has been all the way round (every azimuth bin visited).
    /// With `itemwiseCompletion` the density factor is the covered share of the WORST item, not of all food together.
    /// `completionThreshold` 0.95: O, B-prov (95 %), L (item coverage of the seeable surface >= 0.95 as a stop criterion).
    /// B-final says 50 % of an item's blocks at count >= 20; the two documents disagree, so 0.95 stays.
    var completionThreshold = 0.95
    /// B-final and L both evaluate per item ("plate covered = every item covered"; item coverage >= 0.95), not pooled over
    /// all food: items are the 26-connected components of the food voxels. false = pooled share (the first version).
    var itemwiseCompletion = true
    /// Components smaller than this are specks, not items (D: the same floor as `minSectorVoxels`).
    var minItemVoxels = 40
    /// Once complete, stay complete until completion drops below threshold - hysteresis.
    var completionHysteresis = 0.02
    /// Food voxels (not tentative) needed for full evidence: below this the completion is scaled down and cannot fire.
    var minFoodVoxels = 300
    /// A camera azimuth bin (about the ROI centre) counts as visited after this many frames taken from it (the camera must
    /// be at least `ringMinDistance` from the centre axis; a top-down view has no azimuth). 0 disables the ring requirement.
    var minFramesPerCameraBin = 3
    var ringMinDistance = 0.10

    // MARK: Guidance
    var moveCloserRange = 0.45
    var moveBackRange = 0.20
    /// Relative direction words: within this angle of the user's view = "this side"; beyond `farSide` = "far side".
    var sameSideDeg = 30.0
    var farSideDeg = 120.0
    /// Height above the table (m) of the point the camera elevation is measured to.
    var guidanceTargetHeight = 0.03

    // MARK: Display
    /// Food voxels of an occupied sector that is not yet low-seen are drawn no greener than this score (0.5 = yellow).
    var unseenLowDisplayCap = 0.5
    /// Overlay snapshot size cap and rebuild rate.
    var overlayMaxVoxels = 60_000
    var overlayHz = 4.0

    // MARK: Output
    /// Write the compact voxel dump next to meta.json (off by default; up to ~7 MB).
    var dumpVoxels = false

    static let provisional = CoverageConfig()

    /// Clamps values that would make the core misbehave (bin counts, zero sizes).
    func sanitized() -> CoverageConfig {
        var c = self
        c.voxelSize = max(0.0005, c.voxelSize)
        c.maxVoxels = max(16, c.maxVoxels)
        c.pixelStep = max(1, c.pixelStep)
        c.azimuthBins = min(10, max(1, c.azimuthBins))
        c.fullCount = max(1, c.fullCount)
        c.fullBins = max(1, c.fullBins)
        c.minVoxelObservations = max(1, c.minVoxelObservations)
        c.tableLayerBins = max(1, c.tableLayerBins)
        c.lowAlignTolBins = min(c.azimuthBins / 2, max(0, c.lowAlignTolBins))
        c.lowShareFull = min(1, max(0.01, c.lowShareFull))
        c.overlayMaxVoxels = max(1, c.overlayMaxVoxels)
        c.minItemVoxels = max(1, c.minItemVoxels)
        return c
    }
}
