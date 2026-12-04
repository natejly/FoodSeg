import Foundation

/// How the coverage guide behaves during one rear-LiDAR scan. The choice is made before recording starts, is latched at the
/// start of the recording and is written to meta.json (top-level key `guideMode`) so that guided and unguided scans of the
/// same plate can be told apart without relying on the scan name.
///
/// * `guided`: the engine runs and the guide is shown (overlay, ring, guidance line, completion cue). The normal mode.
/// * `free`:   the "free scan" of docs/REAL_SESSION.md. The guide is HIDDEN: no overlay, no ring, no percentage, no guidance
///             text, no haptic or sound. Nothing else changes: the same frames are recorded in the same way. The engine
///             still runs silently (same CPU load as `guided`) so that meta.json carries the coverage summary the scan
///             would have shown; the user sees none of it.
/// * `off`:    no coverage code runs (the legacy behaviour; meta.json carries no `coverage` key).
///
/// Platform independent (Foundation only) so that the Linux test package covers it.
enum CoverageGuideMode: String, Codable, CaseIterable, Equatable {
    case guided
    case free
    case off

    /// UserDefaults / @AppStorage key of the persisted choice.
    static let storageKey = "coverageMode"

    /// Whether the coverage engine processes frames (and a `coverage` summary is written).
    var runsEngine: Bool { self != .off }
    /// Whether anything of the guide is visible or audible.
    var showsGuide: Bool { self == .guided }

    /// Text of the picker segment.
    var title: String {
        switch self {
        case .guided: return "Guided"
        case .free: return "Free scan"
        case .off: return "Off"
        }
    }

    /// Unknown or missing stored values fall back to `guided` (the default).
    static func resolve(_ raw: String?) -> CoverageGuideMode {
        raw.flatMap { CoverageGuideMode(rawValue: $0) } ?? .guided
    }
}
