import XCTest
@testable import CoverageCore

/// Synthetic scans (ray-cast depth with the sensor noise model of SyntheticScene.swift). The camera orbits are steep (58-75 deg),
/// mid (36-50 deg) or low (14-26 deg) about a table with a bun-like sphere resting on it.
final class ScenarioTests: XCTestCase {
    let target = CovVec3(0, 0.03, 0)
    let steep = [58.0, 66.0, 75.0]
    let low = [14.0, 20.0, 26.0]

    func scan(_ e: CoverageEngine, scene: Scene, elevations: [Double], azRange: ClosedRange<Double> = 0...360, passes: Int = 1,
              noise: NoiseModel = NoiseModel(), seed: UInt64 = 11, t0: Double = 0, target tgt: CovVec3? = nil) -> (CamPose?, Double) {
        var rng = SplitMix(seed), r = SplitMix(seed &+ 100)
        var last: CamPose?
        var t = t0
        for p in 0..<passes {
            let shift = Double(p) * 1.3
            let poses = Synth.orbit(elevations: elevations, azRangeDeg: (azRange.lowerBound + shift)...(azRange.upperBound + shift),
                                    target: tgt ?? target, rng: &r)
            Synth.feed(e, scene: scene, poses: poses, noise: noise, rng: &rng, t0: t)
            t += Double(poses.count) / 15
            last = poses.last
        }
        return (last, t)
    }

    func line(_ name: String, _ e: CoverageEngine, _ a: CoverageAnalysis, lowerGT: Double? = nil) -> String {
        String(format: "[covtest] %-34@ vox=%6d food=%5d density=%5.1f%% items=%d minItem=%5.1f%% sectorShare=%5.1f%% completion=%5.1f%% lowSeen=%d/%d complete=%@ lowerGT=%@ | %@",
               name, a.voxelCount, a.foodVoxels, a.densityShare * 100, a.itemShares.count, a.minItemShare * 100, a.sectorShare * 100, a.completion * 100,
               a.sectors.filter { $0.lowSeen }.count, a.sectors.filter { $0.occupied }.count, a.isComplete ? "YES" : "no ",
               lowerGT.map { String(format: "%.2f", $0) } ?? "  - ", a.guidance.text)
    }

    // MARK: The blind-spot behaviour on the bun

    func testSteepOnlyStaysIncompleteLowRingCompletes() {
        let (scene, centre, radius) = Synth.sphereScene()

        // Noisy sensor model (the numbers the app would see).
        let e = CoverageEngine()
        let (_, t1) = scan(e, scene: scene, elevations: steep, passes: 2)
        _ = e.analyze()
        let a1 = e.analyze(wantOverlay: true)
        print(line("steep only (2 passes, 538 frames)", e, a1))
        XCTAssertEqual(a1.sectors.filter { $0.occupied }.count, 8, "all 8 sectors hold food")
        XCTAssertEqual(a1.sectors.filter { $0.lowSeen }.count, 0, "a steep-only scan has no low-band evidence in any sector")
        XCTAssertFalse(a1.isComplete)
        XCTAssertEqual(a1.completion, 0, accuracy: 1e-9, "completion is zero without low-band evidence")
        XCTAssertGreaterThan(a1.densityShare, 0.85, "the point density alone looks fine: this is exactly the blind spot")
        XCTAssertEqual(a1.guidance.kind, .lowerAndScan)
        XCTAssertTrue(a1.guidance.text.hasPrefix("Lower the phone and scan"), a1.guidance.text)
        XCTAssertEqual(abs(a1.tableY ?? 9), 0, accuracy: 0.003, "table plane found at y = 0")
        // Display: nothing may look green while the low band is missing.
        XCTAssertGreaterThan(a1.overlayCount, 1000)
        var greenish = 0
        for i in 0..<a1.overlayCount where a1.overlayColors[3 * i] < 1 { greenish += 1 }
        XCTAssertEqual(greenish, 0, "steep-only food voxels are drawn red/yellow, never green")

        // Add the low ring.
        let (_, _) = scan(e, scene: scene, elevations: low, passes: 2, seed: 12, t0: t1)
        _ = e.analyze()
        let a2 = e.analyze(wantOverlay: true)
        print(line("steep + low ring (+538 frames)", e, a2))
        XCTAssertEqual(a2.sectors.filter { $0.lowSeen }.count, 8, "every sector is now seen from the low band")
        XCTAssertGreaterThanOrEqual(a2.completion, 0.95)
        XCTAssertTrue(a2.isComplete)
        XCTAssertEqual(a2.guidance.kind, .covered)
        XCTAssertEqual(a2.guidance.text, CoverageGuidanceBuilder.coveredText)
        XCTAssertEqual(a2.itemShares.count, 1, "one bun = one item")
        XCTAssertGreaterThanOrEqual(a2.minItemShare, 0.95)
        XCTAssertNotNil(e.completionReachedAt)
        var green = 0
        for i in 0..<a2.overlayCount where a2.overlayColors[3 * i] < 0.5 { green += 1 }
        XCTAssertGreaterThan(Double(green) / Double(a2.overlayCount), 0.8, "most of the surface is green at completion")

        // Independent check against the ground-truth surface (noise-free sensor, exactly the same orbits).
        let eS = CoverageEngine(), eB = CoverageEngine()
        let (_, tt) = scan(eS, scene: scene, elevations: steep, passes: 2, noise: .none)
        let steepLower = Synth.sphereSeenFraction(engine: eS, centre: centre, radius: radius, lower: true)
        _ = scan(eB, scene: scene, elevations: steep, passes: 2, noise: .none)
        _ = scan(eB, scene: scene, elevations: low, passes: 2, noise: .none, seed: 12, t0: tt)
        let bothLower = Synth.sphereSeenFraction(engine: eB, centre: centre, radius: radius, lower: true)
        let bothAll = Synth.sphereSeenFraction(engine: eB, centre: centre, radius: radius, lower: false)
        let aS = eS.analyze(), aB = eB.analyze()
        print(line("noise-free steep only", eS, aS, lowerGT: steepLower))
        print(line("noise-free steep + low", eB, aB, lowerGT: bothLower))
        XCTAssertLessThan(steepLower, 0.70, "true lower-hemisphere coverage of a steep-only scan is poor")
        XCTAssertGreaterThan(bothLower, 0.95)
        XCTAssertGreaterThan(bothAll, 0.95)
        XCTAssertFalse(aS.isComplete)
        XCTAssertTrue(aB.isComplete)
    }

    func testMidElevationAloneIsNotEnough() {
        let (scene, _, _) = Synth.sphereScene()
        let e = CoverageEngine()
        _ = scan(e, scene: scene, elevations: [36, 44, 50], passes: 2)
        _ = e.analyze()
        let a = e.analyze()
        print(line("mid only 36-50 deg (2 passes)", e, a))
        XCTAssertEqual(a.sectors.filter { $0.lowSeen }.count, 0)
        XCTAssertFalse(a.isComplete)
        XCTAssertLessThan(a.completion, 0.75)
        XCTAssertEqual(a.guidance.kind, .lowerAndScan)
    }

    func testLowOnlyScanCompletes() {
        let (scene, centre, radius) = Synth.sphereScene()
        let e = CoverageEngine()
        _ = scan(e, scene: scene, elevations: low, passes: 2, noise: .none)
        let gt = Synth.sphereSeenFraction(engine: e, centre: centre, radius: radius, lower: true)
        let a = e.analyze()
        print(line("noise-free low only", e, a, lowerGT: gt))
        XCTAssertTrue(a.isComplete)
        XCTAssertGreaterThan(gt, 0.95)
    }

    // MARK: Guidance names the missing side

    func testPartialLowArcGuidanceNamesMissingSide() {
        let (scene, _, _) = Synth.sphereScene()
        for (arcEnd, label) in [(200.0, "low arc 0-200 deg"), (110.0, "low arc 0-110 deg")] {
            let e = CoverageEngine()
            _ = scan(e, scene: scene, elevations: steep, passes: 2)
            let (lastLow, _) = scan(e, scene: scene, elevations: low, azRange: 0...arcEnd, passes: 2, seed: 21, t0: 100)
            XCTAssertNotNil(lastLow)
            _ = e.analyze()
            let a = e.analyze()
            print(line(label, e, a))
            print("[covtest]    lowShare per sector:", a.sectors.map { String(format: "%.2f", $0.lowShare) }.joined(separator: " "))
            XCTAssertFalse(a.isComplete)
            let missing = a.sectors.indices.filter { a.sectors[$0].occupied && !a.sectors[$0].lowSeen }
            let seen = a.sectors.indices.filter { a.sectors[$0].lowSeen }
            XCTAssertFalse(missing.isEmpty, "some sector must be missing after a partial arc")
            XCTAssertFalse(seen.isEmpty, "the sectors on the scanned side are low-seen")
            XCTAssertTrue([.lowerAndScan, .keepLowAndScan].contains(a.guidance.kind))
            guard let tgt = a.guidance.targetSector, let rel = a.guidance.relativeDegrees, let camAz = a.cameraAzimuth else {
                XCTFail("guidance must name a target sector"); continue
            }
            XCTAssertTrue(missing.contains(tgt), "the guidance target is a missing sector")
            // It is the nearest missing sector in angle from the camera.
            func dist(_ s: Int) -> Double { abs(CovAngle.wrap(CovAngle.binCentre(s, bins: 8) - camAz)) }
            XCTAssertEqual(dist(tgt), missing.map(dist).min()!, accuracy: 1e-9)
            // The side word agrees with an independent geometric check from the real camera matrix of the last frame:
            // where would the camera have to stand (same distance, same side as the sector) and is that left or right of it?
            let pose = lastLow!
            let m = Synth.lookAt(pose.eye, pose.target)
            let right = CovVec3(m[0], m[4], m[8])
            let o = e.sectorOrigin!
            let dCam = CovVec3(pose.eye.x - o.x, 0, pose.eye.z - o.z).length
            let th = CovAngle.binCentre(tgt, bins: 8)
            let q = CovVec3(o.x + dCam * cos(th), pose.eye.y, o.z + dCam * sin(th))
            let side = (q - pose.eye).dot(right)          // > 0: to the camera's right
            let word = CoverageGuidanceBuilder.side(rel, cfg: e.config)
            print("[covtest]    \(label): camera az \(Int(camAz * 180 / .pi)) deg, target sector \(tgt), relative \(Int(rel)) deg, text \"\(a.guidance.text)\", geometric side \(side > 0 ? "right" : "left")")
            if word == "left" || word == "right" {
                XCTAssertEqual(word, side > 0 ? "right" : "left", "guidance side must match the camera matrix geometry")
                XCTAssertTrue(a.guidance.text.contains(word))
            }
            XCTAssertEqual(rel > 0, side < 0 || word == "this" || word == "far" || abs(rel) < 1, "sign of the relative angle: positive = left")
            // Finish the ring: the remaining arc turns everything green and fires completion.
            let (_, _) = scan(e, scene: scene, elevations: low, azRange: arcEnd...360, passes: 2, seed: 22, t0: 200)
            _ = e.analyze()
            let b = e.analyze()
            print(line(label + " + the rest of the ring", e, b))
            XCTAssertEqual(b.sectors.filter { $0.lowSeen }.count, 8)
            XCTAssertTrue(b.isComplete)
        }
    }

    /// A low arc over a third of the ring (no steep views at all) must not complete: part of the ring was never visited.
    func testPartialRingCannotComplete() {
        let (scene, _, _) = Synth.sphereScene()
        let e = CoverageEngine()
        let (lastPose, t1) = scan(e, scene: scene, elevations: low, azRange: 0...120, passes: 3)
        _ = e.analyze()
        let a = e.analyze()
        let occ = a.sectors.filter { $0.occupied }, seen = a.sectors.filter { $0.lowSeen }
        print(line("low arc 0-120 deg only (3 passes)", e, a))
        print("[covtest]    ringShare \(a.ringShare), camera frames per azimuth bin \(a.cameraBinFrames), occupied sectors \(occ.count), low-seen \(seen.count), sector criterion alone satisfied: \(occ.count == seen.count)")
        XCTAssertLessThan(a.ringShare, 1)
        XCTAssertFalse(a.isComplete)
        XCTAssertLessThan(a.completion, 0.6)
        XCTAssertFalse(a.guidance.text.isEmpty)
        // walk the rest of the ring at low elevation: now it completes
        _ = scan(e, scene: scene, elevations: low, azRange: 120...360, passes: 3, seed: 51, t0: t1)
        _ = e.analyze()
        let b = e.analyze()
        print(line("low arc 0-120 + 120-360 deg", e, b))
        XCTAssertEqual(b.ringShare, 1)
        XCTAssertTrue(b.isComplete)
    }

    /// The "go around" guidance (sectors fine, camera ring incomplete) on a hand-built analysis: nearest unvisited camera bin, with the
    /// side word checked against real camera matrices. (A scan where it bites needs empty sectors exactly at the unvisited bins; the
    /// scenes here fill every sector, so the sector criterion catches partial rings first, see testPartialRingCannotComplete...)
    func testGoAroundGuidanceNamesNearestUnvisitedBin() {
        let (scene, _, _) = Synth.sphereScene()
        let e = CoverageEngine()
        _ = scan(e, scene: scene, elevations: steep + low, passes: 1)
        var a = e.analyze()
        XCTAssertTrue(a.isComplete)
        for camDeg in [-150.0, -60.0, 20.0, 100.0, 170.0] {
            var b = a
            b.isComplete = false
            b.ringShare = 0.5
            b.cameraBinFrames = [9, 9, 9, 0, 0, 0, 9, 9]          // bins 3, 4, 5 (azimuth -45 .. +90 deg) not visited
            b.cameraAzimuth = camDeg * Double.pi / 180
            b.cameraElevationDeg = 20
            for i in b.sectors.indices { b.sectors[i].occupied = true; b.sectors[i].lowSeen = true }
            let g = CoverageGuidanceBuilder.make(analysis: b, trackingNormal: true, medianRange: 0.35, cfg: e.config)
            XCTAssertEqual(g.kind, .goAround)
            let tgt = g.targetSector!
            XCTAssertTrue([3, 4, 5].contains(tgt))
            func dist(_ s: Int) -> Double { abs(CovAngle.wrap(CovAngle.binCentre(s, bins: 8) - b.cameraAzimuth!)) }
            XCTAssertEqual(dist(tgt), [3, 4, 5].map(dist).min()!, accuracy: 1e-12, "nearest unvisited bin")
            // geometry check with a real camera matrix at that azimuth
            let eye = Synth.eye(azimuth: b.cameraAzimuth!, elevationDeg: 20, dist: 0.35, target: .zero)
            let m = Synth.lookAt(eye, .zero)
            let right = CovVec3(m[0], m[4], m[8])
            let th = CovAngle.binCentre(tgt, bins: 8)
            let q = CovVec3(0.35 * cos(th), eye.y, 0.35 * sin(th))
            let word = CoverageGuidanceBuilder.side(g.relativeDegrees!, cfg: e.config)
            if word == "left" || word == "right" {
                XCTAssertEqual(word, (q - eye).dot(right) > 0 ? "right" : "left", "camera at \(camDeg) deg")
                XCTAssertTrue(g.text.contains(word), g.text)
            }
            print("[covtest]    go-around from camera az \(Int(camDeg)) deg: \"\(g.text)\" (bin \(tgt), relative \(Int(g.relativeDegrees!)) deg)")
        }
        // and the state machine ordering: a missing sector outranks the ring
        a.isComplete = false; a.ringShare = 0.5; a.cameraBinFrames = [9, 0, 9, 9, 9, 9, 9, 9]
        a.sectors[2].lowSeen = false
        let g2 = CoverageGuidanceBuilder.make(analysis: a, trackingNormal: true, medianRange: 0.35, cfg: e.config)
        XCTAssertTrue([.lowerAndScan, .keepLowAndScan].contains(g2.kind))
        XCTAssertEqual(g2.targetSector, 2)
    }

    // MARK: ROI and cap

    func testRoiIgnoresOutsideAndAboveAndCapIsRespected() {
        // A distractor sphere 0.32 m from the plate centre (outside the 0.20 m ROI) and a floating ball 0.30 m above the table
        // (inside the cylinder, above the 0.15 m ROI height).
        let (scene, _, _) = Synth.sphereScene(extra: [SphereShape(c: CovVec3(0.32, 0.04, 0), r: 0.04),
                                                      SphereShape(c: CovVec3(0, 0.30, 0), r: 0.03)])
        let e = CoverageEngine()
        _ = scan(e, scene: scene, elevations: steep + low, passes: 1)
        let a = e.analyze()
        let c = e.centre!, vs = e.config.voxelSize
        var farthest = 0.0, maxX = -1.0
        for i in 0..<e.table.count {
            let (ix, _, iz) = CovKey.unpack(e.table.keys[i])
            let x = (Double(ix) + 0.5) * vs, z = (Double(iz) + 0.5) * vs
            farthest = max(farthest, ((x - c.x) * (x - c.x) + (z - c.z) * (z - c.z)).squareRoot())
            maxX = max(maxX, x)
        }
        print("[covtest] ROI: farthest stored voxel \(String(format: "%.3f", farthest)) m from the centre (radius 0.200), max x \(String(format: "%.3f", maxX)) (distractor spans 0.28-0.36)")
        XCTAssertLessThanOrEqual(farthest, e.config.roiRadius + vs)
        XCTAssertLessThan(maxX, 0.25, "no voxel of the distractor sphere was stored")
        XCTAssertGreaterThan(a.ignoredVoxels, 0, "the floating ball sits in the cylinder but above the ROI height: ignored at analysis")
        // none of the floating ball counts as food
        XCTAssertLessThan(a.foodVoxels, 5000)

        // Cap.
        var cfg = CoverageConfig(); cfg.maxVoxels = 2500
        let capped = CoverageEngine(config: cfg)
        _ = scan(capped, scene: scene, elevations: steep, passes: 1)
        XCTAssertEqual(capped.table.count, 2500)
        XCTAssertTrue(capped.table.capHit)
        let refusedBefore = capped.table.refusedObservations
        XCTAssertGreaterThan(refusedBefore, 0)
        _ = scan(capped, scene: scene, elevations: low, passes: 1, seed: 31, t0: 100)
        XCTAssertEqual(capped.table.count, 2500, "the map never grows past the cap")
        XCTAssertGreaterThan(capped.table.refusedObservations, refusedBefore)
        let ac = capped.analyze()
        XCTAssertTrue(ac.capHit)
        XCTAssertEqual(ac.voxelCount, 2500)
        if !ac.isComplete { XCTAssertEqual(ac.guidance.kind, .mapFull) }
        let s = capped.summary(framesDropped: 0)
        XCTAssertTrue(s.capHit)
        XCTAssertEqual(s.config.maxVoxels, 2500)
    }

    // MARK: A plate with two items

    func testPlateWithTwoItems() {
        let scene = Synth.plateScene()
        let tgt = CovVec3(0, 0.04, 0)
        let e = CoverageEngine()
        let (_, t1) = scan(e, scene: scene, elevations: steep, passes: 2, target: tgt)
        _ = e.analyze()
        let a1 = e.analyze()
        print(line("plate+2 items steep only", e, a1))
        print("[covtest]    tableY \(a1.tableY ?? -1), sector food voxels:", a1.sectors.map { "\($0.foodVoxels)" }.joined(separator: " "))
        XCTAssertEqual(a1.tableY ?? 9, 0, accuracy: 0.004, "table plane found below the plate, not at plate height 0.018")
        XCTAssertEqual(a1.sectors.filter { $0.lowSeen }.count, 0)
        XCTAssertFalse(a1.isComplete)
        let (_, _) = scan(e, scene: scene, elevations: low, passes: 2, seed: 41, t0: t1, target: tgt)
        _ = e.analyze()
        let a2 = e.analyze()
        print(line("plate+2 items steep + low", e, a2))
        print("[covtest]    lowShare:", a2.sectors.map { String(format: "%.2f", $0.lowShare) }.joined(separator: " "))
        XCTAssertEqual(a2.sectors.filter { $0.lowSeen }.count, a2.sectors.filter { $0.occupied }.count)
        XCTAssertTrue(a2.isComplete)
        // The per-item rule (LOW_RING.md item coverage >= 0.95, BAYES_FUSION.md "every item"): the sphere and the box are
        // separate items and each of them is covered.
        print("[covtest]    items:", zip(a2.itemFoodVoxels, a2.itemShares).map { String(format: "%d vox %.3f", $0, $1) }.joined(separator: " | "))
        XCTAssertGreaterThanOrEqual(a2.itemShares.count, 2)
        XCTAssertGreaterThanOrEqual(a2.minItemShare, 0.95)
    }

    // MARK: Re-centre

    func testRecentreMovesRoiAndPurgesOutsideVoxels() {
        let scene = Synth.plateScene()
        let e = CoverageEngine()
        // Start looking 0.12 m to the side of the plate centre.
        _ = scan(e, scene: scene, elevations: [55], azRange: 0...360, passes: 1, target: CovVec3(0.12, 0.02, 0))
        let c0 = e.centre!
        XCTAssertGreaterThan(CovVec3(c0.x, 0, c0.z).length, 0.05, "initial centre is off the plate centre")
        _ = e.analyze()
        let n0 = e.table.count
        XCTAssertNotNil(e.tableY)
        e.requestRecentre()
        // One frame looking down at the plate centre; the optical axis meets the table plane at the centre.
        var rng = SplitMix(2)
        let eye = Synth.eye(azimuth: 1.0, elevationDeg: 50, dist: 0.40, target: CovVec3(0, 0, 0))
        e.process(Synth.render(scene, pose: CamPose(eye: eye, target: CovVec3(0, 0, 0)), noise: NoiseModel(), rng: &rng, timestamp: 50))
        let c1 = e.centre!
        print("[covtest] recentre: centre \(String(format: "(%.3f, %.3f)", c0.x, c0.z)) -> \(String(format: "(%.3f, %.3f)", c1.x, c1.z)); voxels \(n0) -> \(e.table.count)")
        XCTAssertEqual(c1.x, 0, accuracy: 0.01); XCTAssertEqual(c1.z, 0, accuracy: 0.01)
        XCTAssertEqual(c1.y, e.tableY!, accuracy: 1e-9, "re-centre uses the ray hit on the known table plane")
        XCTAssertFalse(e.recentreRequested)
        let vs = e.config.voxelSize
        for i in 0..<e.table.count {
            let (ix, _, iz) = CovKey.unpack(e.table.keys[i])
            let dx = (Double(ix) + 0.5) * vs - c1.x, dz = (Double(iz) + 0.5) * vs - c1.z
            XCTAssertLessThanOrEqual((dx * dx + dz * dz).squareRoot(), e.config.roiRadius + vs)
        }
    }
}
