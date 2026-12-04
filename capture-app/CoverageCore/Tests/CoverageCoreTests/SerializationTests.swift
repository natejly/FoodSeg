import XCTest
@testable import CoverageCore

final class SerializationTests: XCTestCase {
    func smallScan(maxVoxels: Int = 400_000) -> CoverageEngine {
        let (scene, _, _) = Synth.sphereScene()
        var cfg = CoverageConfig(); cfg.maxVoxels = maxVoxels
        let e = CoverageEngine(config: cfg)
        var rng = SplitMix(5), r = SplitMix(6)
        let poses = Synth.orbit(elevations: [60, 20], azStepDeg: 12, target: CovVec3(0, 0.03, 0), rng: &r)
        Synth.feed(e, scene: scene, poses: poses, noise: NoiseModel(), rng: &rng)
        return e
    }

    struct MetaBefore: Encodable { let formatVersion = 1; let app = "FoodScan"; var savedFrames: Int? }
    struct MetaAfter: Encodable { let formatVersion = 1; let app = "FoodScan"; var savedFrames: Int?; var guideMode: String?; var coverage: CoverageSummary? }

    func testSummaryRoundTripAndAdditiveMetaKey() throws {
        let e = smallScan()
        let s = e.summary(framesDropped: 3, voxelDumpFile: "coverage_voxels.bin")
        XCTAssertEqual(s.schema, "coverage_summary_v1")
        XCTAssertEqual(s.framesDropped, 3)
        XCTAssertEqual(s.framesProcessed, e.framesProcessed)
        XCTAssertEqual(s.config, e.config)
        XCTAssertEqual(s.sectorLowSeen.count, 8)
        XCTAssertEqual(s.countHistogram.count, s.countHistogramEdges.count)
        XCTAssertEqual(s.countHistogram.reduce(0, +) + s.tentativeVoxelCount + s.unsupportedVoxelCount + s.ignoredVoxelCount, s.voxelCount,
                       "every stored voxel is in exactly one bucket")
        let enc = JSONEncoder(); enc.outputFormatting = [.prettyPrinted, .sortedKeys]
        let data = try enc.encode(s)
        let back = try JSONDecoder().decode(CoverageSummary.self, from: data)
        XCTAssertEqual(back, s)
        // The JSON a Python reader sees.
        let obj = try JSONSerialization.jsonObject(with: data) as! [String: Any]
        for k in ["completionPercent", "sectorLowSeen", "countHistogram", "capHit", "scanSeconds", "voxelCount", "config", "tableHeightM", "binsHistogram"] {
            XCTAssertNotNil(obj[k], k)
        }
        // Embedded in a meta.json-like struct: with no coverage the output is byte identical to the old struct; with coverage
        // the only change is the extra "coverage" key (every existing key keeps its value).
        let before = try enc.encode(MetaBefore(savedFrames: 12))
        let afterNil = try enc.encode(MetaAfter(savedFrames: 12, coverage: nil))
        XCTAssertEqual(before, afterNil, "coverage off: meta.json bytes unchanged")
        let afterSome = try JSONSerialization.jsonObject(with: try enc.encode(MetaAfter(savedFrames: 12, coverage: s))) as! [String: Any]
        let beforeObj = try JSONSerialization.jsonObject(with: before) as! [String: Any]
        for (k, v) in beforeObj { XCTAssertEqual("\(v)", "\(afterSome[k]!)", "existing key \(k) unchanged") }
        XCTAssertEqual(Set(afterSome.keys).subtracting(beforeObj.keys), ["coverage"])
    }

    func testVoxelDumpRoundTripAndRestore() throws {
        let e = smallScan()
        _ = e.analyze()
        let a = e.analyze()
        let dump = CoverageDump.encode(engine: e)
        XCTAssertEqual(dump.count, CoverageDump.headerSize + e.table.count * CoverageDump.recordSize)
        let (h, entries) = try XCTUnwrap(CoverageDump.decode(dump))
        XCTAssertEqual(h.count, e.table.count)
        XCTAssertEqual(h.azimuthBins, 8)
        XCTAssertEqual(Double(h.voxelSize), 0.004, accuracy: 1e-7)
        XCTAssertEqual(Double(h.tableY), e.tableY!, accuracy: 1e-6)
        XCTAssertEqual(Double(h.centre[0]), e.centre!.x, accuracy: 1e-6)
        for (i, r) in entries.enumerated() {
            XCTAssertEqual(CovKey.pack(Int(r.ix), Int(r.iy), Int(r.iz)), e.table.keys[i])
            XCTAssertEqual(r.mask, e.table.masks[i]); XCTAssertEqual(r.count, e.table.counts[i])
        }
        let r = try XCTUnwrap(CoverageDump.restore(dump, config: e.config, cameraBinFrames: e.cameraBinFrames))
        XCTAssertEqual(r.table.count, e.table.count)
        _ = r.analyze()
        let b = r.analyze()
        XCTAssertEqual(b.completion, a.completion, accuracy: 1e-9)
        XCTAssertEqual(b.foodVoxels, a.foodVoxels)
        XCTAssertEqual(b.sectors.map { $0.lowSeen }, a.sectors.map { $0.lowSeen })
        XCTAssertEqual(b.countHistogram, a.countHistogram)
        // garbage / truncation / wrong config are rejected
        XCTAssertNil(CoverageDump.decode(Data([1, 2, 3])))
        XCTAssertNil(CoverageDump.decode(dump.dropLast(5)))
        var badMagic = dump; badMagic[0] = 0x00
        XCTAssertNil(CoverageDump.decode(badMagic))
        var other = e.config; other.azimuthBins = 6
        XCTAssertNil(CoverageDump.restore(dump, config: other))
    }

    /// Writes a tiny capped scan (summary as it appears under "coverage" in meta.json + the voxel dump) for the Python reader test.
    func testWriteFixtureForPythonReaderWhenAsked() throws {
        guard let dir = ProcessInfo.processInfo.environment["COVERAGE_FIXTURE_DIR"] else { return }
        let e = smallScan(maxVoxels: 1000)
        let s = e.summary(framesDropped: 2, voxelDumpFile: "coverage_voxels.bin")
        XCTAssertTrue(s.capHit)
        let enc = JSONEncoder(); enc.outputFormatting = [.prettyPrinted, .sortedKeys]
        try FileManager.default.createDirectory(atPath: dir, withIntermediateDirectories: true)
        try enc.encode(MetaAfter(savedFrames: 40, guideMode: s.guideMode, coverage: s)).write(to: URL(fileURLWithPath: dir + "/meta.json"))
        // base64 text, so no binary file is committed
        try CoverageDump.encode(engine: e).base64EncodedString().write(toFile: dir + "/coverage_voxels.bin.b64", atomically: true, encoding: .utf8)
    }
}
