import Foundation

/// What is written into meta.json under the key "coverage" at the end of a scan (additive; no existing key changes).
/// Keys are camelCase like the rear-mode meta.json.
struct CoverageSummary: Codable, Equatable {
    var schema = "coverage_summary_v1"
    /// The exact configuration the scan ran with.
    var config: CoverageConfig
    /// "guided" | "free" | "off" (never "off" here: no summary is written then). In a "free" scan the guide was hidden from
    /// the user; this summary is what it would have shown.
    var guideMode: String
    /// Live "surface covered" percentage at the end of the scan, 0...100 (key name kept from schema v1; not a claim of
    /// completeness).
    var completionPercent: Double
    /// Share of food voxels at full score, 0...100 (pooled over all food).
    var densityFullPercent: Double
    /// Items (26-connected food components of at least `config.minItemVoxels` voxels, largest first): voxel counts and the
    /// covered share of each, 0...100; `minItemPercent` is the smallest (the pooled share when there is no item).
    var itemFoodVoxels: [Int]
    var itemCoveredPercent: [Double]
    var minItemPercent: Double
    /// Mean sector score, 0...100.
    var sectorPercent: Double
    /// Share of camera azimuth bins visited, 0...100, and the frames per bin.
    var ringPercent: Double
    var cameraBinFrames: [Int]
    /// The "surface covered" rule was satisfied at the end / at any time during the scan (and when, seconds after the first
    /// frame). Key name kept from schema v1.
    var completeAtEnd: Bool
    var completionReachedSeconds: Double?
    var sectorOccupied: [Bool]
    var sectorLowSeen: [Bool]
    var sectorLowShare: [Double]
    var sectorFoodVoxels: [Int]
    var voxelCount: Int
    var foodVoxelCount: Int
    var tentativeVoxelCount: Int
    var unsupportedVoxelCount: Int
    var ignoredVoxelCount: Int
    /// Bucket lower edges of `countHistogram` (observations per voxel).
    var countHistogramEdges: [Int]
    var countHistogram: [Int]
    /// Food voxels by number of distinct direction bins (index = bins, last = that many or more).
    var binsHistogram: [Int]
    /// Food voxels with at least one observation in elevation band 0 (low) / 1 / 2 (high).
    var bandFoodVoxels: [Int]
    var capHit: Bool
    var refusedObservations: Int
    var tableHeightM: Double?
    /// Height of the dish slab (plate surface) that was excluded from the food set, nil if none was found.
    var dishHeightM: Double?
    var roiCentre: [Double]?
    var sectorOrigin: [Double]?
    var scanSeconds: Double
    var framesProcessed: Int
    /// Frames the app skipped because the coverage queue was busy.
    var framesDropped: Int
    var samplesInserted: Int
    /// File name of the optional voxel dump next to meta.json (nil when it was not written).
    var voxelDumpFile: String?

    static func make(engine: CoverageEngine, analysis a: CoverageAnalysis, framesDropped: Int,
                     voxelDumpFile: String? = nil, guideMode: String = CoverageGuideMode.guided.rawValue) -> CoverageSummary {
        CoverageSummary(
            config: engine.config,
            guideMode: guideMode,
            completionPercent: a.completion * 100,
            densityFullPercent: a.densityShare * 100,
            itemFoodVoxels: a.itemFoodVoxels,
            itemCoveredPercent: a.itemShares.map { $0 * 100 },
            minItemPercent: a.minItemShare * 100,
            sectorPercent: a.sectorShare * 100,
            ringPercent: a.ringShare * 100,
            cameraBinFrames: a.cameraBinFrames,
            completeAtEnd: a.isComplete,
            completionReachedSeconds: engine.completionReachedAt,
            sectorOccupied: a.sectors.map { $0.occupied },
            sectorLowSeen: a.sectors.map { $0.lowSeen },
            sectorLowShare: a.sectors.map { $0.lowShare },
            sectorFoodVoxels: a.sectors.map { $0.foodVoxels },
            voxelCount: a.voxelCount,
            foodVoxelCount: a.foodVoxels,
            tentativeVoxelCount: a.tentativeVoxels,
            unsupportedVoxelCount: a.unsupportedVoxels,
            ignoredVoxelCount: a.ignoredVoxels,
            countHistogramEdges: CoverageEngine.countHistogramEdges,
            countHistogram: a.countHistogram,
            binsHistogram: a.binsHistogram,
            bandFoodVoxels: a.bandVoxels,
            capHit: a.capHit,
            refusedObservations: a.refusedObservations,
            tableHeightM: a.tableY,
            dishHeightM: a.dishY,
            roiCentre: a.centre.map { [$0.x, $0.y, $0.z] },
            sectorOrigin: a.sectorOrigin.map { [$0.x, $0.y, $0.z] },
            scanSeconds: engine.scanSeconds,
            framesProcessed: engine.framesProcessed,
            framesDropped: framesDropped,
            samplesInserted: engine.samplesInserted,
            voxelDumpFile: voxelDumpFile)
    }
}

extension CoverageEngine {
    /// Final summary (runs one analysis pass without the overlay).
    func summary(framesDropped: Int, voxelDumpFile: String? = nil,
                 guideMode: String = CoverageGuideMode.guided.rawValue) -> CoverageSummary {
        CoverageSummary.make(engine: self, analysis: analyze(), framesDropped: framesDropped, voxelDumpFile: voxelDumpFile,
                             guideMode: guideMode)
    }
}

/// Compact binary dump of the voxel map (optional, off by default).
///
/// Little endian. Header (40 bytes): magic "CVX1", UInt32 version (1), UInt32 voxel count, UInt32 azimuthBins,
/// Float32 voxelSize, Float32 centre x, y, z (NaN when unknown), Float32 tableY (NaN when unknown), UInt32 reserved.
/// Then `count` records of 17 bytes: Int32 ix, iy, iz (world grid index; voxel centre = (i + 0.5) * voxelSize),
/// UInt32 direction mask (bit = band * azimuthBins + azimuthBin, band 0 = low), UInt8 observation count.
enum CoverageDump {
    static let magic: [UInt8] = [0x43, 0x56, 0x58, 0x31]  // "CVX1"
    static let headerSize = 40
    static let recordSize = 17

    struct Entry: Equatable { var ix: Int32, iy: Int32, iz: Int32; var mask: UInt32; var count: UInt8 }
    struct Header: Equatable {
        var count: Int
        var azimuthBins: Int
        var voxelSize: Float
        var centre: [Float]      // 3, NaN when unknown
        var tableY: Float        // NaN when unknown
    }

    static func encode(engine: CoverageEngine) -> Data {
        let t = engine.table
        var d = Data()
        d.reserveCapacity(headerSize + t.count * recordSize)
        d.append(contentsOf: magic)
        func u32(_ v: UInt32) { var x = v.littleEndian; withUnsafeBytes(of: &x) { d.append(contentsOf: $0) } }
        func f32(_ v: Float) { u32(v.bitPattern) }
        u32(1); u32(UInt32(t.count)); u32(UInt32(engine.config.azimuthBins))
        f32(Float(engine.config.voxelSize))
        let c = engine.centre
        f32(c.map { Float($0.x) } ?? .nan); f32(c.map { Float($0.y) } ?? .nan); f32(c.map { Float($0.z) } ?? .nan)
        f32(engine.tableY.map { Float($0) } ?? .nan)
        u32(0)
        for i in 0..<t.count {
            let (ix, iy, iz) = CovKey.unpack(t.keys[i])
            u32(UInt32(bitPattern: Int32(ix))); u32(UInt32(bitPattern: Int32(iy))); u32(UInt32(bitPattern: Int32(iz)))
            u32(t.masks[i])
            d.append(t.counts[i])
        }
        return d
    }

    static func decode(_ data: Data) -> (Header, [Entry])? {
        let b = [UInt8](data)
        guard b.count >= headerSize, Array(b[0..<4]) == magic else { return nil }
        func u32(_ o: Int) -> UInt32 {
            UInt32(b[o]) | UInt32(b[o + 1]) << 8 | UInt32(b[o + 2]) << 16 | UInt32(b[o + 3]) << 24
        }
        guard u32(4) == 1 else { return nil }
        let n = Int(u32(8))
        guard b.count == headerSize + n * recordSize else { return nil }
        let h = Header(count: n, azimuthBins: Int(u32(12)), voxelSize: Float(bitPattern: u32(16)),
                       centre: [Float(bitPattern: u32(20)), Float(bitPattern: u32(24)), Float(bitPattern: u32(28))],
                       tableY: Float(bitPattern: u32(32)))
        var out: [Entry] = []
        out.reserveCapacity(n)
        for i in 0..<n {
            let o = headerSize + i * recordSize
            out.append(Entry(ix: Int32(bitPattern: u32(o)), iy: Int32(bitPattern: u32(o + 4)), iz: Int32(bitPattern: u32(o + 8)),
                             mask: u32(o + 12), count: b[o + 16]))
        }
        return (h, out)
    }

    /// Rebuilds an engine (map, centre, table height) from a dump. Config must match the dump's bins / voxel size.
    /// `cameraBinFrames` (from the summary) restores the camera-ring state, which the dump itself does not carry.
    static func restore(_ data: Data, config: CoverageConfig, cameraBinFrames: [Int]? = nil) -> CoverageEngine? {
        guard let (h, entries) = decode(data), h.azimuthBins == config.sanitized().azimuthBins,
              abs(Double(h.voxelSize) - config.voxelSize) < 1e-6 else { return nil }
        var cfg = config
        cfg.maxVoxels = max(cfg.maxVoxels, h.count)
        let e = CoverageEngine(config: cfg)
        for r in entries {
            e.table.insertRaw(key: CovKey.pack(Int(r.ix), Int(r.iy), Int(r.iz)), mask: r.mask, count: r.count)
        }
        let c: CovVec3? = h.centre.allSatisfy({ $0.isFinite }) ? CovVec3(Double(h.centre[0]), Double(h.centre[1]), Double(h.centre[2])) : nil
        e.restore(centre: c, tableY: h.tableY.isFinite ? Double(h.tableY) : nil, cameraBinFrames: cameraBinFrames)
        return e
    }
}
