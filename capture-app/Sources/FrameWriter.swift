import Foundation
import simd
import UIKit

/// One line of frames.jsonl.
struct FrameRecord: Codable {
    let index: Int
    let timestamp: TimeInterval
    let trackingState: String
    /// Row-major 3x3 for the full-resolution color image.
    let intrinsics: [[Float]]
    /// Row-major 4x4 camera-to-world, ARKit convention (+Y up, -Z forward).
    let transform: [[Float]]
    let imageWidth: Int
    let imageHeight: Int
    let depthWidth: Int
    let depthHeight: Int
    let exposureDuration: TimeInterval
    let exposureOffset: Float
    // Diagnostics (additive, optional so older scans still decode).
    var featurePoints: Int?
    var ambientIntensity: Double?
    /// Speeds from ARKit poses over the last ~0.1 s.
    var linearSpeed: Double?   // m/s
    var angularSpeed: Double?  // deg/s

    init(index: Int, timestamp: TimeInterval, trackingState: String,
         intrinsics: simd_float3x3, transform: simd_float4x4,
         imageWidth: Int, imageHeight: Int, depthWidth: Int, depthHeight: Int,
         exposureDuration: TimeInterval, exposureOffset: Float,
         featurePoints: Int? = nil, ambientIntensity: Double? = nil,
         linearSpeed: Double? = nil, angularSpeed: Double? = nil) {
        self.index = index
        self.timestamp = timestamp
        self.trackingState = trackingState
        // simd matrices are column-major; emit rows so the JSON reads naturally.
        self.intrinsics = (0..<3).map { r in (0..<3).map { c in intrinsics[c][r] } }
        self.transform = (0..<4).map { r in (0..<4).map { c in transform[c][r] } }
        self.imageWidth = imageWidth
        self.imageHeight = imageHeight
        self.depthWidth = depthWidth
        self.depthHeight = depthHeight
        self.exposureDuration = exposureDuration
        self.exposureOffset = exposureOffset
        self.featurePoints = featurePoints
        self.ambientIntensity = ambientIntensity
        self.linearSpeed = linearSpeed
        self.angularSpeed = angularSpeed
    }
}

struct TrackingFailure: Encodable {
    let frame: Int
    let reason: String
}

struct ScanMeta: Encodable {
    let formatVersion = 1
    let app = "FoodScan"
    let device: String
    let systemVersion: String
    let startedAt: String
    var finishedAt: String?
    var savedFrames: Int?
    /// Set when the runaway detector stopped the scan; frames before `frame` are kept.
    var trackingFailure: TrackingFailure?
    /// "lidar" | "truedepth"; poseSource "arkit" | "none" (front camera: poses are identity). Absent in old scans.
    var depthSource: String?
    var poseSource: String?
    /// "lidar_rear" | "truedepth_front"; additive. Mirrors depthSource/poseSource in the newer naming.
    var sensor: String?
    var pose_source: String?
    /// Only set for the legacy ARKit face-tracking front path; the AVFoundation front mode uses FrontScanWriter.
    var capture_api: String?
    /// Additive: "plated" for rear-LiDAR scans of this build (the thesis scope is plated meals). foodscan.main reads it: meta.json scanMode
    /// "plated" | "meal" switches the plated-meal stack on (pipeline/foodscan/main.py `is_plated_scan`); absent for TrueDepth scans.
    var scanMode: String?
    /// Additive: "guided" | "free" | "off" for rear-LiDAR scans (see Sources/Coverage/CoverageGuideMode.swift); absent for
    /// TrueDepth scans and scans recorded before the key existed. "free" = the coverage guide was hidden from the user.
    var guideMode: String?
    /// Additive: written only when the coverage engine ran (guided or free; see Sources/Coverage/CoverageSummary.swift).
    var coverage: CoverageSummary?
    let rgbFormat = "jpeg, sensor (landscape) orientation"
    let depthFormat = "float32 little-endian meters, row-major, ARKit sceneDepth"
    let smoothDepthFormat = "float32 little-endian meters, ARKit smoothedSceneDepth"
    let confidenceFormat = "uint8: 0 low, 1 medium, 2 high"
    let cameraConvention = "ARKit: +X right, +Y up, -Z forward; transform is camera-to-world; intrinsics for full-res RGB"
}

/// Writes frames of one scan to its directory. Call only from one serial queue.
final class FrameWriter {
    let directory: URL
    private let jsonlHandle: FileHandle
    private var meta: ScanMeta
    private let encoder = JSONEncoder()

    init(directory: URL, depthSource: String = "lidar", guideMode: String? = nil, scanMode: String? = nil) throws {
        self.directory = directory
        let fm = FileManager.default
        for sub in ["rgb", "depth", "smooth_depth", "conf"] {
            try fm.createDirectory(at: directory.appendingPathComponent(sub),
                                   withIntermediateDirectories: true)
        }
        let jsonl = directory.appendingPathComponent("frames.jsonl")
        fm.createFile(atPath: jsonl.path, contents: nil)
        jsonlHandle = try FileHandle(forWritingTo: jsonl)

        meta = ScanMeta(device: UIDevice.current.modelIdentifier,
                        systemVersion: UIDevice.current.systemVersion,
                        startedAt: ISO8601DateFormatter().string(from: Date()),
                        depthSource: depthSource,
                        poseSource: depthSource == "truedepth" ? "none" : "arkit",
                        sensor: depthSource == "truedepth" ? "truedepth_front" : "lidar_rear",
                        pose_source: depthSource == "truedepth" ? "none" : "arkit",
                        capture_api: depthSource == "truedepth" ? "arkit" : nil,
                        scanMode: depthSource == "truedepth" ? nil : scanMode,
                        guideMode: depthSource == "truedepth" ? nil : guideMode)
        try writeMeta()
    }

    func write(record: FrameRecord, jpeg: Data, depth: Data,
               smoothDepth: Data?, confidence: Data?) throws {
        let name = String(format: "%06d", record.index)
        try jpeg.write(to: directory.appendingPathComponent("rgb/\(name).jpg"))
        try depth.write(to: directory.appendingPathComponent("depth/\(name).f32"))
        if let s = smoothDepth {
            try s.write(to: directory.appendingPathComponent("smooth_depth/\(name).f32"))
        }
        if let c = confidence {
            try c.write(to: directory.appendingPathComponent("conf/\(name).u8"))
        }
        var line = try encoder.encode(record)
        line.append(0x0A)
        jsonlHandle.write(line)
    }

    func finish(savedFrames: Int, failure: TrackingFailure? = nil, coverage: CoverageSummary? = nil) {
        meta.trackingFailure = failure
        meta.coverage = coverage
        meta.finishedAt = ISO8601DateFormatter().string(from: Date())
        meta.savedFrames = savedFrames
        do {
            try writeMeta()
        } catch {
            // JSONEncoder throws on a NaN / infinite number. Never lose finishedAt / savedFrames because of the coverage
            // summary: write the meta again without it.
            meta.coverage = nil
            try? writeMeta()
        }
        try? jsonlHandle.close()
    }

    private func writeMeta() throws {
        let enc = JSONEncoder()
        enc.outputFormatting = [.prettyPrinted, .sortedKeys]
        try enc.encode(meta).write(to: directory.appendingPathComponent("meta.json"))
    }
}

extension UIDevice {
    /// e.g. "iPad14,3" — more useful than the marketing name for the dataset.
    var modelIdentifier: String {
        var systemInfo = utsname()
        uname(&systemInfo)
        return withUnsafePointer(to: &systemInfo.machine) {
            $0.withMemoryRebound(to: CChar.self, capacity: 1) { String(cString: $0) }
        }
    }
}
