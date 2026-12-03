import AVFoundation
import Foundation
import UIKit

/// JSONSerialization raises an uncatchable Objective-C exception on NaN/inf. Every value goes through this
/// first: non-finite floating-point numbers become null, recursively.
enum JSONSanitizer {
    static func clean(_ v: Any) -> Any {
        switch v {
        case let d as Double: return d.isFinite ? d : NSNull()
        case let f as Float: return f.isFinite ? f : NSNull()
        case let c as CGFloat: return c.isFinite ? c : NSNull()
        case let d as [String: Any]: return d.mapValues { clean($0) }
        case let a as [Any]: return a.map { clean($0) }
        default: return v
        }
    }

    /// Serialises a sanitised object; nil if it is still not valid JSON.
    static func data(_ obj: Any, options: JSONSerialization.WritingOptions = []) -> Data? {
        let c = clean(obj)
        guard JSONSerialization.isValidJSONObject(c) else { return nil }
        return try? JSONSerialization.data(withJSONObject: c, options: options)
    }
}

/// Writes one front-camera (TrueDepth, AVFoundation) scan. See docs/TRUEDEPTH_CAPTURE.md for the format.
///
/// Thread model: `write(...)` and `finish(...)` are called from one serial queue (the recorder's write
/// queue). `appendIMU(_:)` is called from the CoreMotion queue and is guarded by a lock.
/// Unlike `FrameWriter` (rear/ARKit) this one writes dictionaries via JSONSerialization so that
/// `"transform": null` is emitted explicitly (synthesized Codable would omit nil optionals).
final class FrontScanWriter {
    let directory: URL
    private let framesHandle: FileHandle
    private let imuHandle: FileHandle
    private let imuLock = NSLock()
    private var imuBuffer = Data()
    private(set) var imuSamples = 0
    private var imuFirstT: Double?
    private var imuLastT: Double?
    private var meta: [String: Any]
    private var tablesWritten = false

    /// - Parameter meta: initial meta.json content (everything known before the first frame).
    init(directory: URL, meta: [String: Any]) throws {
        self.directory = directory
        self.meta = meta
        let fm = FileManager.default
        for sub in ["rgb", "depth"] {
            try fm.createDirectory(at: directory.appendingPathComponent(sub), withIntermediateDirectories: true)
        }
        let frames = directory.appendingPathComponent("frames.jsonl")
        fm.createFile(atPath: frames.path, contents: nil)
        framesHandle = try FileHandle(forWritingTo: frames)
        let imu = directory.appendingPathComponent("imu.jsonl")
        fm.createFile(atPath: imu.path, contents: nil)
        imuHandle = try FileHandle(forWritingTo: imu)
        try writeMeta()
    }

    /// One frame: JPEG + float32 metre depth (0 = invalid) + one frames.jsonl line.
    func write(index: Int, record: [String: Any], jpeg: Data, depth: Data) throws {
        let name = String(format: "%06d", index)
        try jpeg.write(to: directory.appendingPathComponent("rgb/\(name).jpg"))
        try depth.write(to: directory.appendingPathComponent("depth/\(name).f32"))
        guard var line = JSONSanitizer.data(record, options: [.sortedKeys]) else {
            throw CocoaError(.coderInvalidValue)
        }
        line.append(0x0A)
        framesHandle.write(line)
    }

    /// Constant per-device calibration, stored once in meta.json (first frame).
    func setCalibrationOnce(_ calibration: [String: Any]) {
        guard !tablesWritten else { return }
        tablesWritten = true
        meta["calibration"] = calibration
        try? writeMeta()
    }

    /// Called when a later frame's distortion tables differ from the first frame's.
    func markDistortionTablesVaried() {
        if var c = meta["calibration"] as? [String: Any] {
            c["distortion_tables_constant"] = false
            meta["calibration"] = c
        }
    }

    func appendIMU(timestamp: Double, receivedAt: Double, attitude: [Double], rotationRate: [Double],
                   userAcceleration: [Double], gravity: [Double]) {
        let obj: [String: Any] = [
            "timestamp": timestamp,           // CMDeviceMotion.timestamp, seconds, raw
            "receivedAt": receivedAt,         // ProcessInfo.systemUptime when the handler ran, raw
            "attitude": attitude,             // quaternion x, y, z, w
            "rotationRate": rotationRate,     // rad/s, device axes
            "userAcceleration": userAcceleration,  // g, gravity removed
            "gravity": gravity,               // g
        ]
        guard var line = JSONSanitizer.data(obj, options: [.sortedKeys]) else { return }
        line.append(0x0A)
        imuLock.lock()
        defer { imuLock.unlock() }
        imuBuffer.append(line)
        imuSamples += 1
        if imuFirstT == nil { imuFirstT = timestamp }
        imuLastT = timestamp
        if imuBuffer.count > 32_768 {
            imuHandle.write(imuBuffer)
            imuBuffer.removeAll(keepingCapacity: true)
        }
    }

    /// Merges `extra` into meta.json, flushes and closes everything.
    func finish(extra: [String: Any]) {
        imuLock.lock()
        if !imuBuffer.isEmpty { imuHandle.write(imuBuffer); imuBuffer.removeAll() }
        try? imuHandle.close()
        var imu = (meta["imu"] as? [String: Any]) ?? [:]
        imu["samples"] = imuSamples
        if let f = imuFirstT { imu["first_timestamp"] = f }
        if let l = imuLastT { imu["last_timestamp"] = l }
        meta["imu"] = imu
        imuLock.unlock()
        for (k, v) in extra { meta[k] = v }
        meta["finishedAt"] = ISO8601DateFormatter().string(from: Date())
        try? writeMeta()
        try? framesHandle.close()
    }

    private func writeMeta() throws {
        guard let data = JSONSanitizer.data(meta, options: [.prettyPrinted, .sortedKeys]) else {
            throw CocoaError(.coderInvalidValue)
        }
        try data.write(to: directory.appendingPathComponent("meta.json"))
    }
}

/// Helpers to turn AVFoundation depth maps into the on-disk plane.
enum TrueDepthPlane {
    /// Copies a float32 depth map into tightly packed little-endian metres, writing 0 for every
    /// invalid sample (NaN, +/-inf, <= 0). Returns the data and the number of valid samples.
    /// `flipHorizontally` mirrors each row (used when depth and colour came out in different orientations).
    /// The buffer must already be DepthFloat32 (use AVDepthData.converting first).
    static func metres(_ buffer: CVPixelBuffer, flipHorizontally: Bool = false) -> (data: Data, valid: Int) {
        CVPixelBufferLockBaseAddress(buffer, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(buffer, .readOnly) }
        let w = CVPixelBufferGetWidth(buffer), h = CVPixelBufferGetHeight(buffer)
        let stride = CVPixelBufferGetBytesPerRow(buffer)
        var out = [Float](repeating: 0, count: w * h)
        var valid = 0
        guard let base = CVPixelBufferGetBaseAddress(buffer) else { return (Data(count: w * h * 4), 0) }
        for y in 0..<h {
            let row = base.advanced(by: y * stride).assumingMemoryBound(to: Float.self)
            for x in 0..<w {
                let v = row[x]
                if v.isFinite && v > 0 { out[y * w + (flipHorizontally ? w - 1 - x : x)] = v; valid += 1 }
            }
        }
        return (out.withUnsafeBufferPointer { Data(buffer: $0) }, valid)
    }

    /// Median of valid samples in the centre window (fraction of width/height) of a packed plane.
    static func centreMedian(_ plane: Data, width w: Int, height h: Int, fraction: Float = 0.2) -> Float? {
        let hw = max(1, Int(Float(w) * fraction / 2)), hh = max(1, Int(Float(h) * fraction / 2))
        var v: [Float] = []
        plane.withUnsafeBytes { (raw: UnsafeRawBufferPointer) in
            let d = raw.bindMemory(to: Float.self)
            for y in max(0, h / 2 - hh)..<min(h, h / 2 + hh) {
                for x in max(0, w / 2 - hw)..<min(w, w / 2 + hw) where d[y * w + x] > 0 { v.append(d[y * w + x]) }
            }
        }
        guard !v.isEmpty else { return nil }
        return v.sorted()[v.count / 2]
    }
}
