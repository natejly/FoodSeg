import Foundation

enum CoverageGuidanceKind: String, Codable {
    case locating        // no ROI centre yet
    case holdSteady      // ARKit tracking limited
    case moveCloser
    case moveBack
    case mapFull         // voxel cap reached
    case findTable       // no table plane yet
    case covered         // the "surface covered" state (never called "complete": docs/BAYES_FUSION.md, App constants)
    case lowerAndScan    // a sector has only been seen from steep bands, camera is high
    case keepLowAndScan  // same, camera is already low: go around
    case goAround        // sectors fine so far, but part of the ring has not been visited
    case fillGaps        // all sectors seen low, density still short
}

struct CoverageGuidance: Equatable {
    var kind: CoverageGuidanceKind
    var text: String
    /// Sector (azimuth bin of the food) the advice is about, if any.
    var targetSector: Int?
    /// Angle from the user's current azimuth to the target sector's side, degrees in (-180, 180]; > 0 = to the user's left.
    var relativeDegrees: Double?
}

enum CoverageGuidanceBuilder {
    /// The user-visible wording of the stop state. "Surface covered", not "complete": no stop rule was validated against
    /// the unseen volume (docs/BAYES_FUSION.md section 3), so the app must not promise a complete or accurate scan.
    static let coveredText = "Surface covered. You can stop."
    /// Caption under the percentage on the ring and on the stop button.
    static let coveredCaption = "surface covered"
    /// Distance (cm, from the plate centre) that cups, glasses, bottles and shakers must keep, shown with the request to lower the phone.
    /// SIMULATION-BASED, not checked on a real scan (docs/VAL_CAPTURE.md section 5): in the simulated low-pass captures the low camera path
    /// (0.26-0.41 m from the plate centre) ran into a tall table object in 12 of 107 scenes (never food, dish or table; no flat object);
    /// keeping them out of the 0.15-0.50 m ring about the plate centre removes that cause.  Must not say "complete" (ReconcileTests).
    static let tallObjectClearanceCm = 50
    static let lowBandHint = "Keep cups, glasses, bottles and shakers 50 cm from the plate."

    /// Words for an angle (degrees, > 0 = left of the user).
    static func side(_ deg: Double, cfg: CoverageConfig) -> String {
        let a = abs(deg)
        if a <= cfg.sameSideDeg { return "this" }
        if a >= cfg.farSideDeg { return "far" }
        return deg > 0 ? "left" : "right"
    }

    static func make(analysis a: CoverageAnalysis, trackingNormal: Bool, medianRange: Double?,
                     cfg: CoverageConfig) -> CoverageGuidance {
        if !trackingNormal {
            return CoverageGuidance(kind: .holdSteady, text: "Hold steady", targetSector: nil, relativeDegrees: nil)
        }
        if a.centre == nil {
            return CoverageGuidance(kind: .locating, text: "Point the camera at the plate", targetSector: nil, relativeDegrees: nil)
        }
        if a.capHit && !a.isComplete {
            return CoverageGuidance(kind: .mapFull, text: "Map full: stop to save the scan", targetSector: nil, relativeDegrees: nil)
        }
        if let r = medianRange {
            if r > cfg.moveCloserRange {
                return CoverageGuidance(kind: .moveCloser, text: "Move closer", targetSector: nil, relativeDegrees: nil)
            }
            if r < cfg.moveBackRange {
                return CoverageGuidance(kind: .moveBack, text: "Move back", targetSector: nil, relativeDegrees: nil)
            }
        }
        if a.isComplete {
            return CoverageGuidance(kind: .covered, text: CoverageGuidanceBuilder.coveredText, targetSector: nil, relativeDegrees: nil)
        }
        guard a.tableY != nil else {
            return CoverageGuidance(kind: .findTable, text: "Keep scanning slowly around the plate", targetSector: nil, relativeDegrees: nil)
        }
        let bins = cfg.azimuthBins
        guard let camAz = a.cameraAzimuth else {
            return CoverageGuidance(kind: .findTable, text: "Keep scanning slowly around the plate", targetSector: nil, relativeDegrees: nil)
        }
        // Occupied sectors that were only seen from steep bands: go to the nearest one (least walking).
        let missing = (0..<bins).filter { a.sectors[$0].occupied && !a.sectors[$0].lowSeen }
        if !missing.isEmpty {
            func delta(_ s: Int) -> Double { CovAngle.wrap(CovAngle.binCentre(s, bins: bins) - camAz) * 180 / Double.pi }
            let target = missing.min { abs(delta($0)) < abs(delta($1)) }!
            let d = delta(target)
            let word = side(d, cfg: cfg)
            let low = (a.cameraElevationDeg ?? 90) < cfg.lowElevationDeg
            let place: String
            switch word {
            case "this": place = "this side"
            case "far": place = "the far side"
            default: place = "the \(word) side"
            }
            if low {
                return CoverageGuidance(kind: .keepLowAndScan, text: "Keep the phone low and scan \(place)", targetSector: target, relativeDegrees: d)
            }
            return CoverageGuidance(kind: .lowerAndScan, text: "Lower the phone and scan \(place). \(lowBandHint)", targetSector: target, relativeDegrees: d)
        }
        // The camera has not been all the way round: go to the nearest unvisited azimuth bin.
        if a.ringShare < 1 {
            let unvisited = (0..<bins).filter { a.cameraBinFrames[$0] < max(1, cfg.minFramesPerCameraBin) }
            func delta(_ s: Int) -> Double { CovAngle.wrap(CovAngle.binCentre(s, bins: bins) - camAz) * 180 / Double.pi }
            if let target = unvisited.min(by: { abs(delta($0)) < abs(delta($1)) }) {
                let d = delta(target)
                let word = side(d, cfg: cfg)
                let place = word == "this" ? "around the plate" : (word == "far" ? "to the far side" : "around to the \(word)")
                return CoverageGuidance(kind: .goAround, text: "Keep going \(place)", targetSector: target, relativeDegrees: d)
            }
        }
        // Sectors are all low-seen: the density share is what is short. Point at the occupied sector with the lowest full share.
        let occupied = (0..<bins).filter { a.sectors[$0].occupied }
        if let target = occupied.min(by: { a.sectors[$0].fullShare < a.sectors[$1].fullShare }) {
            let d = CovAngle.wrap(CovAngle.binCentre(target, bins: bins) - camAz) * 180 / Double.pi
            let word = side(d, cfg: cfg)
            let place = word == "this" ? "this side" : (word == "far" ? "the far side" : "the \(word) side")
            return CoverageGuidance(kind: .fillGaps, text: "Scan \(place) slowly to fill the red areas", targetSector: target, relativeDegrees: d)
        }
        return CoverageGuidance(kind: .findTable, text: "Keep scanning slowly around the plate", targetSector: nil, relativeDegrees: nil)
    }
}
