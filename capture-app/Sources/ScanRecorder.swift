import ARKit
import AVFoundation
import Combine
import CoreImage
import Foundation
import SceneKit
import AudioToolbox
import UIKit

/// Drives the ARSession and, while recording, writes every Nth frame to disk.
///
/// On-disk layout of one scan (all indices zero-padded to 6 digits):
///
///     Documents/scans/<name>/
///       meta.json              device, resolutions, conventions
///       frames.jsonl           one JSON object per saved frame (see FrameRecord)
///       rgb/000000.jpg         1920x1440 color, sensor (landscape) orientation
///       depth/000000.f32       256x192 float32 little-endian, meters, row-major
///       smooth_depth/000000.f32  same, ARKit temporally smoothed depth
///       conf/000000.u8         256x192 uint8: 0 low, 1 medium, 2 high
///
/// Camera convention is ARKit's: +X right, +Y up, -Z forward (OpenGL style),
/// transform is camera-to-world. Intrinsics are for the full-resolution color
/// image; scale by (depthW/rgbW, depthH/rgbH) to use with the depth map.
final class ScanRecorder: NSObject, ObservableObject, ARSessionDelegate {

    // MARK: Published state for the UI
    @Published var isRecording = false
    @Published var savedFrames = 0
    @Published var droppedFrames = 0
    @Published var trackingState = "initializing"
    /// Whether the source chosen in Settings (@AppStorage "depthSource") works on this device.
    @Published var depthSupported = true
    @Published var currentScanName: String?
    /// Point cloud of the frames saved so far in the current scan.
    @Published var previewGeometry: SCNGeometry?
    @Published var previewPoints = 0
    /// Record pressed, tracking reset, waiting for the readiness gate to pass.
    @Published var isArming = false {
        didSet { if !isArming { countdownTask?.cancel(); countdown = 0 } }
    }
    /// Why we are not ready yet (nil = ready). Also shown as a hint while idle.
    @Published var gateMessage: String? = "Hold still…"
    @Published var linearSpeed = 0.0    // m/s
    @Published var angularSpeed = 0.0   // deg/s
    @Published var lightWarning = false
    @Published var failureMessage: String?

    /// Save every `stride`-th ARFrame. ARKit runs at 60 fps, so 4 -> 15 fps.
    var stride = 4

    let session = ARSession()
    /// Live coverage heatmap (rear LiDAR only; off when the "Coverage guide" toggle is off).
    let coverage = CoverageController()

    private var frameCounter = 0
    private var writer: FrameWriter?
    private let writeQueue = DispatchQueue(label: "foodscan.write", qos: .userInitiated)
    private var pendingWrites = 0
    private let maxPendingWrites = 6
    private let ciContext = CIContext(options: [.useSoftwareRenderer: false])
    private var cloud = PointCloud()
    private let previewQueue = DispatchQueue(label: "foodscan.preview", qos: .utility)
    private var previewBusy = false
    private var previewFrames = 0

    // Readiness gate. Apple publishes no numbers; these are practical values to tune on device.
    private let minFeaturePoints = 100
    private let minAmbient = 400.0                 // ARKit ambientIntensity: ~1000 = neutral indoor light
    private var depthRange: ClosedRange<Double> { useTrueDepth ? 0.15...0.5 : 0.25...0.8 }  // m, median of centre depth
    private let normalHold = 1.0                   // s of continuous .normal
    private var normalSince: TimeInterval?
    private var armedName = ""

    /// Front TrueDepth depth instead of rear LiDAR; resolved from Settings in start().
    private(set) var useTrueDepth = false
    private var lastDepthTimestamp: TimeInterval = -1

    // Motion / runaway. Good scans: 6-18 cm/s. Cap 0.6 m/s sustained ~0.3 s (runaway was >1.5 m/s).
    let runawaySpeed = 0.6
    private let runawayHold = 0.3
    private var lastPose: (t: TimeInterval, m: simd_float4x4)?
    private var overSince: TimeInterval?
    private var overAtFrame = 0

    // TrueDepth faces the food, so the screen is unseen: countdown, start/stop cues and spoken range hints.
    private var countdown = 0
    private var countdownTask: DispatchWorkItem?
    private let speech = AVSpeechSynthesizer()
    private var rangeCheckAt: TimeInterval = 0
    private var outSince: TimeInterval?
    private var lastSpoke: TimeInterval = -.infinity

    private func cue(_ sound: SystemSoundID, _ style: UIImpactFeedbackGenerator.FeedbackStyle = .medium) {
        AudioServicesPlaySystemSound(sound)
        UIImpactFeedbackGenerator(style: style).impactOccurred()
    }

    private func tickCountdown() {
        guard isArming, countdown > 0 else { return }
        cue(1057)  // short tink
        countdown -= 1
        let task = DispatchWorkItem { [weak self] in self?.tickCountdown() }
        countdownTask = task
        DispatchQueue.main.asyncAfter(deadline: .now() + 1, execute: task)
    }

    override init() {
        super.init()
        session.delegate = self
    }

    // MARK: Session lifecycle

    func start() {
        let wantFront = UserDefaults.standard.string(forKey: "depthSource") == "truedepth"
        let lidarOK = ARWorldTrackingConfiguration.supportsFrameSemantics(.sceneDepth)
        let frontOK = ARFaceTrackingConfiguration.isSupported
        depthSupported = wantFront ? frontOK : lidarOK
        // Unsupported choice: run the other sensor if the device has it (the alert still explains).
        useTrueDepth = wantFront ? frontOK : (!lidarOK && frontOK)
        if useTrueDepth {
            // Face tracking has no world tracking (poses are identity, poseSource "none"). Prefer a 4:3 format
            // so the RGB covers the same field of view as the 640x480 depth map.
            let config = ARFaceTrackingConfiguration()
            config.videoFormat = ARFaceTrackingConfiguration.supportedVideoFormats
                .filter { $0.imageResolution.width * 3 == $0.imageResolution.height * 4 }
                .max { $0.imageResolution.width < $1.imageResolution.width }
                ?? config.videoFormat
            session.run(config, options: [.resetTracking, .removeExistingAnchors])
            return
        }
        let config = ARWorldTrackingConfiguration()
        config.worldAlignment = .gravity
        var semantics: ARConfiguration.FrameSemantics = []
        if ARWorldTrackingConfiguration.supportsFrameSemantics(.sceneDepth) {
            semantics.insert(.sceneDepth)
        }
        if ARWorldTrackingConfiguration.supportsFrameSemantics(.smoothedSceneDepth) {
            semantics.insert(.smoothedSceneDepth)
        }
        config.frameSemantics = semantics
        // Keep the standard 1920x1440 stream. High-res capture has reported
        // RGB/depth misregistration on some iPad Pro models.
        config.isAutoFocusEnabled = true
        session.run(config, options: [.resetTracking, .removeExistingAnchors])
    }

    func pause() {
        isArming = false
        if isRecording { stopRecording() }
        session.pause()
    }

    // MARK: Recording

    /// Record button: reset tracking, then wait for the readiness gate; saving starts automatically.
    func startRecording(name: String) {
        guard !isRecording, !isArming else { return }
        armedName = name
        failureMessage = nil
        normalSince = nil
        gateMessage = "Hold still…"
        isArming = true
        if UserDefaults.standard.string(forKey: "depthSource") == "truedepth" {
            // Playback category so speech is audible while the ARSession runs.
            try? AVAudioSession.sharedInstance().setCategory(.playback, options: [.mixWithOthers])
            try? AVAudioSession.sharedInstance().setActive(true)
            countdown = 3
            tickCountdown()
        }
        // Fresh VIO state per scan: a long-running session can diverge (runaway poses).
        start()
    }

    func cancelArming() { isArming = false }

    private func beginRecording(name: String) {
        isArming = false
        do {
            let dir = try ScanStore.newScanDirectory(named: name)
            // Coverage guide mode (guided / free scan / off), latched here and written to meta.json. Rear LiDAR only.
            let guideMode: CoverageGuideMode? = useTrueDepth ? nil : CoverageController.modeInSettings
            writer = try FrameWriter(directory: dir, depthSource: useTrueDepth ? "truedepth" : "lidar",
                                     guideMode: guideMode?.rawValue, scanMode: "plated")
            frameCounter = 0
            lastDepthTimestamp = -1
            savedFrames = 0
            droppedFrames = 0
            previewQueue.async { self.cloud = PointCloud(); self.previewFrames = 0 }
            previewGeometry = nil
            previewPoints = 0
            currentScanName = dir.lastPathComponent
            lastPose = nil
            linearSpeed = 0; angularSpeed = 0  // else the previous scan's last speeds leak into frame 0
            overSince = nil
            isRecording = true
            if let m = guideMode, m.runsEngine { coverage.begin(mode: m) }
            outSince = nil; lastSpoke = -.infinity
            if useTrueDepth { cue(1113, .heavy) }  // distinct start sound
        } catch {
            print("Failed to start recording: \(error)")
        }
    }

    func stopRecording(failure: TrackingFailure? = nil) {
        guard isRecording else { return }
        isRecording = false
        speech.stopSpeaking(at: .immediate)
        if useTrueDepth { cue(1114, .heavy) }  // distinct stop sound
        let w = writer
        writer = nil
        let n = savedFrames
        if coverage.isActive {
            // Coverage on: the final summary (and optional voxel dump) is computed on the coverage queue, then written here.
            coverage.finish { summary, dump in
                self.writeQueue.async {
                    if let dump = dump, let dir = w?.directory {
                        try? dump.write(to: dir.appendingPathComponent("coverage_voxels.bin"))
                    }
                    w?.finish(savedFrames: n, failure: failure, coverage: summary)
                }
            }
        } else {
            writeQueue.async {
                w?.finish(savedFrames: n, failure: failure)
            }
        }
        previewQueue.async {
            let g = self.cloud.geometry()
            DispatchQueue.main.async { self.previewGeometry = g }
        }
    }

    // MARK: ARSessionDelegate

    func session(_ session: ARSession, didUpdate frame: ARFrame) {
        let state: String
        switch useTrueDepth ? ARCamera.TrackingState.normal : frame.camera.trackingState {
        case .normal: state = "normal"
        case .notAvailable: state = "not available"
        case .limited(let reason):
            switch reason {
            case .initializing: state = "limited: initializing"
            case .excessiveMotion: state = "limited: excessive motion"
            case .insufficientFeatures: state = "limited: insufficient features"
            case .relocalizing: state = "limited: relocalizing"
            @unknown default: state = "limited"
            }
        }
        if state != trackingState { trackingState = state }
        coverage.noteTracking(normal: state == "normal")
        // No world tracking on the front camera: constant identity pose, so no speeds / runaway.
        let cameraT = useTrueDepth ? matrix_identity_float4x4 : frame.camera.transform

        let features = frame.rawFeaturePoints?.points.count ?? 0
        let ambient = frame.lightEstimate?.ambientIntensity
        lightWarning = (ambient ?? .infinity) < minAmbient

        if isArming { updateGate(frame, normal: state == "normal", features: features) }
        guard isRecording, let writer = writer else { return }
        if useTrueDepth { speakRangeHint(frame) }

        // Speed from poses ~0.1 s apart (60 fps differences are too noisy).
        if let (lt, lm) = lastPose {
            let dt = frame.timestamp - lt
            if dt >= 0.1 {
                let m = cameraT
                let dp = m.columns.3 - lm.columns.3
                linearSpeed = Double(simd_length(SIMD3(dp.x, dp.y, dp.z))) / dt
                let dq = simd_quatf(lm).inverse * simd_quatf(m)
                angularSpeed = Double(2 * acos(min(1, abs(dq.real)))) * 180 / .pi / dt
                lastPose = (frame.timestamp, m)
                if linearSpeed > runawaySpeed {
                    if overSince == nil { overSince = frame.timestamp; overAtFrame = savedFrames }
                    if frame.timestamp - overSince! >= runawayHold {
                        failureMessage = "Tracking lost — scan stopped, please rescan"
                        stopRecording(failure: TrackingFailure(
                            frame: overAtFrame,
                            reason: String(format: "linear speed %.2f m/s > %.1f m/s for %.1f s while tracking normal",
                                           linearSpeed, runawaySpeed, runawayHold)))
                        return
                    }
                } else { overSince = nil }
            }
        } else { lastPose = (frame.timestamp, cameraT) }

        // Poses from limited tracking (initializing/excessive motion) are unreliable.
        guard state == "normal" else { return }
        let depthMap: CVPixelBuffer
        var confMap: CVPixelBuffer?
        var smoothMap: CVPixelBuffer?
        var intrinsics = frame.camera.intrinsics
        if useTrueDepth {
            // capturedDepthData arrives at a lower rate than video and is often nil: save each new depth only.
            guard let dd = frame.capturedDepthData, frame.capturedDepthDataTimestamp != lastDepthTimestamp else { return }
            lastDepthTimestamp = frame.capturedDepthDataTimestamp
            // Disparity / Float16 -> float32 meters.
            depthMap = dd.converting(toDepthDataType: kCVPixelFormatType_DepthFloat32).depthDataMap
            intrinsics = Self.rgbIntrinsics(frame, depth: dd, depthMap: depthMap)
        } else {
            frameCounter += 1
            guard frameCounter % stride == 0, let depth = frame.sceneDepth else { return }
            depthMap = depth.depthMap
            confMap = depth.confidenceMap
            smoothMap = frame.smoothedSceneDepth?.depthMap
        }

        // Back-pressure: if the writer is behind, drop rather than stall ARKit.
        guard pendingWrites < maxPendingWrites else {
            droppedFrames += 1
            return
        }

        // Copy everything we need off the ARFrame now; the frame's buffers are
        // recycled by ARKit after this callback returns.
        let index = savedFrames
        let record = FrameRecord(
            index: index,
            timestamp: frame.timestamp,
            trackingState: state,
            intrinsics: intrinsics,
            transform: cameraT,
            imageWidth: Int(frame.camera.imageResolution.width),
            imageHeight: Int(frame.camera.imageResolution.height),
            depthWidth: CVPixelBufferGetWidth(depthMap),
            depthHeight: CVPixelBufferGetHeight(depthMap),
            exposureDuration: frame.camera.exposureDuration,
            exposureOffset: frame.camera.exposureOffset,
            featurePoints: features,
            ambientIntensity: ambient.map(Double.init),
            linearSpeed: linearSpeed,
            angularSpeed: angularSpeed
        )
        let depthData = PixelBufferCopy.floatPlane(depthMap)
        let confData = confMap.map { PixelBufferCopy.bytePlane($0) }
        // TrueDepth has no smoothed depth or confidence; the loader reads smooth_depth/ only on request.
        let smoothData = smoothMap.map { PixelBufferCopy.floatPlane($0) } ?? (useTrueDepth ? depthData : nil)
        let ciImage = CIImage(cvPixelBuffer: frame.capturedImage)

        // Coverage guide: same frames, same copied buffers; the work happens on its own queue (no-op when off).
        if !useTrueDepth { coverage.ingest(record: record, depth: depthData, confidence: confData) }

        // Live preview: skip frames while the previous one is still being fused.
        if !previewBusy {
            previewBusy = true
            previewQueue.async { [ciContext] in
                let rgba = PointCloud.rgba(ciImage, width: record.depthWidth, height: record.depthHeight,
                                           context: ciContext)
                self.cloud.add(record: record, depth: depthData, confidence: confData, rgba: rgba)
                self.previewFrames += 1
                // Rebuilding the SceneKit geometry is the expensive part; ~3 Hz is plenty.
                let geometry = self.previewFrames % 5 == 1 ? self.cloud.geometry() : nil
                let points = self.cloud.count
                DispatchQueue.main.async {
                    self.previewBusy = false
                    self.previewPoints = points
                    if let g = geometry { self.previewGeometry = g }
                }
            }
        }

        savedFrames += 1
        pendingWrites += 1
        writeQueue.async { [ciContext] in
            defer { DispatchQueue.main.async { self.pendingWrites -= 1 } }
            guard let jpeg = ciContext.jpegRepresentation(
                of: ciImage,
                colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!,
                options: [CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String): 0.92]
            ) else { return }
            do {
                try writer.write(record: record, jpeg: jpeg, depth: depthData,
                                 smoothDepth: smoothData, confidence: confData)
            } catch {
                print("write failed for frame \(index): \(error)")
            }
        }
    }

    /// Intrinsics to store for the RGB image. The loader derives depth intrinsics as diag(dw/rw, dh/rh) @ K, which
    /// is only right if depth and RGB cover the same field of view (same aspect, e.g. a 4:3 video format). If the
    /// aspects differ (no 4:3 format), pre-multiply the depth map's own calibration by diag(rw/dw, rh/dh) so the
    /// loader's scaling cancels out and recovers exactly those depth intrinsics (K_rgb is then only nominal).
    private static func rgbIntrinsics(_ frame: ARFrame, depth: AVDepthData, depthMap: CVPixelBuffer) -> simd_float3x3 {
        let rw = Float(frame.camera.imageResolution.width), rh = Float(frame.camera.imageResolution.height)
        let dw = Float(CVPixelBufferGetWidth(depthMap)), dh = Float(CVPixelBufferGetHeight(depthMap))
        guard abs(rw / rh - dw / dh) > 0.01, let cal = depth.cameraCalibrationData else {
            return frame.camera.intrinsics
        }
        let ref = cal.intrinsicMatrixReferenceDimensions
        let kd = simd_float3x3(diagonal: SIMD3(dw / Float(ref.width), dh / Float(ref.height), 1)) * cal.intrinsicMatrix
        return simd_float3x3(diagonal: SIMD3(rw / dw, rh / dh, 1)) * kd
    }

    private func updateGate(_ frame: ARFrame, normal: Bool, features: Int) {
        var msg: String?
        if !normal { normalSince = nil } else if normalSince == nil { normalSince = frame.timestamp }
        if countdown > 0 {
            msg = "Starting in \(countdown)"
        } else if !normal || frame.timestamp - (normalSince ?? frame.timestamp) < normalHold {
            msg = "Hold still…"
        } else if !useTrueDepth && features < minFeaturePoints {
            msg = "Low texture: add a patterned placemat"
        } else if lightWarning {
            msg = "Too dark"
        } else if let d = centreDepth(frame), !depthRange.contains(d) {
            msg = d < depthRange.lowerBound ? "Move farther" : "Move closer"
        }
        if msg != gateMessage { gateMessage = msg }
        if msg == nil { beginRecording(name: armedName) }
    }

    /// Say "move closer/back" once the centre depth has been out of range for 0.5 s, at most every 2 s.
    private func speakRangeHint(_ frame: ARFrame) {
        guard frame.timestamp - rangeCheckAt >= 0.1 else { return }  // depth conversion is costly
        rangeCheckAt = frame.timestamp
        guard let d = centreDepth(frame), !depthRange.contains(d) else { outSince = nil; return }
        if outSince == nil { outSince = frame.timestamp }
        guard frame.timestamp - outSince! >= 0.5, frame.timestamp - lastSpoke >= 2, !speech.isSpeaking else { return }
        lastSpoke = frame.timestamp
        speech.speak(AVSpeechUtterance(string: d < depthRange.lowerBound ? "move back" : "move closer"))
    }

    /// Median depth (m) of a 33x33 window at the image centre; nil if no valid samples.
    private func centreDepth(_ frame: ARFrame) -> Double? {
        guard let map = useTrueDepth ? frame.capturedDepthData?.converting(toDepthDataType: kCVPixelFormatType_DepthFloat32).depthDataMap
                                     : frame.sceneDepth?.depthMap else { return nil }
        CVPixelBufferLockBaseAddress(map, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(map, .readOnly) }
        guard let base = CVPixelBufferGetBaseAddress(map) else { return nil }
        let w = CVPixelBufferGetWidth(map), h = CVPixelBufferGetHeight(map)
        let stride = CVPixelBufferGetBytesPerRow(map)
        var v: [Float] = []
        for y in (h / 2 - 16)..<(h / 2 + 17) {
            let row = base.advanced(by: y * stride).assumingMemoryBound(to: Float.self)
            for x in (w / 2 - 16)..<(w / 2 + 17) where row[x].isFinite && row[x] > 0 { v.append(row[x]) }
        }
        guard !v.isEmpty else { return nil }
        return Double(v.sorted()[v.count / 2])
    }

    func session(_ session: ARSession, didFailWithError error: Error) {
        trackingState = "error: \(error.localizedDescription)"
    }

    func sessionWasInterrupted(_ session: ARSession) {
        trackingState = "interrupted"
        isArming = false
        if isRecording { stopRecording() }
    }

    func sessionInterruptionEnded(_ session: ARSession) {
        start()
    }
}

/// Copies a CVPixelBuffer plane into a tightly packed Data (handles row padding).
enum PixelBufferCopy {
    static func floatPlane(_ buffer: CVPixelBuffer) -> Data {
        copyPlane(buffer, bytesPerPixel: 4)
    }

    static func bytePlane(_ buffer: CVPixelBuffer) -> Data {
        copyPlane(buffer, bytesPerPixel: 1)
    }

    private static func copyPlane(_ buffer: CVPixelBuffer, bytesPerPixel: Int) -> Data {
        CVPixelBufferLockBaseAddress(buffer, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(buffer, .readOnly) }
        let width = CVPixelBufferGetWidth(buffer)
        let height = CVPixelBufferGetHeight(buffer)
        let bytesPerRow = CVPixelBufferGetBytesPerRow(buffer)
        let rowBytes = width * bytesPerPixel
        var data = Data(count: rowBytes * height)
        guard let base = CVPixelBufferGetBaseAddress(buffer) else { return data }
        data.withUnsafeMutableBytes { dst in
            for row in 0..<height {
                let src = base.advanced(by: row * bytesPerRow)
                dst.baseAddress!.advanced(by: row * rowBytes)
                    .copyMemory(from: src, byteCount: rowBytes)
            }
        }
        return data
    }
}
