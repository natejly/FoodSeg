import AudioToolbox
import Combine
import Foundation
import SceneKit
import UIKit

/// Apple-side glue between the recorder and the platform-independent coverage core (Sources/Coverage).
/// Nothing here has been compiled: see docs/COVERAGE_UI.md, "Unverified Apple API use".
///
/// Threading: `ingest` / `noteTracking` / `begin` / `finish` are called on the main thread (the ARSession delegate runs there,
/// like the rest of ScanRecorder). All heavy work (depth -> voxels, analysis, SCNGeometry building) runs on one serial utility
/// queue; a frame arriving while the queue is still busy is dropped (counted), so the ARSession delegate is never blocked.
final class CoverageController: ObservableObject {
    static let enabledKey = "coverageGuide"
    static let dumpKey = "coverageDumpVoxels"
    /// "Coverage guide" toggle; default on.
    static var isEnabledInSettings: Bool { UserDefaults.standard.object(forKey: enabledKey) as? Bool ?? true }

    // MARK: Published state (main thread)
    /// A scan is running with the guide on.
    @Published private(set) var isActive = false
    @Published private(set) var completionPercent = 0
    @Published private(set) var sectors: [CoverageSectorState] = []
    /// Azimuth (rad) of the camera about the plate; the ring is drawn relative to it.
    @Published private(set) var cameraAzimuth = 0.0
    @Published private(set) var guidanceText = ""
    @Published private(set) var isComplete = false
    @Published private(set) var capHit = false
    @Published private(set) var voxelCount = 0
    @Published private(set) var tableFound = false
    /// Coloured point overlay in ARKit world coordinates (at most `overlayMaxVoxels` points), rebuilt at about 4 Hz.
    @Published private(set) var overlayGeometry: SCNGeometry?

    // MARK: Main-thread only
    private var busy = false
    private var droppedFrames = 0
    private var trackingNormal = true
    private var wasComplete = false

    // MARK: Coverage-queue only
    private let queue = DispatchQueue(label: "foodscan.coverage", qos: .utility)
    private var engine: CoverageEngine?
    private var lastAnalysisAt: TimeInterval = 0
    private var nextInterval: TimeInterval = 0.25

    private struct Snapshot {
        var percent: Int
        var sectors: [CoverageSectorState]
        var cameraAzimuth: Double
        var guidance: String
        var complete: Bool
        var capHit: Bool
        var voxels: Int
        var tableFound: Bool
        var geometry: SCNGeometry?
    }

    // MARK: Lifecycle

    /// Starts a fresh coverage map (called when recording begins, rear LiDAR only).
    func begin(config: CoverageConfig = CoverageConfig()) {
        var cfg = config
        cfg.dumpVoxels = UserDefaults.standard.bool(forKey: Self.dumpKey)
        droppedFrames = 0
        busy = false
        wasComplete = false
        trackingNormal = true
        completionPercent = 0; sectors = []; cameraAzimuth = 0; guidanceText = "Point the camera at the plate"
        isComplete = false; capHit = false; voxelCount = 0; tableFound = false
        overlayGeometry = nil
        isActive = true
        let fresh = CoverageEngine(config: cfg)
        let interval = 1.0 / max(1.0, cfg.overlayHz)
        queue.async {
            self.engine = fresh
            self.lastAnalysisAt = 0
            self.nextInterval = interval
        }
    }

    /// Stops accepting frames and hands the final summary (and the optional voxel dump) to `completion`, which is called on
    /// the coverage queue, not on main.
    func finish(completion: @escaping (CoverageSummary?, Data?) -> Void) {
        guard isActive else { completion(nil, nil); return }
        isActive = false
        overlayGeometry = nil
        let dropped = droppedFrames
        queue.async {
            guard let engine = self.engine else { completion(nil, nil); return }
            let wantDump = engine.config.dumpVoxels
            let dump = wantDump ? CoverageDump.encode(engine: engine) : nil
            let summary = engine.summary(framesDropped: dropped,
                                         voxelDumpFile: wantDump ? "coverage_voxels.bin" : nil)
            self.engine = nil
            completion(summary, dump)
        }
    }

    /// Re-fix the ROI centre on the next frame (ray hit on the table plane when known, else the median central depth).
    func requestRecentre() {
        queue.async { self.engine?.requestRecentre() }
    }

    /// ARKit tracking state of the current frame. Limited tracking: show "Hold steady" at once (such frames are not ingested).
    func noteTracking(normal: Bool) {
        trackingNormal = normal
        if isActive && !normal && guidanceText != "Hold steady" { guidanceText = "Hold steady" }
    }

    // MARK: Frames

    /// Called by the recorder for every frame it saves. Cheap on the caller's thread: it only checks the busy flag and hands
    /// the already-copied depth / confidence buffers to the coverage queue.
    func ingest(record: FrameRecord, depth: Data, confidence: Data?) {
        guard isActive else { return }
        guard !busy else { droppedFrames += 1; return }
        busy = true
        let tracking = trackingNormal
        queue.async {
            var snapshot: Snapshot?
            if let engine = self.engine {
                let floats: [Float] = depth.withUnsafeBytes { (d: UnsafeRawBufferPointer) in Array(d.bindMemory(to: Float.self)) }
                let conf: [UInt8]? = confidence.map { [UInt8]($0) }
                if let frame = CoverageFrame(timestamp: record.timestamp,
                                             depthWidth: record.depthWidth, depthHeight: record.depthHeight,
                                             imageWidth: record.imageWidth, imageHeight: record.imageHeight,
                                             intrinsics: record.intrinsics, transform: record.transform,
                                             depth: floats, confidence: conf, trackingNormal: tracking) {
                    engine.process(frame)
                }
                let now = ProcessInfo.processInfo.systemUptime
                if now - self.lastAnalysisAt >= self.nextInterval {
                    let a = engine.analyze(trackingNormal: tracking, wantOverlay: true)
                    snapshot = Snapshot(percent: Int((a.completion * 100).rounded()), sectors: a.sectors,
                                        cameraAzimuth: a.cameraAzimuth ?? 0, guidance: a.guidance.text,
                                        complete: a.isComplete, capHit: a.capHit, voxels: a.voxelCount,
                                        tableFound: a.tableY != nil,
                                        geometry: Self.geometry(positions: a.overlayPositions, colors: a.overlayColors,
                                                                count: a.overlayCount, voxelSize: engine.config.voxelSize))
                    let end = ProcessInfo.processInfo.systemUptime
                    self.lastAnalysisAt = end
                    // Never spend more than ~20 % of the queue on analysis, even at the voxel cap.
                    self.nextInterval = max(1.0 / max(1.0, engine.config.overlayHz), 4 * (end - now))
                }
            }
            let result = snapshot
            DispatchQueue.main.async {
                self.busy = false
                if let s = result { self.apply(s) }
            }
        }
    }

    private func apply(_ s: Snapshot) {
        guard isActive else { return }
        completionPercent = s.percent
        sectors = s.sectors
        cameraAzimuth = s.cameraAzimuth
        if trackingNormal { guidanceText = s.guidance }
        capHit = s.capHit
        voxelCount = s.voxels
        tableFound = s.tableFound
        overlayGeometry = s.geometry
        isComplete = s.complete
        if s.complete && !wasComplete {
            // Completion crossed the threshold: haptic + sound once. The scan keeps running until the user stops it.
            UINotificationFeedbackGenerator().notificationOccurred(.success)
            AudioServicesPlaySystemSound(1114)
        }
        wasComplete = s.complete
    }

    // MARK: Overlay geometry

    /// Same construction as PointCloud.geometry(), with the voxel size as point size.
    private static func geometry(positions: [Float], colors: [Float], count: Int, voxelSize: Double) -> SCNGeometry? {
        guard count > 0 else { return nil }
        let pos = SCNGeometrySource(data: Data(bytes: positions, count: positions.count * 4),
                                    semantic: .vertex, vectorCount: count, usesFloatComponents: true,
                                    componentsPerVector: 3, bytesPerComponent: 4, dataOffset: 0, dataStride: 12)
        let col = SCNGeometrySource(data: Data(bytes: colors, count: colors.count * 4),
                                    semantic: .color, vectorCount: count, usesFloatComponents: true,
                                    componentsPerVector: 3, bytesPerComponent: 4, dataOffset: 0, dataStride: 12)
        let element = SCNGeometryElement(indices: Array(0..<Int32(count)), primitiveType: .point)
        element.pointSize = CGFloat(voxelSize * 1.5)
        element.minimumPointScreenSpaceRadius = 1.5
        element.maximumPointScreenSpaceRadius = 5
        let g = SCNGeometry(sources: [pos, col], elements: [element])
        let material = SCNMaterial()
        material.lightingModel = .constant
        material.transparency = 0.8
        g.materials = [material]
        return g
    }
}
