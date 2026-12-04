import XCTest
@testable import CoverageCore

/// Track MAIN/realkit: the stop rule and constants reconciled with docs/LOW_RING.md and the "App constants" tables of
/// docs/BAYES_FUSION.md; the "surface covered" wording; the free-scan mode; the per-item rule.
final class ReconcileTests: XCTestCase {

    // MARK: Constants (the table in docs/COVERAGE_UI.md section 4 is this list)

    /// The defaults documented with their sources in docs/COVERAGE_UI.md section 4. A change here must change the document.
    func testConfigDefaultsMatchDocumentedConstants() {
        let c = CoverageConfig.provisional
        // B-prov = B-final (BAYES_FUSION.md): 4 mm blocks, confidence >= 2, range 0.15-0.8 m, 8 azimuth x 3 elevation bins.
        XCTAssertEqual(c.voxelSize, 0.004)
        XCTAssertEqual(c.minConfidence, 2)
        XCTAssertEqual(c.minRange, 0.15); XCTAssertEqual(c.maxRange, 0.80)
        XCTAssertEqual(c.azimuthBins, 8)
        XCTAssertEqual(c.lowElevationDeg, 30); XCTAssertEqual(c.highElevationDeg, 55)
        // B-prov 10 / 3 stay: B-final says 20 / not required but LOW_RING.md has no count, so the two documents do not agree.
        XCTAssertEqual(c.fullCount, 10); XCTAssertEqual(c.fullBins, 3)
        // 0.95: owner brief, B-prov, LOW_RING.md (item coverage >= 0.95). B-final says 50 %: the documents disagree, so unchanged.
        XCTAssertEqual(c.completionThreshold, 0.95)
        // Per item (LOW_RING.md item coverage, B-final "every item"): new default, a rule not a number.
        XCTAssertTrue(c.itemwiseCompletion); XCTAssertEqual(c.minItemVoxels, 40)
        // Blind-spot (low band) sector check: LOW_RING.md (the low ring removes the blind spot), B-final (density alone is not a stop signal).
        XCTAssertEqual(c.lowShareFull, 0.5); XCTAssertEqual(c.minSectorVoxels, 40); XCTAssertEqual(c.lowAlignTolBins, 1)
        XCTAssertEqual(c.minFoodVoxels, 300); XCTAssertEqual(c.minFramesPerCameraBin, 3); XCTAssertEqual(c.ringMinDistance, 0.10)
        // The capture distance of the low ring (LOW_RING.md: camera 0.30-0.38 m from the dish centre) lies inside the guidance window.
        XCTAssertLessThan(c.moveBackRange, 0.30); XCTAssertGreaterThan(c.moveCloserRange, 0.38)
        XCTAssertEqual(c.moveBackRange, 0.20); XCTAssertEqual(c.moveCloserRange, 0.45)
        XCTAssertEqual(c.roiRadius, 0.20); XCTAssertEqual(c.roiHeight, 0.15)
        XCTAssertEqual(c.maxVoxels, 400_000); XCTAssertEqual(c.pixelStep, 2)
        XCTAssertEqual(c.foodMinHeight, 0.006)
        XCTAssertEqual(c.completionHysteresis, 0.02)
        XCTAssertFalse(c.dumpVoxels)
    }

    // MARK: Wording

    func testCoveredWordingNeverSaysComplete() {
        XCTAssertEqual(CoverageGuidanceBuilder.coveredText, "Surface covered. You can stop.")
        XCTAssertEqual(CoverageGuidanceBuilder.coveredCaption, "surface covered")
        for t in [CoverageGuidanceBuilder.coveredText, CoverageGuidanceBuilder.coveredCaption] {
            XCTAssertTrue(t.lowercased().contains("covered"), t)
            XCTAssertFalse(t.lowercased().contains("complete"), t)
        }
        // The state itself: on a built analysis the guidance builder emits exactly that text and the `.covered` kind.
        var a = CoverageAnalysis(sectors: [CoverageSectorState](repeating: CoverageSectorState(), count: 8),
                                 countHistogram: [], binsHistogram: [], bandVoxels: [0, 0, 0],
                                 guidance: CoverageGuidance(kind: .locating, text: "", targetSector: nil, relativeDegrees: nil))
        a.centre = CovVec3(0, 0, 0); a.isComplete = true; a.tableY = 0
        let g = CoverageGuidanceBuilder.make(analysis: a, trackingNormal: true, medianRange: 0.35, cfg: CoverageConfig())
        XCTAssertEqual(g.kind, .covered)
        XCTAssertEqual(g.text, CoverageGuidanceBuilder.coveredText)
        // Every other guidance line is free of the word as well (kinds reachable without a scan).
        for (tracking, range, centre) in [(false, 0.35, true), (true, 0.35, false), (true, 0.6, true), (true, 0.1, true)] {
            var b = a; b.isComplete = false
            if !centre { b.centre = nil }
            let t = CoverageGuidanceBuilder.make(analysis: b, trackingNormal: tracking, medianRange: range, cfg: CoverageConfig()).text
            XCTAssertFalse(t.lowercased().contains("complete"), t)
        }
    }

    // MARK: Tall-object hint with the request for the low band (docs/REAL_SESSION.md section 2; simulation, docs/VAL_CAPTURE.md section 5)

    func testLowBandRequestCarriesTheTallObjectHint() {
        XCTAssertEqual(CoverageGuidanceBuilder.tallObjectClearanceCm, 50)
        XCTAssertTrue(CoverageGuidanceBuilder.lowBandHint.contains("\(CoverageGuidanceBuilder.tallObjectClearanceCm) cm"))
        for word in ["cups", "glasses", "bottles", "shakers"] { XCTAssertTrue(CoverageGuidanceBuilder.lowBandHint.contains(word), word) }
        XCTAssertFalse(CoverageGuidanceBuilder.lowBandHint.lowercased().contains("complete"), "the app never says complete")
        var a = CoverageAnalysis(sectors: [CoverageSectorState](repeating: CoverageSectorState(), count: 8),
                                 countHistogram: [], binsHistogram: [], bandVoxels: [0, 0, 0],
                                 guidance: CoverageGuidance(kind: .locating, text: "", targetSector: nil, relativeDegrees: nil))
        a.centre = CovVec3(0, 0, 0); a.tableY = 0; a.isComplete = false
        a.ringShare = 1; a.cameraBinFrames = [Int](repeating: 9, count: 8); a.cameraAzimuth = 0
        for i in a.sectors.indices { a.sectors[i].occupied = true; a.sectors[i].lowSeen = true }
        a.sectors[2].lowSeen = false                                   // one occupied sector has only been seen from steep bands
        let cfg = CoverageConfig()
        // camera high: the guide asks for the low band and carries the hint (after the side words, which the other tests check)
        a.cameraElevationDeg = 60
        let high = CoverageGuidanceBuilder.make(analysis: a, trackingNormal: true, medianRange: 0.35, cfg: cfg)
        XCTAssertEqual(high.kind, .lowerAndScan)
        XCTAssertTrue(high.text.hasPrefix("Lower the phone and scan"), high.text)
        XCTAssertTrue(high.text.hasSuffix(CoverageGuidanceBuilder.lowBandHint), high.text)
        // camera already low: the line is unchanged (the hint belongs to the moment of lowering)
        a.cameraElevationDeg = 20
        let low = CoverageGuidanceBuilder.make(analysis: a, trackingNormal: true, medianRange: 0.35, cfg: cfg)
        XCTAssertEqual(low.kind, .keepLowAndScan)
        XCTAssertFalse(low.text.contains(CoverageGuidanceBuilder.lowBandHint), low.text)
        // no other line carries it
        a.sectors[2].lowSeen = true
        for (tracking, range) in [(false, 0.35), (true, 0.6), (true, 0.1)] {
            XCTAssertFalse(CoverageGuidanceBuilder.make(analysis: a, trackingNormal: tracking, medianRange: range, cfg: cfg).text.contains(CoverageGuidanceBuilder.lowBandHint))
        }
        a.isComplete = true
        XCTAssertEqual(CoverageGuidanceBuilder.make(analysis: a, trackingNormal: true, medianRange: 0.35, cfg: cfg).text, CoverageGuidanceBuilder.coveredText)
    }

    // MARK: Guide mode (free scan)

    func testGuideModeFlagsStorageAndResolve() {
        XCTAssertEqual(CoverageGuideMode.allCases.map { $0.rawValue }, ["guided", "free", "off"], "values written to meta.json")
        XCTAssertEqual(CoverageGuideMode.storageKey, "coverageMode")
        XCTAssertTrue(CoverageGuideMode.guided.runsEngine && CoverageGuideMode.guided.showsGuide)
        XCTAssertTrue(CoverageGuideMode.free.runsEngine, "free scan: the engine runs silently, the summary is recorded")
        XCTAssertFalse(CoverageGuideMode.free.showsGuide, "free scan: nothing of the guide is shown")
        XCTAssertFalse(CoverageGuideMode.off.runsEngine); XCTAssertFalse(CoverageGuideMode.off.showsGuide)
        XCTAssertEqual(CoverageGuideMode.resolve(nil), .guided)
        XCTAssertEqual(CoverageGuideMode.resolve("nonsense"), .guided)
        XCTAssertEqual(CoverageGuideMode.resolve("free"), .free)
        XCTAssertEqual(CoverageGuideMode.resolve("off"), .off)
        XCTAssertEqual(CoverageGuideMode.free.title, "Free scan")
        let data = try! JSONEncoder().encode(CoverageGuideMode.free)
        XCTAssertEqual(String(data: data, encoding: .utf8), "\"free\"")
    }

    /// The summary of a free scan is the same computation as a guided one; only the recorded mode differs, and a free scan
    /// still carries what the guide would have shown (percentages, items).
    func testSummaryCarriesGuideModeAndItems() throws {
        let e = hand(blobs: [(0, 1.0), (20, 1.0)])
        let guided = e.summary(framesDropped: 0)
        let free = e.summary(framesDropped: 0, guideMode: CoverageGuideMode.free.rawValue)
        XCTAssertEqual(guided.guideMode, "guided")
        XCTAssertEqual(free.guideMode, "free")
        XCTAssertEqual(guided.completionPercent, free.completionPercent, accuracy: 1e-9)
        XCTAssertEqual(free.itemFoodVoxels.count, 2)
        XCTAssertEqual(free.itemCoveredPercent.count, 2)
        XCTAssertEqual(free.minItemPercent, free.itemCoveredPercent.min()!, accuracy: 1e-9)
        let enc = JSONEncoder()
        let obj = try JSONSerialization.jsonObject(with: try enc.encode(free)) as! [String: Any]
        for k in ["guideMode", "itemFoodVoxels", "itemCoveredPercent", "minItemPercent", "completionPercent", "completeAtEnd"] {
            XCTAssertNotNil(obj[k], k)
        }
        XCTAssertEqual(try JSONDecoder().decode(CoverageSummary.self, from: try enc.encode(free)), free)
    }

    // MARK: Per-item rule (hand-built voxel maps, no camera)

    /// Engine with a flat table patch (2 voxel layers, 30 x 30 voxels, count 20), centre at the origin and all 8 camera bins
    /// visited; `blobs` are cubes of 8 x 8 x 8 voxels (512) standing on the table at x index `ix0`: `share` 1 = every voxel at
    /// count 20 seen from all 24 direction bins (covered), 0 = count 2 (seen, not covered). Optional extra tiny cube (a speck).
    /// The dish-slab exclusion is off (its heuristic would take the lowest layers of the cubes).
    func hand(blobs: [(Int, Double)], speck: Bool = false, itemwise: Bool = true) -> CoverageEngine {
        var cfg = CoverageConfig(); cfg.itemwiseCompletion = itemwise; cfg.dishSlabShare = 0
        let e = CoverageEngine(config: cfg)
        e.restore(centre: CovVec3(0, 0, 0), tableY: 0, cameraBinFrames: [9, 9, 9, 9, 9, 9, 9, 9])
        for ix in 0..<30 { for iy in 0..<2 { for iz in 0..<30 {
            e.table.insertRaw(key: CovKey.pack(ix, iy, iz), mask: 0xFFFFFF, count: 20)
        } } }
        func cube(_ ix0: Int, _ iy0: Int, _ n: Int, count: UInt8) {
            for ix in ix0..<(ix0 + n) { for iy in iy0..<(iy0 + n) { for iz in 0..<n {
                e.table.insertRaw(key: CovKey.pack(ix, iy, iz), mask: 0xFFFFFF, count: count)
            } } }
        }
        for (ix0, share) in blobs { cube(ix0, 3, 8, count: share >= 1 ? 20 : 2) }
        if speck { cube(40, 3, 2, count: 2) }      // 8 voxels, 13 cm from the first cube
        return e
    }

    func testItemwiseCompletionUsesWorstItem() {
        // One item fully covered, one only touched: pooled share 50 %, worst item 0 %.
        let e = hand(blobs: [(0, 1.0), (20, 0.0)])
        let a = e.analyze()
        XCTAssertEqual(a.foodVoxels, 1024)
        XCTAssertEqual(a.itemShares.count, 2, "two items")
        XCTAssertEqual(a.itemFoodVoxels, [512, 512])
        XCTAssertEqual(a.itemShares.sorted(), [0.0, 1.0])
        XCTAssertEqual(a.densityShare, 0.5, accuracy: 0.01)
        XCTAssertEqual(a.minItemShare, 0.0, accuracy: 1e-9)
        XCTAssertEqual(a.completion, 0, accuracy: 1e-9, "the worst item decides")
        XCTAssertFalse(a.isComplete)
        // The first version (pooled share) would have read about 50 %.
        let pooled = hand(blobs: [(0, 1.0), (20, 0.0)], itemwise: false).analyze()
        XCTAssertEqual(pooled.completion, 0.5, accuracy: 0.02)
        XCTAssertFalse(pooled.isComplete)
        // Both items covered: surface covered (every sector low-seen, ring visited, evidence enough).
        let both = hand(blobs: [(0, 1.0), (20, 1.0)]).analyze()
        XCTAssertEqual(both.itemShares.count, 2)
        XCTAssertGreaterThanOrEqual(both.minItemShare, 0.95)
        XCTAssertGreaterThanOrEqual(both.completion, 0.95)
        XCTAssertTrue(both.isComplete)
        XCTAssertEqual(both.guidance.kind, .covered)
    }

    func testSpecksAreNotItems() {
        let e = hand(blobs: [(0, 1.0), (20, 1.0)], speck: true)
        let a = e.analyze()
        XCTAssertEqual(a.itemShares.count, 2, "an 8-voxel component is below minItemVoxels")
        XCTAssertEqual(a.minItemShare, 1.0, accuracy: 1e-9)
        XCTAssertTrue(a.isComplete, "an uncovered speck does not block the stop state")
        // No component large enough: fall back to the pooled share.
        let tiny = hand(blobs: [], speck: true).analyze()
        XCTAssertEqual(tiny.itemShares.count, 0)
        XCTAssertEqual(tiny.minItemShare, tiny.densityShare, accuracy: 1e-12)
    }
}
