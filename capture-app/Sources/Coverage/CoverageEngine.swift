import Foundation

/// One depth frame, in plain Swift types (the Apple glue fills it from the recorder's already-copied buffers).
struct CoverageFrame {
    var timestamp: Double
    var width: Int
    var height: Int
    /// Metres, row-major width x height, planar depth along the optical axis (ARKit sceneDepth); 0 / NaN invalid.
    var depth: [Float]
    /// ARKit confidence per depth pixel (0 low, 1 medium, 2 high); nil = no confidence available (all kept).
    var confidence: [UInt8]?
    /// Intrinsics at DEPTH resolution (pixels).
    var fx: Double, fy: Double, cx: Double, cy: Double
    /// Camera-to-world, row-major 4x4 flattened (16 numbers), ARKit convention (+X right, +Y up, -Z forward).
    var cameraToWorld: [Double]
    /// False while ARKit tracking is limited (used for the guidance only; the app does not feed such frames).
    var trackingNormal = true

    /// Same inputs as the recorder's FrameRecord: row-major 3x3 intrinsics of the FULL-resolution colour image and
    /// row-major 4x4 transform; intrinsics are scaled to the depth map exactly like PointCloud.add does.
    init?(timestamp: Double, depthWidth: Int, depthHeight: Int, imageWidth: Int, imageHeight: Int,
          intrinsics: [[Float]], transform: [[Float]], depth: [Float], confidence: [UInt8]?,
          trackingNormal: Bool = true) {
        guard depthWidth > 0, depthHeight > 0, imageWidth > 0, imageHeight > 0,
              intrinsics.count == 3, intrinsics.allSatisfy({ $0.count == 3 }),
              transform.count == 4, transform.allSatisfy({ $0.count == 4 }),
              depth.count == depthWidth * depthHeight,
              confidence == nil || confidence!.count == depthWidth * depthHeight else { return nil }
        let sx = Double(depthWidth) / Double(imageWidth), sy = Double(depthHeight) / Double(imageHeight)
        self.timestamp = timestamp
        self.width = depthWidth
        self.height = depthHeight
        self.depth = depth
        self.confidence = confidence
        self.fx = Double(intrinsics[0][0]) * sx
        self.cx = Double(intrinsics[0][2]) * sx
        self.fy = Double(intrinsics[1][1]) * sy
        self.cy = Double(intrinsics[1][2]) * sy
        self.cameraToWorld = transform.flatMap { $0.map(Double.init) }
        self.trackingNormal = trackingNormal
    }

    /// Direct initialiser (tests, offline replay).
    init(timestamp: Double, width: Int, height: Int, depth: [Float], confidence: [UInt8]?,
         fx: Double, fy: Double, cx: Double, cy: Double, cameraToWorld: [Double], trackingNormal: Bool = true) {
        self.timestamp = timestamp; self.width = width; self.height = height
        self.depth = depth; self.confidence = confidence
        self.fx = fx; self.fy = fy; self.cx = cx; self.cy = cy
        self.cameraToWorld = cameraToWorld; self.trackingNormal = trackingNormal
    }

    var isValid: Bool {
        width > 0 && height > 0 && depth.count == width * height && cameraToWorld.count == 16
            && (confidence == nil || confidence!.count == width * height)
            && fx > 0 && fy > 0 && cameraToWorld.allSatisfy { $0.isFinite }
    }
}

struct CoverageFrameResult {
    var accepted: Bool
    /// Depth samples that passed the range / confidence / ROI filters.
    var samples = 0
    /// Voxels created by this frame.
    var newVoxels = 0
    /// True if this frame is the one that fixed (or re-fixed) the ROI centre.
    var centreSet = false
}

/// Accumulates what the camera has observed into a sparse voxel map. Single-threaded: confine to one serial queue.
final class CoverageEngine {
    let config: CoverageConfig
    let table: VoxelTable

    /// ROI centre (world). nil until a frame with a usable central window has been seen.
    private(set) var centre: CovVec3?
    /// Table plane height (world y), re-estimated at every analysis; nil until a dense layer exists.
    var tableY: Double?
    /// Layer range (voxel iy) of the detected dish slab, if any (see CoverageConfig.dishSlabShare).
    var dishSlab: ClosedRange<Int>?
    /// Origin of the azimuth sectors: centroid of the food voxels (the ROI centre until enough food is seen).
    var sectorOrigin: CovVec3?
    var recentreRequested = false

    private(set) var framesProcessed = 0
    private(set) var samplesInserted = 0
    private(set) var firstTimestamp: Double?
    private(set) var lastTimestamp: Double?
    private(set) var camPos: CovVec3?
    /// Smoothed median depth (m) of the central window.
    private(set) var smoothedRange: Double?
    private(set) var lastTrackingNormal = true
    /// Frames taken from each camera azimuth bin (azimuth about the ROI centre), see CoverageConfig.minFramesPerCameraBin.
    private(set) var cameraBinFrames: [Int]

    // completion state (updated by analyze)
    var completeNow = false
    var completionReachedAt: Double?

    let sinLow: Double, sinHigh: Double
    let alignedLow: [UInt32]

    init(config: CoverageConfig = .provisional) {
        let c = config.sanitized()
        self.config = c
        self.table = VoxelTable(maxVoxels: c.maxVoxels)
        self.cameraBinFrames = [Int](repeating: 0, count: c.azimuthBins)
        self.sinLow = sin(c.lowElevationDeg * Double.pi / 180)
        self.sinHigh = sin(c.highElevationDeg * Double.pi / 180)
        self.alignedLow = (0..<c.azimuthBins).map {
            CovBits.alignedLowMask(sector: $0, bins: c.azimuthBins, tol: c.lowAlignTolBins)
        }
    }

    /// Seconds between the first and the last processed frame (ARFrame timestamps).
    var scanSeconds: Double {
        guard let a = firstTimestamp, let b = lastTimestamp else { return 0 }
        return max(0, b - a)
    }

    /// Asks the next frame to re-fix the ROI centre (ray hit on the known table plane, else median central depth point).
    func requestRecentre() { recentreRequested = true }

    func reset() {
        table.removeAll()
        centre = nil; tableY = nil; dishSlab = nil; sectorOrigin = nil; recentreRequested = false
        framesProcessed = 0; samplesInserted = 0
        firstTimestamp = nil; lastTimestamp = nil
        camPos = nil; smoothedRange = nil
        cameraBinFrames = [Int](repeating: 0, count: config.azimuthBins)
        completeNow = false; completionReachedAt = nil
    }

    /// Restores a map and centre (see CoverageDump). Used for offline replay and tests.
    func restore(centre c: CovVec3?, tableY ty: Double?, cameraBinFrames frames: [Int]? = nil) {
        centre = c
        tableY = ty
        if let f = frames, f.count == cameraBinFrames.count { cameraBinFrames = f }
    }

    // MARK: Frame processing

    @discardableResult
    func process(_ f: CoverageFrame) -> CoverageFrameResult {
        guard f.isValid else { return CoverageFrameResult(accepted: false) }
        let cfg = config
        let m = f.cameraToWorld
        // Camera axes in world (columns of the rotation) and position.
        let c0 = CovVec3(m[0], m[4], m[8]), c1 = CovVec3(m[1], m[5], m[9]), c2 = CovVec3(m[2], m[6], m[10])
        let t = CovVec3(m[3], m[7], m[11])
        framesProcessed += 1
        if firstTimestamp == nil { firstTimestamp = f.timestamp }
        lastTimestamp = f.timestamp
        camPos = t
        lastTrackingNormal = f.trackingNormal

        let w = f.width, h = f.height
        // Central window: median range (always) and centre estimate (when needed).
        let win = centralWindow(f)
        if let r = win.medianRange {
            smoothedRange = smoothedRange.map { 0.7 * $0 + 0.3 * r } ?? r
        }
        var result = CoverageFrameResult(accepted: true)
        if centre == nil || recentreRequested {
            guard let p = fixCentre(f, window: win, camPos: t, forward: c2 * -1) else { return result }
            let oldCentre = centre
            centre = p
            sectorOrigin = nil
            recentreRequested = false
            result.centreSet = true
            if oldCentre != nil { purgeOutsideROI() }
        }
        guard let ctr = centre else { return result }
        let hx = t.x - ctr.x, hz = t.z - ctr.z
        if (hx * hx + hz * hz).squareRoot() >= cfg.ringMinDistance {
            cameraBinFrames[CovAngle.azimuthBin(dx: hx, dz: hz, bins: cfg.azimuthBins)] += 1
        }

        // Per-column / per-row parts of the world-space pixel direction: dir = colX[u] * c0 + rowDir[v].
        // point = t + z * dir (planar depth z); direction point -> camera = -dir.
        let step = cfg.pixelStep
        let inv = 1 / cfg.voxelSize
        let r2 = cfg.roiRadius * cfg.roiRadius
        let yLo = ctr.y - cfg.insertBelowCentre, yHi = ctr.y + cfg.insertAboveCentre
        let bins = cfg.azimuthBins
        let minR = cfg.minRange, maxR = cfg.maxRange
        let minConf = UInt8(max(0, min(255, cfg.minConfidence)))
        let useConf = f.confidence != nil && cfg.minConfidence > 0
        var colX = [Double](repeating: 0, count: w)
        for u in 0..<w { colX[u] = (Double(u) - f.cx) / f.fx }

        var inserted = 0, newVox = 0
        let before = table.count
        f.depth.withUnsafeBufferPointer { d in
            let confBuf = f.confidence
            for v in Swift.stride(from: 0, to: h, by: step) {
                let yn = -(Double(v) - f.cy) / f.fy
                let rx = yn * c1.x - c2.x, ry = yn * c1.y - c2.y, rz = yn * c1.z - c2.z
                let rowBase = v * w
                for u in Swift.stride(from: 0, to: w, by: step) {
                    let i = rowBase + u
                    let z = Double(d[i])
                    guard z >= minR, z <= maxR else { continue }   // NaN fails both comparisons
                    if useConf, let cb = confBuf, cb[i] < minConf { continue }
                    let xn = colX[u]
                    let dx = xn * c0.x + rx, dy = xn * c0.y + ry, dz = xn * c0.z + rz
                    let px = t.x + z * dx, py = t.y + z * dy, pz = t.z + z * dz
                    let ox = px - ctr.x, oz = pz - ctr.z
                    guard ox * ox + oz * oz <= r2, py >= yLo, py <= yHi else { continue }
                    // View direction point -> camera is -(dx, dy, dz); elevation above the horizon seen from the point.
                    let len = (dx * dx + dy * dy + dz * dz).squareRoot()
                    let band = CovBits.band(sinElevation: -dy / len, sinLow: sinLow, sinHigh: sinHigh)
                    let az = CovAngle.azimuthBin(dx: -dx, dz: -dz, bins: bins)
                    let bit = UInt32(1) << UInt32(band * bins + az)
                    let ix = Int((px * inv).rounded(.down)), iy = Int((py * inv).rounded(.down)), iz = Int((pz * inv).rounded(.down))
                    guard CovKey.inRange(ix), CovKey.inRange(iy), CovKey.inRange(iz) else { continue }
                    inserted += 1
                    table.observe(key: CovKey.pack(ix, iy, iz), bit: bit)
                }
            }
        }
        newVox = table.count - before
        samplesInserted += inserted
        result.samples = inserted
        result.newVoxels = newVox
        return result
    }

    // MARK: Centre / central window

    struct CentralWindow {
        var medianRange: Double?
        /// World point at the median depth of the window (nil if too few valid pixels).
        var medianPoint: CovVec3?
        var validPixels = 0
    }

    private func centralWindow(_ f: CoverageFrame) -> CentralWindow {
        let cfg = config
        let hw = cfg.centreWindowHalf
        let u0 = max(0, f.width / 2 - hw), u1 = min(f.width - 1, f.width / 2 + hw)
        let v0 = max(0, f.height / 2 - hw), v1 = min(f.height - 1, f.height / 2 + hw)
        var items: [(z: Float, i: Int)] = []
        items.reserveCapacity((u1 - u0 + 1) * (v1 - v0 + 1))
        for v in v0...v1 {
            for u in u0...u1 {
                let i = v * f.width + u
                let z = f.depth[i]
                guard z.isFinite, Double(z) >= cfg.minRange, Double(z) <= cfg.maxRange else { continue }
                if let cb = f.confidence, Int(cb[i]) < cfg.minConfidence { continue }
                items.append((z, i))
            }
        }
        var out = CentralWindow()
        out.validPixels = items.count
        guard items.count >= cfg.minCentrePixels else { return out }
        items.sort { $0.z < $1.z }
        let mid = items[items.count / 2]
        out.medianRange = Double(mid.z)
        let u = Double(mid.i % f.width), v = Double(mid.i / f.width)
        let z = Double(mid.z)
        let m = f.cameraToWorld
        let pc = CovVec3((u - f.cx) / f.fx * z, -(v - f.cy) / f.fy * z, -z)
        out.medianPoint = CovVec3(m[0] * pc.x + m[1] * pc.y + m[2] * pc.z + m[3],
                                  m[4] * pc.x + m[5] * pc.y + m[6] * pc.z + m[7],
                                  m[8] * pc.x + m[9] * pc.y + m[10] * pc.z + m[11])
        return out
    }

    /// Centre = where the optical-axis ray meets the known table plane (re-centre), else the median-depth point of
    /// the central window. The plane hit is only used when the camera looks down by more than ~6 degrees and the
    /// hit is within the working range.
    private func fixCentre(_ f: CoverageFrame, window: CentralWindow, camPos: CovVec3, forward: CovVec3) -> CovVec3? {
        if let ty = tableY, forward.y < -0.1 {
            let tt = (ty - camPos.y) / forward.y
            if tt >= config.minRange, tt <= config.maxRange * 1.25 {
                let p = camPos + forward * tt
                return CovVec3(p.x, ty, p.z)
            }
        }
        return window.medianPoint
    }

    /// Drops voxels outside the new ROI after a re-centre (the map is world anchored, so nothing else moves).
    private func purgeOutsideROI() {
        guard let ctr = centre else { return }
        let vs = config.voxelSize, r2 = config.roiRadius * config.roiRadius
        let yLo = ctr.y - config.insertBelowCentre, yHi = ctr.y + config.insertAboveCentre
        table.rebuild { key in
            let (ix, iy, iz) = CovKey.unpack(key)
            let x = (Double(ix) + 0.5) * vs - ctr.x, y = (Double(iy) + 0.5) * vs, z = (Double(iz) + 0.5) * vs - ctr.z
            return x * x + z * z <= r2 && y >= yLo && y <= yHi
        }
    }
}
