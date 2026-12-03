import XCTest
@testable import CoverageCore

final class CoreUnitTests: XCTestCase {

    // MARK: Score, colour

    func testScoreFormula() {
        let c = CoverageConfig.provisional   // fullCount 10, fullBins 3
        func s(_ count: Int, _ bits: Int) -> Double {
            CoverageEngine.score(count: count, mask: (UInt32(1) << UInt32(bits)) - 1, config: c)
        }
        XCTAssertEqual(s(10, 3), 1.0)
        XCTAssertEqual(s(255, 24), 1.0)
        XCTAssertEqual(s(5, 3), 0.5, accuracy: 1e-12)          // count is the weaker criterion
        XCTAssertEqual(s(10, 1), 1.0 / 3.0, accuracy: 1e-12)   // bins is the weaker criterion
        XCTAssertEqual(s(1, 1), 0.1, accuracy: 1e-12)
        XCTAssertTrue(CoverageEngine.isFull(count: 10, mask: 0b111, config: c))
        XCTAssertFalse(CoverageEngine.isFull(count: 9, mask: 0b111, config: c))
        XCTAssertFalse(CoverageEngine.isFull(count: 10, mask: 0b11, config: c))
    }

    func testColorMapRedYellowGreenAndMonotone() {
        let red = CovColor.rgb(score: 0), yellow = CovColor.rgb(score: 0.5), green = CovColor.rgb(score: 1)
        XCTAssertEqual([red.r, red.g, red.b], [1, 0, 0])
        XCTAssertEqual([yellow.r, yellow.g, yellow.b], [1, 1, 0])
        XCTAssertEqual([green.r, green.g, green.b], [0, 1, 0])
        XCTAssertEqual(CovColor.hex(score: 0), 0xFF0000)
        XCTAssertEqual(CovColor.hex(score: 1), 0x00FF00)
        var lastG: Float = -1, lastR: Float = 2
        for i in 0...100 {
            let c = CovColor.rgb(score: Double(i) / 100)
            XCTAssertGreaterThanOrEqual(c.g, lastG); XCTAssertLessThanOrEqual(c.r, lastR)
            lastG = c.g; lastR = c.r
        }
        XCTAssertEqual(CovColor.rgb(score: -3).r, 1); XCTAssertEqual(CovColor.rgb(score: 9).g, 1)
        XCTAssertEqual(CovColor.rgb(score: .nan).r, 1)
    }

    // MARK: Direction bins

    /// One noise-free frame of the bare table from a known camera: the voxel on the optical axis must carry exactly the
    /// bit (band, azimuth bin) of the camera direction as seen from that point.
    func testDirectionBitFromCameraElevationAndAzimuth() {
        let bins = 8
        // (elevation deg, expected band); azimuth = centre of bin 5
        for (elev, band) in [(15.0, 0), (42.0, 1), (70.0, 2), (29.0, 0), (31.0, 1), (54.0, 1), (56.0, 2)] {
            for azBin in [0, 5, 7] {
                let az = CovAngle.binCentre(azBin, bins: bins)
                var rng = SplitMix(3)
                let scene = Scene(shapes: [PlaneShape(y: 0.002)])
                let target = CovVec3(0.002, 0.002, 0.002)
                let eye = Synth.eye(azimuth: az, elevationDeg: elev, dist: 0.35, target: target)
                let e = CoverageEngine()
                e.process(Synth.render(scene, pose: CamPose(eye: eye, target: target), noise: .none, rng: &rng, timestamp: 0))
                let vs = e.config.voxelSize
                let key = CovKey.pack(Int((target.x / vs).rounded(.down)), Int((target.y / vs).rounded(.down)),
                                      Int((target.z / vs).rounded(.down)))
                guard let idx = e.table.find(key) else { XCTFail("no voxel on the optical axis"); continue }
                XCTAssertEqual(e.table.masks[idx], UInt32(1) << UInt32(band * bins + azBin),
                               "elevation \(elev) azBin \(azBin)")
            }
        }
    }

    /// The documented handedness (increasing azimuth = viewer's left) checked against real camera matrices.
    func testHandednessAgainstCameraMatrices() {
        for deg in stride(from: -170.0, through: 170.0, by: 20.0) {
            let a = deg * Double.pi / 180
            let eye = Synth.eye(azimuth: a, elevationDeg: 30, dist: 0.4, target: .zero)
            let m = Synth.lookAt(eye, .zero)
            let right = CovVec3(m[0], m[4], m[8])        // camera +X in world
            let left = right * -1
            let moved = eye + left * 0.01
            let a2 = atan2(moved.z, moved.x)
            XCTAssertGreaterThan(CovAngle.wrap(a2 - a), 0, "moving left must increase the azimuth (camera at \(deg) deg)")
        }
    }

    func testAngleHelpers() {
        XCTAssertEqual(CovAngle.wrap(3 * Double.pi), Double.pi, accuracy: 1e-12)
        XCTAssertEqual(CovAngle.wrap(-3 * Double.pi), Double.pi, accuracy: 1e-12)
        XCTAssertEqual(CovAngle.wrap(0.5), 0.5, accuracy: 1e-12)
        XCTAssertEqual(CovAngle.azimuthBin(dx: 1, dz: 0, bins: 8), 4)     // az 0 is the middle of the range
        XCTAssertEqual(CovAngle.azimuthBin(dx: -1, dz: -1e-9, bins: 8), 0)
        XCTAssertEqual(CovAngle.azimuthBin(dx: -1, dz: 1e-9, bins: 8), 7)
        XCTAssertEqual(CovAngle.binDistance(0, 7, bins: 8), 1)
        XCTAssertEqual(CovAngle.binDistance(1, 5, bins: 8), 4)
        XCTAssertEqual(CovBits.alignedLowMask(sector: 0, bins: 8, tol: 1), 0b1000_0011)
        XCTAssertEqual(CovBits.bandMask(1, bins: 8), 0xFF00)
        for k in [-1_000_000, -1, 0, 1, 999_999] {
            let (x, y, z) = CovKey.unpack(CovKey.pack(k, -k / 2, k / 3))
            XCTAssertEqual([x, y, z], [k, -k / 2, k / 3])
        }
    }

    // MARK: Voxel table

    func testVoxelTableCapSaturationAndLookup() {
        let t = VoxelTable(maxVoxels: 1000)
        var rng = SplitMix(5)
        var keys: [UInt64] = []
        for _ in 0..<1500 { keys.append(CovKey.pack(Int(rng.next() % 200) - 100, Int(rng.next() % 200) - 100, Int(rng.next() % 200) - 100)) }
        var accepted = Set<UInt64>()
        for k in keys { if t.observe(key: k, bit: 1) { accepted.insert(k) } }
        XCTAssertEqual(t.count, 1000)
        XCTAssertTrue(t.capHit)
        XCTAssertGreaterThan(t.refusedObservations, 0)
        XCTAssertEqual(accepted.count, 1000)
        for k in accepted { XCTAssertNotNil(t.find(k)) }
        // existing voxels still accumulate once the cap is hit
        let k0 = keys[0]
        let before = Int(t.counts[t.find(k0)!])
        XCTAssertTrue(t.observe(key: k0, bit: 2))
        XCTAssertEqual(Int(t.counts[t.find(k0)!]), before + 1)
        XCTAssertEqual(t.masks[t.find(k0)!] & 2, 2)
        // count saturates at 255
        for _ in 0..<400 { t.observe(key: k0, bit: 1) }
        XCTAssertEqual(t.counts[t.find(k0)!], 255)
        // rebuild keeps exactly the selected keys
        let keep = Set(accepted.prefix(300))
        t.rebuild { keep.contains($0) }
        XCTAssertEqual(t.count, 300)
        for k in keep { XCTAssertNotNil(t.find(k)) }
        XCTAssertNil(t.find(accepted.subtracting(keep).first!))
    }

    // MARK: Frame input

    func testFrameFromRecorderTypesScalesIntrinsicsLikePointCloud() {
        let K: [[Float]] = [[1500, 0, 960], [0, 1500, 720], [0, 0, 1]]
        let T: [[Float]] = [[1, 0, 0, 0.1], [0, 1, 0, 0.2], [0, 0, 1, 0.3], [0, 0, 0, 1]]
        let f = CoverageFrame(timestamp: 1, depthWidth: 256, depthHeight: 192, imageWidth: 1920, imageHeight: 1440,
                              intrinsics: K, transform: T, depth: [Float](repeating: 0.4, count: 256 * 192),
                              confidence: [UInt8](repeating: 2, count: 256 * 192))
        XCTAssertNotNil(f)
        XCTAssertEqual(f!.fx, 200, accuracy: 1e-9); XCTAssertEqual(f!.cx, 128, accuracy: 1e-9); XCTAssertEqual(f!.cy, 96, accuracy: 1e-9)
        XCTAssertEqual(f!.cameraToWorld[3], 0.1, accuracy: 1e-6); XCTAssertEqual(f!.cameraToWorld[11], 0.3, accuracy: 1e-6)
        XCTAssertTrue(f!.isValid)
        XCTAssertNil(CoverageFrame(timestamp: 1, depthWidth: 256, depthHeight: 192, imageWidth: 1920, imageHeight: 1440,
                                   intrinsics: K, transform: T, depth: [0.4], confidence: nil))
        XCTAssertNil(CoverageFrame(timestamp: 1, depthWidth: 4, depthHeight: 4, imageWidth: 16, imageHeight: 16,
                                   intrinsics: [[1, 2]], transform: T, depth: [Float](repeating: 1, count: 16), confidence: nil))
        // invalid frames are rejected without touching the map
        let e = CoverageEngine()
        var bad = f!; bad.cameraToWorld[0] = .nan
        XCTAssertFalse(e.process(bad).accepted)
        XCTAssertEqual(e.table.count, 0)
    }

    func testConfigSanitizeAndCodable() {
        var c = CoverageConfig()
        c.azimuthBins = 40; c.pixelStep = 0; c.voxelSize = 0; c.lowAlignTolBins = 99
        let s = c.sanitized()
        XCTAssertEqual(s.azimuthBins, 10); XCTAssertEqual(s.pixelStep, 1); XCTAssertGreaterThan(s.voxelSize, 0)
        XCTAssertLessThanOrEqual(s.lowAlignTolBins, 5)
        let data = try! JSONEncoder().encode(CoverageConfig.provisional)
        XCTAssertEqual(try! JSONDecoder().decode(CoverageConfig.self, from: data), CoverageConfig.provisional)
        // 3 bands x azimuthBins must fit the 32-bit mask
        XCTAssertLessThanOrEqual(3 * s.azimuthBins, 32)
    }

    // MARK: Guidance states that do not need a scan

    func testGuidanceLocatingHoldSteadyRangeHints() {
        var rng = SplitMix(9)
        let scene = Scene(shapes: [PlaneShape(y: 0), SphereShape(c: CovVec3(0, 0.045, 0), r: 0.045)])
        let e0 = CoverageEngine()
        XCTAssertEqual(e0.analyze().guidance.kind, .locating)

        func engine(dist: Double, tracking: Bool = true) -> CoverageEngine {
            let e = CoverageEngine()
            for i in 0..<12 {
                let eye = Synth.eye(azimuth: Double(i) * 0.1, elevationDeg: 45, dist: dist, target: CovVec3(0, 0.03, 0))
                e.process(Synth.render(scene, pose: CamPose(eye: eye, target: CovVec3(0, 0.03, 0)), noise: NoiseModel(),
                                       rng: &rng, timestamp: Double(i) / 15, trackingNormal: tracking))
            }
            return e
        }
        let far = engine(dist: 0.62)
        XCTAssertEqual(far.analyze().guidance.kind, .moveCloser)
        XCTAssertEqual(far.analyze().guidance.text, "Move closer")
        let near = engine(dist: 0.245)   // sphere top about 0.19 m from the camera (< moveBackRange)
        XCTAssertEqual(near.analyze().guidance.kind, .moveBack)
        let shaky = engine(dist: 0.35, tracking: false)
        XCTAssertEqual(shaky.analyze().guidance.kind, .holdSteady)
        XCTAssertEqual(shaky.analyze().guidance.text, "Hold steady")
        // tracking can also be overridden by the caller (the app passes the recorder's state)
        let ok = engine(dist: 0.35)
        XCTAssertNotEqual(ok.analyze().guidance.kind, .holdSteady)
        XCTAssertEqual(ok.analyze(trackingNormal: false).guidance.kind, .holdSteady)
    }
}
