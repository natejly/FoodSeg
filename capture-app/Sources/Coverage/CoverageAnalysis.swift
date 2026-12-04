import Foundation

struct CoverageSectorState: Codable, Equatable {
    /// Enough food voxels to take part in the completion test.
    var occupied = false
    /// Share of the sector's food voxels that were seen from the LOW band on the sector's side is >= lowShareFull.
    var lowSeen = false
    var foodVoxels = 0
    var lowAligned = 0
    var lowShare = 0.0
    var fullVoxels = 0
    var fullShare = 0.0
}

/// Result of one pass over the voxel map (plus the optional overlay arrays and the guidance line).
struct CoverageAnalysis {
    /// density x sector share x ring share x evidence, in 0...1, where density is the covered share of the worst item
    /// (`minItemShare`) when `itemwiseCompletion`, else the pooled `densityShare`. The user-visible label is
    /// "surface covered": a high value is NOT a claim that the scan is complete (docs/BAYES_FUSION.md, App constants).
    var completion = 0.0
    /// Share of food voxels at full score (count and direction diversity), pooled over all food.
    var densityShare = 0.0
    /// Items = 26-connected components of the food voxels with at least `minItemVoxels` voxels, largest first.
    var itemFoodVoxels: [Int] = []
    /// Covered share (full or next to a full voxel) of each item, same order as `itemFoodVoxels`.
    var itemShares: [Double] = []
    /// Smallest `itemShares` entry; the pooled `densityShare` when no component is large enough to count as an item.
    var minItemShare = 0.0
    /// Mean over occupied sectors of min(1, lowShare / lowShareFull).
    var sectorShare = 0.0
    /// Share of camera azimuth bins visited (1 when the ring requirement is off).
    var ringShare = 1.0
    var cameraBinFrames: [Int] = []
    /// The "surface covered" state (name kept from the first version; it does not mean the scan is complete).
    var isComplete = false
    var sectors: [CoverageSectorState]
    var voxelCount = 0
    var foodVoxels = 0
    /// Voxels inside the ROI that are not counted: seen too few times, or isolated (no neighbours).
    var tentativeVoxels = 0
    var unsupportedVoxels = 0
    var ignoredVoxels = 0
    var capHit = false
    var refusedObservations = 0
    var tableY: Double?
    /// Height (world y) of the detected dish slab centre, nil if none.
    var dishY: Double?
    /// ROI centre (fixed at scan start) and the origin the sectors are measured about (centroid of the food voxels).
    var centre: CovVec3?
    var sectorOrigin: CovVec3?
    /// Azimuth (rad) of the camera about the sector origin, and its elevation (deg) above the food.
    var cameraAzimuth: Double?
    var cameraElevationDeg: Double?
    /// Counts per `CoverageEngine.countHistogramEdges` bucket (counted voxels, food and table level).
    var countHistogram: [Int]
    /// Food voxels by number of distinct direction bins (index = bins, last bucket = that many or more).
    var binsHistogram: [Int]
    /// Food voxels with at least one observation in elevation band 0 / 1 / 2 (any azimuth).
    var bandVoxels: [Int]
    var overlayPositions: [Float] = []   // packed xyz
    var overlayColors: [Float] = []      // packed rgb 0...1
    var overlayCount = 0
    var guidance: CoverageGuidance
}

extension CoverageEngine {
    static let countHistogramEdges = [1, 2, 3, 4, 6, 8, 10, 12, 16, 24, 32, 64, 128, 255]
    static let binsHistogramSize = 13

    /// Per-voxel score in 0...1: min(1, count / fullCount, distinctDirectionBins / fullBins).
    static func score(count: Int, mask: UInt32, config c: CoverageConfig) -> Double {
        min(1, Double(count) / Double(c.fullCount), Double(mask.nonzeroBitCount) / Double(c.fullBins))
    }

    static func isFull(count: Int, mask: UInt32, config c: CoverageConfig) -> Bool {
        count >= c.fullCount && mask.nonzeroBitCount >= c.fullBins
    }

    /// Voxel classes of one analysis.
    private enum Cls: UInt8 { case outside = 0, tentative, unsupported, level, food }

    /// One pass set (table estimate, classification, statistics and, if asked, the overlay) over the whole map. Cost is
    /// linear in the voxel count; the app calls it at about 4 Hz from its coverage queue, never per frame.
    func analyze(trackingNormal: Bool? = nil, wantOverlay: Bool = false) -> CoverageAnalysis {
        let cfg = config
        let keys = table.keys, masks = table.masks, counts = table.counts
        let n = keys.count
        let vs = cfg.voxelSize
        let bins = cfg.azimuthBins
        estimateTable(keys: keys, counts: counts)

        let ctr = centre
        let r2 = cfg.roiRadius * cfg.roiRadius
        let ty = tableY

        // Sweep 1: classify every voxel; centroid of the food voxels.
        var cls = [UInt8](repeating: 0, count: n)
        var sumX = 0.0, sumZ = 0.0, nFood = 0
        for e in 0..<n {
            let (ix, iy, iz) = CovKey.unpack(keys[e])
            let y = (Double(iy) + 0.5) * vs
            if let c = ctr {
                let dx = (Double(ix) + 0.5) * vs - c.x, dz = (Double(iz) + 0.5) * vs - c.z
                if dx * dx + dz * dz > r2 { continue }
            }
            var isFood = false
            if let t = ty {
                let h = y - t
                if h < -cfg.tableBelowMargin || h > cfg.roiHeight { continue }
                // Food = the voxel's LOWER face is more than foodMinHeight above the table plane, so the noise tail of the
                // flat table (one or two voxel layers above it) never counts as food.
                isFood = Double(iy) * vs - t >= cfg.foodMinHeight
                if isFood, let slab = dishSlab, slab.contains(iy) { isFood = false }
            }
            let cnt = Int(counts[e])
            if cnt < cfg.minVoxelObservations { cls[e] = Cls.tentative.rawValue; continue }
            if cnt < cfg.fullCount && cfg.minNeighbours > 0 && !hasSupport(ix, iy, iz, need: cfg.minNeighbours) {
                cls[e] = Cls.unsupported.rawValue; continue
            }
            if isFood {
                cls[e] = Cls.food.rawValue
                sumX += (Double(ix) + 0.5) * vs; sumZ += (Double(iz) + 0.5) * vs; nFood += 1
            } else {
                cls[e] = Cls.level.rawValue
            }
        }
        // Covered = own full, or a face neighbour of an own-full voxel (depth noise spreads a surface over one or two extra
        // voxel layers whose counts stay below fullCount however long the scan; they are covered when the surface beside
        // them is). The error at a real frontier is one voxel (4 mm).
        var ownFull = [Bool](repeating: false, count: n)
        for e in 0..<n where cls[e] >= Cls.level.rawValue {
            ownFull[e] = Self.isFull(count: Int(counts[e]), mask: masks[e], config: cfg)
        }
        var covered = ownFull
        if cfg.dilateFull {
            for e in 0..<n where cls[e] >= Cls.level.rawValue && !ownFull[e] {
                let (ix, iy, iz) = CovKey.unpack(keys[e])
                if neighbourFull(ix, iy, iz, ownFull) { covered[e] = true }
            }
        }
        var origin = sectorOrigin ?? ctr
        if nFood >= 200, let c = ctr {
            origin = CovVec3(sumX / Double(nFood), c.y, sumZ / Double(nFood))
        }
        sectorOrigin = origin
        let ox = origin?.x ?? 0, oz = origin?.z ?? 0

        // Sweep 2: statistics.
        var sectorFood = [Int](repeating: 0, count: bins)
        var sectorLow = [Int](repeating: 0, count: bins)
        var sectorFull = [Int](repeating: 0, count: bins)
        var hist = [Int](repeating: 0, count: Self.countHistogramEdges.count)
        var binsHist = [Int](repeating: 0, count: Self.binsHistogramSize)
        var bandVox = [0, 0, 0]
        let bandMasks = (0..<3).map { CovBits.bandMask($0, bins: bins) }
        var food = 0, full = 0, tentative = 0, unsupported = 0, ignored = 0, drawable = 0
        for e in 0..<n {
            switch cls[e] {
            case Cls.outside.rawValue: ignored += 1
            case Cls.tentative.rawValue: tentative += 1
            case Cls.unsupported.rawValue: unsupported += 1
            default:
                let cnt = Int(counts[e]), m = masks[e]
                var bucket = 0
                for (i, edge) in Self.countHistogramEdges.enumerated() where cnt >= edge { bucket = i }
                hist[bucket] += 1
                if ty == nil { drawable += 1; continue }
                guard cls[e] == Cls.food.rawValue else { continue }
                let (ix, _, iz) = CovKey.unpack(keys[e])
                let s = CovAngle.azimuthBin(dx: (Double(ix) + 0.5) * vs - ox, dz: (Double(iz) + 0.5) * vs - oz, bins: bins)
                food += 1; drawable += 1
                sectorFood[s] += 1
                if covered[e] { full += 1; sectorFull[s] += 1 }
                if m & alignedLow[s] != 0 { sectorLow[s] += 1 }
                for b in 0..<3 where m & bandMasks[b] != 0 { bandVox[b] += 1 }
                binsHist[min(Self.binsHistogramSize - 1, m.nonzeroBitCount)] += 1
            }
        }

        var sectors = [CoverageSectorState](repeating: CoverageSectorState(), count: bins)
        var occupiedCount = 0, lowSeenCount = 0
        var sectorScoreSum = 0.0
        for s in 0..<bins {
            var st = CoverageSectorState()
            st.foodVoxels = sectorFood[s]
            st.lowAligned = sectorLow[s]
            st.fullVoxels = sectorFull[s]
            st.lowShare = sectorFood[s] > 0 ? Double(sectorLow[s]) / Double(sectorFood[s]) : 0
            st.fullShare = sectorFood[s] > 0 ? Double(sectorFull[s]) / Double(sectorFood[s]) : 0
            st.occupied = sectorFood[s] >= cfg.minSectorVoxels
            st.lowSeen = st.occupied && st.lowShare >= cfg.lowShareFull
            if st.occupied {
                occupiedCount += 1
                if st.lowSeen { lowSeenCount += 1 }
                sectorScoreSum += min(1, st.lowShare / cfg.lowShareFull)
            }
            sectors[s] = st
        }
        let densityShare = food > 0 ? Double(full) / Double(food) : 0
        let items = itemComponents(keys: keys, cls: cls, covered: covered)
        let itemShares = items.map { Double($0.covered) / Double($0.size) }
        let minItemShare = itemShares.min() ?? densityShare
        let sectorShare = occupiedCount > 0 ? sectorScoreSum / Double(occupiedCount) : 0
        let visited = cameraBinFrames.filter { $0 >= max(1, cfg.minFramesPerCameraBin) }.count
        let ringShare = cfg.minFramesPerCameraBin > 0 ? Double(visited) / Double(bins) : 1.0
        let evidence = min(1.0, Double(food) / Double(max(1, cfg.minFoodVoxels)))
        let densityFactor = cfg.itemwiseCompletion ? min(densityShare, minItemShare) : densityShare
        let completion = densityFactor * sectorShare * ringShare * evidence
        let threshold = completeNow ? cfg.completionThreshold - cfg.completionHysteresis : cfg.completionThreshold
        let complete = ty != nil && food >= cfg.minFoodVoxels && occupiedCount > 0
            && lowSeenCount == occupiedCount && ringShare >= 1 && completion >= threshold
        if complete && completionReachedAt == nil { completionReachedAt = scanSeconds }
        completeNow = complete

        var out = CoverageAnalysis(
            completion: completion, densityShare: densityShare, itemFoodVoxels: items.map { $0.size }, itemShares: itemShares,
            minItemShare: minItemShare, sectorShare: sectorShare, ringShare: ringShare,
            cameraBinFrames: cameraBinFrames, isComplete: complete,
            sectors: sectors, voxelCount: n, foodVoxels: food, tentativeVoxels: tentative, unsupportedVoxels: unsupported,
            ignoredVoxels: ignored, capHit: table.capHit, refusedObservations: table.refusedObservations, tableY: ty,
            dishY: dishSlab.map { (Double(($0.lowerBound + $0.upperBound)) / 2 + 0.5) * vs },
            centre: ctr, sectorOrigin: origin, cameraAzimuth: nil, cameraElevationDeg: nil, countHistogram: hist,
            binsHistogram: binsHist, bandVoxels: bandVox,
            guidance: CoverageGuidance(kind: .locating, text: "", targetSector: nil, relativeDegrees: nil))

        if let o = origin, let cam = camPos {
            let dx = cam.x - o.x, dz = cam.z - o.z
            out.cameraAzimuth = atan2(dz, dx)
            let targetY = (ty ?? o.y) + cfg.guidanceTargetHeight
            out.cameraElevationDeg = atan2(cam.y - targetY, (dx * dx + dz * dz).squareRoot()) * 180 / Double.pi
        }

        // Sweep 3: overlay (food voxels, or every counted voxel while the table plane is unknown).
        if wantOverlay && drawable > 0 {
            let stride = max(1, (drawable + cfg.overlayMaxVoxels - 1) / cfg.overlayMaxVoxels)
            let cap = min(drawable, cfg.overlayMaxVoxels) * 3 + 3
            out.overlayPositions.reserveCapacity(cap)
            out.overlayColors.reserveCapacity(cap)
            var k = 0
            for e in 0..<n {
                let c = cls[e]
                guard c == Cls.food.rawValue || (ty == nil && c == Cls.level.rawValue) else { continue }
                defer { k += 1 }
                guard k % stride == 0 else { continue }
                let (ix, iy, iz) = CovKey.unpack(keys[e])
                let x = (Double(ix) + 0.5) * vs, y = (Double(iy) + 0.5) * vs, z = (Double(iz) + 0.5) * vs
                var score = covered[e] ? 1.0 : Self.score(count: Int(counts[e]), mask: masks[e], config: cfg)
                if c == Cls.food.rawValue {
                    let s = CovAngle.azimuthBin(dx: x - ox, dz: z - oz, bins: bins)
                    if sectors[s].occupied && !sectors[s].lowSeen { score = min(score, cfg.unseenLowDisplayCap) }
                }
                let col = CovColor.rgb(score: score)
                out.overlayPositions.append(Float(x)); out.overlayPositions.append(Float(y)); out.overlayPositions.append(Float(z))
                out.overlayColors.append(col.r); out.overlayColors.append(col.g); out.overlayColors.append(col.b)
                out.overlayCount += 1
            }
        }

        out.guidance = CoverageGuidanceBuilder.make(
            analysis: out, trackingNormal: trackingNormal ?? lastTrackingNormal, medianRange: smoothedRange, cfg: cfg)
        return out
    }

    /// The 13 "positive half" offsets of the 26-neighbourhood: visiting each voxel's half links every adjacent pair once.
    private static let halfNeighbours: [(Int, Int, Int)] = {
        var out: [(Int, Int, Int)] = []
        for dx in -1...1 { for dy in -1...1 { for dz in -1...1 where (dx, dy, dz) > (0, 0, 0) { out.append((dx, dy, dz)) } } }
        return out
    }()

    /// Items: connected components (26-neighbourhood) of the food voxels, with their size and covered count; components
    /// smaller than `minItemVoxels` are specks and are left out. Largest first. Cost: 13 hash lookups per food voxel.
    private func itemComponents(keys: [UInt64], cls: [UInt8], covered: [Bool]) -> [(size: Int, covered: Int)] {
        let n = keys.count
        let foodCls = Cls.food.rawValue
        var parent = [Int32](repeating: -1, count: n)
        for e in 0..<n where cls[e] == foodCls { parent[e] = Int32(e) }
        func root(_ a: Int) -> Int {
            var x = a
            while Int(parent[x]) != x { parent[x] = parent[Int(parent[x])]; x = Int(parent[x]) }
            return x
        }
        for e in 0..<n where cls[e] == foodCls {
            let (ix, iy, iz) = CovKey.unpack(keys[e])
            for (dx, dy, dz) in Self.halfNeighbours {
                guard let j = table.find(CovKey.pack(ix + dx, iy + dy, iz + dz)), cls[j] == foodCls else { continue }
                let a = root(e), b = root(j)
                if a != b { parent[max(a, b)] = Int32(min(a, b)) }
            }
        }
        var size = [Int32](repeating: 0, count: n), cov = [Int32](repeating: 0, count: n)
        for e in 0..<n where cls[e] == foodCls {
            let r = root(e)
            size[r] += 1
            if covered[e] { cov[r] += 1 }
        }
        var out: [(size: Int, covered: Int)] = []
        for e in 0..<n where size[e] >= Int32(max(1, config.minItemVoxels)) { out.append((Int(size[e]), Int(cov[e]))) }
        return out.sorted { $0.size > $1.size }
    }

    @inline(__always)
    private func neighbourFull(_ ix: Int, _ iy: Int, _ iz: Int, _ full: [Bool]) -> Bool {
        for (dx, dy, dz) in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)] {
            if let j = table.find(CovKey.pack(ix + dx, iy + dy, iz + dz)), full[j] { return true }
        }
        return false
    }

    /// True if at least `need` of the 6 face neighbours of the voxel exist (any count).
    @inline(__always)
    private func hasSupport(_ ix: Int, _ iy: Int, _ iz: Int, need: Int) -> Bool {
        var found = 0
        if table.find(CovKey.pack(ix + 1, iy, iz)) != nil { found += 1 }
        if table.find(CovKey.pack(ix - 1, iy, iz)) != nil { found += 1 }
        if found >= need { return true }
        if table.find(CovKey.pack(ix, iy + 1, iz)) != nil { found += 1 }
        if found >= need { return true }
        if table.find(CovKey.pack(ix, iy - 1, iz)) != nil { found += 1 }
        if found >= need { return true }
        if table.find(CovKey.pack(ix, iy, iz + 1)) != nil { found += 1 }
        if found >= need { return true }
        if table.find(CovKey.pack(ix, iy, iz - 1)) != nil { found += 1 }
        return found >= need
    }

    /// Table plane = lowest dense layer of the voxels inside the insertion band (see CoverageConfig.tableLayerBins).
    /// Keeps the previous estimate when no layer is dense enough yet.
    func estimateTable(keys: [UInt64], counts: [UInt8]) {
        guard let c = centre else { return }
        let cfg = config, vs = cfg.voxelSize
        let lo = Int(((c.y - cfg.insertBelowCentre) / vs).rounded(.down))
        let hi = Int(((c.y + cfg.insertAboveCentre) / vs).rounded(.down))
        let nb = hi - lo + 1
        guard nb > 0 else { return }
        var hist = [Int](repeating: 0, count: nb)
        var total = 0
        for e in 0..<keys.count where Int(counts[e]) >= cfg.minVoxelObservations {
            let (_, iy, _) = CovKey.unpack(keys[e])
            let b = iy - lo
            if b >= 0 && b < nb { hist[b] += 1; total += 1 }
        }
        let need = max(cfg.tableMinVoxels, Int(Double(total) * cfg.tableMinShare))
        let L = min(cfg.tableLayerBins, nb)
        var win = hist[0..<L].reduce(0, +)
        var b = 0
        var found = win >= need
        while !found && b + L < nb {
            win += hist[b + L] - hist[b]
            b += 1
            found = win >= need
        }
        guard found else { return }
        var peak = b
        for i in b...min(nb - 1, b + L) where hist[i] > hist[peak] { peak = i }
        var sw = 0.0, sy = 0.0
        for i in max(0, peak - 1)...min(nb - 1, peak + 1) {
            let y = (Double(lo + i) + 0.5) * vs
            sw += Double(hist[i]); sy += Double(hist[i]) * y
        }
        if sw > 0 { tableY = sy / sw }
        estimateDishSlab(hist: hist, lo: lo)
    }

    /// Dominant flat surface above the table = the densest window of (2 half + 1) height layers, if it holds at least
    /// `dishSlabShare` of the counted voxels that are food-eligible by height.
    private func estimateDishSlab(hist: [Int], lo: Int) {
        let cfg = config, vs = cfg.voxelSize
        dishSlab = nil
        guard cfg.dishSlabShare > 0, let t = tableY else { return }
        // first food-eligible layer (its bottom face is at least foodMinHeight above the table), last layer inside the ROI height
        let first = max(0, Int(((t + cfg.foodMinHeight) / vs).rounded(.up)) - lo)
        let last = min(hist.count - 1, Int(((t + cfg.roiHeight) / vs).rounded(.down)) - lo)
        let w = 2 * cfg.dishSlabHalfLayers + 1
        guard last - first + 1 >= w else { return }
        var total = 0
        for i in first...last { total += hist[i] }
        guard total >= cfg.minFoodVoxels else { return }
        var win = 0
        for i in first..<(first + w) { win += hist[i] }
        var best = win, bestStart = first
        var i = first
        while i + w <= last {
            win += hist[i + w] - hist[i]
            i += 1
            if win > best { best = win; bestStart = i }
        }
        if Double(best) >= cfg.dishSlabShare * Double(total) {
            dishSlab = (lo + bestStart)...(lo + bestStart + w - 1)
        }
    }
}
