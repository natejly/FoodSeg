import AVFoundation
import AudioToolbox
import Combine
import CoreImage
import CoreMotion
import Foundation
import ImageIO
import UIKit

/// Front-camera scanning: colour from the front camera, depth from the TrueDepth structured-light sensor.
///
/// This uses AVFoundation (not ARKit): ARKit has no world tracking with the front camera, so there are
/// no poses ("transform": null); they are estimated offline. Colour and depth arrive together through an
/// `AVCaptureDataOutputSynchronizer`; CoreMotion device motion is logged at 100 Hz for offline pose
/// estimation. The on-disk format is documented in docs/TRUEDEPTH_CAPTURE.md.
///
/// Threading:
///  - `sessionQueue`: AVCaptureSession configuration / start / stop.
///  - `dataQueue`: synchronizer callbacks and all "recording" state (`rec`, `cueMode`, ...).
///  - `writeQueue`: JPEG encoding and file writes. Frames are dropped, never queued unboundedly.
///  - main: @Published state, countdown, auto-stop timer, cues.
final class FrontScanRecorder: NSObject, ObservableObject, AVCaptureDataOutputSynchronizerDelegate {

    // MARK: Constants

    /// PROVISIONAL working range (metres) for the median of valid depth in the centre region.
    /// Taken from the TrueDepth range used by the existing ARKit front path (0.15-0.5 m); it has NOT been
    /// validated for plates on a table. Tune after real captures.
    static let provisionalWorkingRange: ClosedRange<Float> = 0.15...0.50
    static let defaultMaxDuration: TimeInterval = 30
    static let maxDurationKey = "frontMaxDuration"
    static let filterKey = "frontFilterDepth"
    static let countdownSeconds = 3
    static let imuHz = 100.0
    /// Frames being JPEG-encoded/written at once. Each holds a camera buffer, and the capture pool is small,
    /// so keep this low; excess frames are counted as drops.
    private let maxPendingWrites = 3

    static var isAvailable: Bool {
        AVCaptureDevice.default(.builtInTrueDepthCamera, for: .video, position: .front) != nil
    }

    // MARK: Published UI state (main thread only)

    @Published var isRunning = false           // camera session running
    enum Phase { case idle, countdown, recording, finalising }
    @Published private(set) var phase = Phase.idle
    @Published var countdown = 0               // seconds left while phase == .countdown
    @Published var savedFrames = 0
    @Published var droppedFrames = 0
    @Published var fps = 0.0
    @Published var centreDepth: Float?
    @Published var rangeState = "no depth"     // "ok" | "too close" | "too far" | "no depth"
    @Published var elapsed = 0.0
    @Published var currentScanName: String?
    @Published var failureMessage: String?
    @Published var sensorSummary = ""

    var isRecording: Bool { phase == .recording }
    var isBusy: Bool { phase != .idle }

    // MARK: Capture objects

    let session = AVCaptureSession()
    private let sessionQueue = DispatchQueue(label: "foodscan.front.session")
    private let dataQueue = DispatchQueue(label: "foodscan.front.data", qos: .userInitiated)
    private let writeQueue = DispatchQueue(label: "foodscan.front.write", qos: .userInitiated)
    private let videoOutput = AVCaptureVideoDataOutput()
    private let depthOutput = AVCaptureDepthDataOutput()
    private var synchronizer: AVCaptureDataOutputSynchronizer?
    private var device: AVCaptureDevice?
    private var configured = false
    private let motion = CMMotionManager()
    private let motionQueue: OperationQueue = {
        let q = OperationQueue()
        q.maxConcurrentOperationCount = 1
        q.name = "foodscan.front.motion"
        return q
    }()
    private let ciContext = CIContext(options: [.useSoftwareRenderer: false])

    /// What the device was configured to (written into meta.json).
    private struct SensorInfo {
        var videoWidth = 0, videoHeight = 0
        var depthWidth = 0, depthHeight = 0
        var depthDeliveredType = ""
        var fps = 0.0
        var videoMirrored = false, depthMirrored = false
        /// Depth connection could not be unmirrored like colour: depth is flipped horizontally before writing.
        var depthFlippedInSoftware: Bool { videoMirrored != depthMirrored }
    }
    private var sensor = SensorInfo()

    // MARK: Recording state (dataQueue only)

    private final class Recording {
        let writer: FrontScanWriter
        let startedUptime: TimeInterval
        let maxDuration: TimeInterval
        let filtering: Bool
        var index = 0
        var pending = 0
        var backpressureDrops = 0
        var sensorDrops = 0
        var noCalibrationDrops = 0
        var consecutiveNoCal = 0
        var stopRequested = false
        var firstT: Double?
        var lastT: Double?
        var tableKey: Data?
        var tablesVaried = false
        var depthWidth = 0, depthHeight = 0, imageWidth = 0, imageHeight = 0
        init(writer: FrontScanWriter, maxDuration: TimeInterval, filtering: Bool) {
            self.writer = writer
            self.maxDuration = maxDuration
            self.filtering = filtering
            self.startedUptime = ProcessInfo.processInfo.systemUptime
        }
    }
    private var rec: Recording?
    private var cueMode = false              // countdown or recording: analyse range and cue
    private var lastAnalysis = -Double.infinity
    private var outSince: Double?
    private var lastCueAt = -Double.infinity
    private var fpsWindow: [Double] = []
    private var lastPublish = -Double.infinity

    // MARK: Main-thread state

    private var armedName = ""
    private var countdownTask: DispatchWorkItem?
    private var autoStopTask: DispatchWorkItem?
    private var tickTimer: Timer?
    private let speech = AVSpeechSynthesizer()

    override init() {
        super.init()
        let nc = NotificationCenter.default
        nc.addObserver(self, selector: #selector(sessionRuntimeError(_:)),
                       name: AVCaptureSession.runtimeErrorNotification, object: session)
        nc.addObserver(self, selector: #selector(sessionInterrupted(_:)),
                       name: AVCaptureSession.wasInterruptedNotification, object: session)
    }

    deinit { NotificationCenter.default.removeObserver(self) }

    // MARK: Session lifecycle

    func start() {
        DispatchQueue.main.async { self.failureMessage = nil }
        AVCaptureDevice.requestAccess(for: .video) { granted in
            self.sessionQueue.async {
                guard granted else { self.fail("Camera access denied. Enable it in Settings > FoodScan."); return }
                if !self.configured {
                    guard self.configure() else { return }
                    self.configured = true
                }
                if !self.session.isRunning { self.session.startRunning() }
                let running = self.session.isRunning
                DispatchQueue.main.async { self.isRunning = running }
            }
        }
    }

    /// Stops any recording/countdown and the capture session. `completion` runs on the main thread after
    /// `stopRunning()` has returned (the camera is released), so the other mode can start safely.
    func stopSession(completion: (() -> Void)? = nil) {
        DispatchQueue.main.async {
            self.abort(reason: "session_stopped")
        }
        sessionQueue.async {
            if self.session.isRunning { self.session.stopRunning() }
            DispatchQueue.main.async {
                self.isRunning = false
                completion?()
            }
        }
    }

    private func fail(_ message: String) {
        DispatchQueue.main.async { self.failureMessage = message; self.isRunning = false }
    }

    /// Runs on sessionQueue. Picks the depth format, wires outputs + synchronizer, disables mirroring.
    private func configure() -> Bool {
        guard let dev = AVCaptureDevice.default(.builtInTrueDepthCamera, for: .video, position: .front) else {
            fail("This device has no TrueDepth camera."); return false
        }
        guard let (videoFormat, depthFormat) = Self.bestFormats(for: dev) else {
            fail("The TrueDepth camera reports no depth formats."); return false
        }
        device = dev
        session.beginConfiguration()
        defer { session.commitConfiguration() }
        do {
            let input = try AVCaptureDeviceInput(device: dev)
            guard session.canAddInput(input) else { fail("Cannot add the TrueDepth camera input."); return false }
            session.addInput(input)
        } catch {
            fail("Camera input failed: \(error.localizedDescription)"); return false
        }
        videoOutput.alwaysDiscardsLateVideoFrames = true   // drop, never block the capture queue
        depthOutput.alwaysDiscardsLateDepthData = true
        depthOutput.isFilteringEnabled = UserDefaults.standard.bool(forKey: Self.filterKey)
        guard session.canAddOutput(videoOutput), session.canAddOutput(depthOutput) else {
            fail("Cannot add video/depth outputs."); return false
        }
        session.addOutput(videoOutput)
        session.addOutput(depthOutput)

        // Save unmirrored sensor-orientation frames: turn off the (front-camera default) mirroring on
        // BOTH data connections so colour and depth are in the same orientation as the intrinsics.
        if let c = videoOutput.connection(with: .video), c.isVideoMirroringSupported {
            c.automaticallyAdjustsVideoMirroring = false
            c.isVideoMirrored = false
        }
        if let c = depthOutput.connection(with: .depthData), c.isVideoMirroringSupported {
            c.automaticallyAdjustsVideoMirroring = false
            c.isVideoMirrored = false
        }

        // Formats must be set after the outputs are added (adding a depth output can reset them).
        var fps = 0.0
        do {
            try dev.lockForConfiguration()
            dev.activeFormat = videoFormat
            dev.activeDepthDataFormat = depthFormat
            // Run at the depth stream's native (max) rate, limited by what the video format supports.
            let depthRate = depthFormat.videoSupportedFrameRateRanges.map { $0.maxFrameRate }.max() ?? 30
            let videoRate = videoFormat.videoSupportedFrameRateRanges.map { $0.maxFrameRate }.max() ?? 30
            fps = min(depthRate, videoRate)
            let duration = CMTime(value: 1, timescale: CMTimeScale(fps.rounded()))
            dev.activeVideoMinFrameDuration = duration
            dev.activeVideoMaxFrameDuration = duration
            dev.unlockForConfiguration()
        } catch {
            fail("Could not configure the TrueDepth format: \(error.localizedDescription)"); return false
        }

        let vd = CMVideoFormatDescriptionGetDimensions(videoFormat.formatDescription)
        let dd = CMVideoFormatDescriptionGetDimensions(depthFormat.formatDescription)
        sensor = SensorInfo(
            videoWidth: Int(vd.width), videoHeight: Int(vd.height),
            depthWidth: Int(dd.width), depthHeight: Int(dd.height),
            depthDeliveredType: Self.fourCC(CMFormatDescriptionGetMediaSubType(depthFormat.formatDescription)),
            fps: fps,
            videoMirrored: videoOutput.connection(with: .video)?.isVideoMirrored ?? false,
            depthMirrored: depthOutput.connection(with: .depthData)?.isVideoMirrored ?? false)

        let sync = AVCaptureDataOutputSynchronizer(dataOutputs: [videoOutput, depthOutput])
        sync.setDelegate(self, queue: dataQueue)
        synchronizer = sync

        let summary = "\(sensor.videoWidth)x\(sensor.videoHeight) colour, \(sensor.depthWidth)x\(sensor.depthHeight) "
            + "\(sensor.depthDeliveredType) depth @ \(Int(fps.rounded())) fps"
        DispatchQueue.main.async { self.sensorSummary = summary }
        return true
    }

    /// Highest depth resolution wins; ties prefer DepthFloat32, then 4:3 colour, then colour size closest to
    /// (and not above) 1920x1440 so images stay comparable to the rear mode and cheap to encode.
    private static func bestFormats(for dev: AVCaptureDevice) -> (AVCaptureDevice.Format, AVCaptureDevice.Format)? {
        let cap = 1920 * 1440
        var best: (v: AVCaptureDevice.Format, d: AVCaptureDevice.Format, score: (Int, Int, Int, Int))?
        for f in dev.formats {
            let vd = CMVideoFormatDescriptionGetDimensions(f.formatDescription)
            let vPix = Int(vd.width) * Int(vd.height)
            for df in f.supportedDepthDataFormats {
                let dd = CMVideoFormatDescriptionGetDimensions(df.formatDescription)
                let isF32 = CMFormatDescriptionGetMediaSubType(df.formatDescription) == kCVPixelFormatType_DepthFloat32
                let is43 = Int(vd.width) * 3 == Int(vd.height) * 4
                let score = (Int(dd.width) * Int(dd.height), isF32 ? 1 : 0, is43 ? 1 : 0,
                             vPix <= cap ? vPix : -vPix)
                if best == nil || score > best!.score { best = (f, df, score) }
            }
        }
        return best.map { ($0.v, $0.d) }
    }

    private static func fourCC(_ v: OSType) -> String {
        let bytes = [UInt8((v >> 24) & 255), UInt8((v >> 16) & 255), UInt8((v >> 8) & 255), UInt8(v & 255)]
        return String(bytes: bytes, encoding: .ascii) ?? String(v)
    }

    @objc private func sessionRuntimeError(_ n: Notification) {
        DispatchQueue.main.async {
            self.failureMessage = "Camera error: scan stopped"
            self.abort(reason: "session_runtime_error")
        }
    }

    @objc private func sessionInterrupted(_ n: Notification) {
        DispatchQueue.main.async {
            self.abort(reason: "session_interrupted")
        }
    }

    // MARK: State machine (main thread only)
    //
    // idle -> countdown -> recording -> finalising -> idle. `phase` is the single source of truth; every
    // transition happens on the main thread, and `isRecording` / `countdown` / `isBusy` are derived from it.
    // The recording hand-off to dataQueue is a single FIFO block, and stop enqueues behind it, so a stop
    // cannot overtake a start. Stop during countdown just cancels (nothing was created yet).

    /// Record button: countdown (screen faces away), then recording starts automatically.
    func startRecording(name: String) {
        guard isRunning, phase == .idle else { return }
        armedName = name
        failureMessage = nil
        // Playback category so cues are audible; mix with others so nothing else is interrupted.
        try? AVAudioSession.sharedInstance().setCategory(.playback, options: [.mixWithOthers])
        try? AVAudioSession.sharedInstance().setActive(true)
        // Apply the (user-toggled) depth filter; takes effect before recording starts (countdown is 3 s).
        let filter = UserDefaults.standard.bool(forKey: Self.filterKey)
        sessionQueue.async { self.depthOutput.isFilteringEnabled = filter }
        dataQueue.async { self.cueMode = true; self.outSince = nil; self.lastCueAt = -.infinity }
        countdown = Self.countdownSeconds
        phase = .countdown
        cue(sound: 1057, haptic: .light)
        scheduleTick()
    }

    private func scheduleTick() {
        let task = DispatchWorkItem { [weak self] in
            guard let self, self.phase == .countdown else { return }
            self.countdown -= 1
            if self.countdown <= 0 {
                self.beginRecording(name: self.armedName)
            } else {
                self.cue(sound: 1057, haptic: .light)
                self.scheduleTick()
            }
        }
        countdownTask = task
        DispatchQueue.main.asyncAfter(deadline: .now() + 1, execute: task)
    }

    /// Full-screen tap target: stops a recording or cancels a countdown. Ignored while finalising.
    func stopOrCancel() {
        switch phase {
        case .countdown: cancelCountdown()
        case .recording: stopRecording(reason: "user_stop")
        case .idle, .finalising: break
        }
    }

    func cancelCountdown() {
        guard phase == .countdown else { return }
        countdownTask?.cancel()
        countdownTask = nil
        countdown = 0
        phase = .idle
        dataQueue.async { self.cueMode = false }
    }

    /// countdown -> recording. Creates the writer synchronously on main (a few small file creations) so the
    /// phase flips only when recording really exists.
    private func beginRecording(name: String) {
        countdownTask = nil
        countdown = 0
        let maxDuration = (UserDefaults.standard.object(forKey: Self.maxDurationKey) as? Double)
            ?? Self.defaultMaxDuration
        let filter = UserDefaults.standard.bool(forKey: Self.filterKey)
        let writer: FrontScanWriter, dir: URL
        do {
            dir = try ScanStore.newScanDirectory(named: name)
            writer = try FrontScanWriter(directory: dir, meta: initialMeta(maxDuration: maxDuration, filtering: filter))
        } catch {
            failureMessage = "Could not start recording: \(error.localizedDescription)"
            phase = .idle
            dataQueue.async { self.cueMode = false }
            return
        }
        savedFrames = 0; droppedFrames = 0; fps = 0; elapsed = 0
        currentScanName = dir.lastPathComponent
        phase = .recording
        cue(sound: 1113, haptic: .heavy)
        startTimers(maxDuration: maxDuration)
        dataQueue.async {
            self.fpsWindow = []
            self.startIMU(writer)
            self.rec = Recording(writer: writer, maxDuration: maxDuration, filtering: filter)
        }
    }

    private func startTimers(maxDuration: TimeInterval) {
        let begin = Date()
        tickTimer?.invalidate()
        tickTimer = Timer.scheduledTimer(withTimeInterval: 0.25, repeats: true) { [weak self] _ in
            self?.elapsed = Date().timeIntervalSince(begin)
        }
        let task = DispatchWorkItem { [weak self] in self?.stopRecording(reason: "auto_stop_duration") }
        autoStopTask = task
        DispatchQueue.main.asyncAfter(deadline: .now() + maxDuration, execute: task)
    }

    /// Cancels a countdown or stops a recording (recording -> finalising -> idle). Safe in any phase.
    func abort(reason: String) {
        switch phase {
        case .countdown: cancelCountdown()
        case .recording: stopRecording(reason: reason)
        case .idle, .finalising: break
        }
    }

    /// recording -> finalising -> idle (idle is reached once meta.json and the files are closed).
    func stopRecording(reason: String = "user_stop") {
        guard phase == .recording else { return }
        phase = .finalising
        autoStopTask?.cancel(); autoStopTask = nil
        tickTimer?.invalidate(); tickTimer = nil
        speech.stopSpeaking(at: .immediate)
        cue(sound: 1114, haptic: .heavy)
        dataQueue.async {
            self.cueMode = false
            guard let r = self.rec else {
                DispatchQueue.main.async { self.phase = .idle }
                return
            }
            self.rec = nil
            self.motion.stopDeviceMotionUpdates()
            let now = ProcessInfo.processInfo.systemUptime
            let saved = r.index
            var extra: [String: Any] = [
                "savedFrames": saved,
                "stop_reason": reason,
                "duration_s": now - r.startedUptime,
                "dropped_frames": ["backpressure": r.backpressureDrops,
                                   "sensor_or_unsynchronised": r.sensorDrops,
                                   "no_calibration": r.noCalibrationDrops],
                "distortion_tables_constant": !r.tablesVaried,
            ]
            if reason == "no_calibration" { extra["error"] = Self.noCalibrationMessage }
            if let f = r.firstT, let l = r.lastT, saved > 1, l > f {
                extra["actual_fps"] = Double(saved - 1) / (l - f)
                extra["first_frame_timestamp"] = f
                extra["last_frame_timestamp"] = l
            }
            // Frames already queued run first (serial queue); wait for in-flight IMU callbacks, then finalise.
            self.writeQueue.async {
                self.motionQueue.waitUntilAllOperationsAreFinished()
                r.writer.finish(extra: extra)
                DispatchQueue.main.async { self.phase = .idle }
            }
        }
    }

    // MARK: Cues (main thread)

    private func cue(sound: SystemSoundID, haptic: UIImpactFeedbackGenerator.FeedbackStyle) {
        AudioServicesPlaySystemSound(sound)
        UIImpactFeedbackGenerator(style: haptic).impactOccurred()
    }

    private func rangeCue(_ state: String) {
        guard !speech.isSpeaking else { return }
        UINotificationFeedbackGenerator().notificationOccurred(.warning)
        speech.speak(AVSpeechUtterance(string: state == "too close" ? "Too close. Move back." : "Too far. Move closer."))
    }

    // MARK: IMU (dataQueue)

    private func startIMU(_ writer: FrontScanWriter) {
        guard motion.isDeviceMotionAvailable else { return }
        motion.deviceMotionUpdateInterval = 1.0 / Self.imuHz
        motion.startDeviceMotionUpdates(using: .xArbitraryZVertical, to: motionQueue) { [weak writer] m, _ in
            guard let m, let writer else { return }
            let q = m.attitude.quaternion
            writer.appendIMU(
                timestamp: m.timestamp,
                receivedAt: ProcessInfo.processInfo.systemUptime,
                attitude: [q.x, q.y, q.z, q.w],
                rotationRate: [m.rotationRate.x, m.rotationRate.y, m.rotationRate.z],
                userAcceleration: [m.userAcceleration.x, m.userAcceleration.y, m.userAcceleration.z],
                gravity: [m.gravity.x, m.gravity.y, m.gravity.z])
        }
    }

    // MARK: Synchronized frames (dataQueue)

    func dataOutputSynchronizer(_ synchronizer: AVCaptureDataOutputSynchronizer,
                                didOutput collection: AVCaptureSynchronizedDataCollection) {
        let recording = rec
        guard cueMode || recording != nil else { return }
        guard let vs = collection.synchronizedData(for: videoOutput) as? AVCaptureSynchronizedSampleBufferData,
              let ds = collection.synchronizedData(for: depthOutput) as? AVCaptureSynchronizedDepthData else {
            recording?.sensorDrops += 1   // one stream had no data for this timestamp
            return
        }
        if vs.sampleBufferWasDropped || ds.depthDataWasDropped { recording?.sensorDrops += 1; return }
        guard let pixels = CMSampleBufferGetImageBuffer(vs.sampleBuffer) else { return }

        // Colour timestamp = CMSampleBuffer presentation time (host-time clock), seconds.
        let t = CMSampleBufferGetPresentationTimeStamp(vs.sampleBuffer).seconds
        let depthData = ds.depthData
        // Disparity / Float16 -> float32 metres. (Invalid samples come out NaN/0; we write 0.)
        let f32 = depthData.depthDataType == kCVPixelFormatType_DepthFloat32
            ? depthData : depthData.converting(toDepthDataType: kCVPixelFormatType_DepthFloat32)
        let map = f32.depthDataMap
        let dw = CVPixelBufferGetWidth(map), dh = CVPixelBufferGetHeight(map)
        // Colour and depth must share one orientation; if the depth connection ignored our mirroring request, flip it.
        let (plane, valid) = TrueDepthPlane.metres(map, flipHorizontally: sensor.depthFlippedInSoftware)

        if t - lastAnalysis >= 0.1 {
            lastAnalysis = t
            analyseRange(plane, width: dw, height: dh, t: t)
        }
        guard let rec = recording else { return }

        // The loader needs non-null intrinsics. No calibration -> skip and count; do not write a record that
        // would crash it. (A field-of-view guess from the format was deliberately not used.)
        guard let cal = depthData.cameraCalibrationData else {
            noCalibration(rec, t: t); return
        }
        let ref0 = cal.intrinsicMatrixReferenceDimensions
        let k0 = cal.intrinsicMatrix
        let e0 = cal.extrinsicMatrix
        let extrinsicsFinite = (0..<4).allSatisfy { c in (0..<3).allSatisfy { r in e0[c][r].isFinite } }
        guard ref0.width > 0, ref0.height > 0, k0[0][0].isFinite, k0[1][1].isFinite,
              k0[2][0].isFinite, k0[2][1].isFinite, k0[0][0] > 0, k0[1][1] > 0,
              cal.pixelSize.isFinite, cal.lensDistortionCenter.x.isFinite, cal.lensDistortionCenter.y.isFinite,
              extrinsicsFinite else {
            noCalibration(rec, t: t); return
        }
        rec.consecutiveNoCal = 0

        // Back-pressure: if the writer is behind, drop this frame rather than block the capture queue.
        guard rec.pending < maxPendingWrites else { rec.backpressureDrops += 1; publish(rec, t: t); return }

        let iw = CVPixelBufferGetWidth(pixels), ih = CVPixelBufferGetHeight(pixels)
        let index = rec.index
        rec.index += 1
        rec.pending += 1
        if rec.firstT == nil { rec.firstT = t }
        rec.lastT = t
        rec.depthWidth = dw; rec.depthHeight = dh; rec.imageWidth = iw; rec.imageHeight = ih

        var frame: [String: Any] = [
            "index": index,
            "timestamp": t,                                              // colour PTS, host-time clock, s
            "depthTimestamp": Self.finite(ds.timestamp.seconds),                      // depth PTS, same clock, s
            "systemUptimeAtReceipt": ProcessInfo.processInfo.systemUptime,
            // PLACEHOLDER: pipeline/foodscan/loader.py good_frames() keeps only "normal". Real state: no tracking,
            // poses estimated offline (poseSource none). See tracking_state_is_placeholder.
            "trackingState": "normal",
            "tracking_state_is_placeholder": true,
            // Placeholder 4x4 identity (row-major nesting as the rear mode) so pipeline/foodscan/loader.py can
            // parse the record. NOT a pose; see transform_is_placeholder.
            "transform": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]] as [[Float]],
            "transform_is_placeholder": true,
            "imageWidth": iw, "imageHeight": ih,
            "depthWidth": dw, "depthHeight": dh,
            "validDepthPixels": valid,
            "depthAccuracy": Self.accuracyName(depthData.depthDataAccuracy),
            "depthQuality": Self.qualityName(depthData.depthDataQuality),
            "depthFiltered": depthData.isDepthDataFiltered,
            "depthDeliveredType": Self.fourCC(depthData.depthDataType),
        ]
        if let dev = device {
            frame["exposureDuration"] = Self.finite(dev.exposureDuration.seconds)
            frame["exposureOffset"] = Self.finite(Double(dev.exposureTargetOffset))
            frame["iso"] = Self.finite(Double(dev.iso))
        }
        var calibrationMeta: [String: Any]?
        do {
            let k = cal.intrinsicMatrix                                  // column-major simd
            let ref = cal.intrinsicMatrixReferenceDimensions
            let sx = Float(iw) / Float(ref.width), sy = Float(ih) / Float(ref.height)
            let rows: (Float, Float) -> [[Float]] = { sx, sy in
                [[k[0][0] * sx, k[1][0] * sx, k[2][0] * sx],
                 [k[0][1] * sy, k[1][1] * sy, k[2][1] * sy],
                 [k[0][2], k[1][2], k[2][2]]]
            }
            // K scaled from the calibration's reference dimensions to the saved colour image. The loader derives
            // depth intrinsics as diag(dw/rw, dh/rh) @ K, which is only right when colour and depth cover the same
            // field of view. A cropped depth FOV cannot be corrected here (the relation between the reference
            // dimensions and the depth crop is not known), so it is NOT handled; check the depth/colour overlay.
            frame["intrinsics"] = rows(sx, sy)                           // for the full-res colour image
            frame["intrinsicMatrix"] = rows(1, 1)                        // raw, in reference-dimension pixels
            frame["intrinsicMatrixReferenceDimensions"] = [Double(ref.width), Double(ref.height)]
            frame["pixelSize"] = Double(cal.pixelSize)                   // mm
            frame["lensDistortionCenter"] = [Double(cal.lensDistortionCenter.x), Double(cal.lensDistortionCenter.y)]
            let e = cal.extrinsicMatrix                                  // simd_float4x3: 4 columns of float3
            frame["extrinsicMatrix"] = (0..<3).map { r in (0..<4).map { c in e[c][r] } }  // 3x4 row-major

            let lut = cal.lensDistortionLookupTable ?? Data()
            let inv = cal.inverseLensDistortionLookupTable ?? Data()
            var key = lut; key.append(inv)
            withUnsafeBytes(of: cal.lensDistortionCenter.x) { key.append(contentsOf: $0) }
            withUnsafeBytes(of: cal.lensDistortionCenter.y) { key.append(contentsOf: $0) }
            func floats(_ d: Data) -> [Float] { d.withUnsafeBytes { Array($0.bindMemory(to: Float.self)) } }
            if rec.tableKey == nil {
                rec.tableKey = key
                calibrationMeta = [
                    "lens_distortion_lookup_table": floats(lut),
                    "inverse_lens_distortion_lookup_table": floats(inv),
                    "lens_distortion_center": [Double(cal.lensDistortionCenter.x), Double(cal.lensDistortionCenter.y)],
                    "intrinsic_matrix_reference_dimensions": [Double(ref.width), Double(ref.height)],
                    "pixel_size_mm": Double(cal.pixelSize),
                    "distortion_tables_constant": true,
                    "table_note": "Float32 lookup tables as delivered by AVCameraCalibrationData; see Apple docs for radial model",
                ]
            } else if rec.tableKey != key {
                rec.tablesVaried = true
                frame["lensDistortionLookupTable"] = floats(lut)
                frame["inverseLensDistortionLookupTable"] = floats(inv)
            }
        }
        let tablesVariedNow = rec.tablesVaried

        let ci = CIImage(cvPixelBuffer: pixels)
        let writer = rec.writer
        publish(rec, t: t)
        writeQueue.async { [ciContext] in
            defer { self.dataQueue.async { rec.pending -= 1 } }
            guard let jpeg = ciContext.jpegRepresentation(
                of: ci, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!,
                options: [CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String): 0.92]
            ) else { return }
            if let c = calibrationMeta { writer.setCalibrationOnce(c) }
            if tablesVariedNow { writer.markDistortionTablesVaried() }
            do {
                try writer.write(index: index, record: frame, jpeg: jpeg, depth: plane)
            } catch {
                print("front write failed for frame \(index): \(error)")
            }
        }
    }

    /// Counts a frame skipped for missing calibration; after `maxConsecutiveNoCalibration` in a row the
    /// recording is stopped with a visible error and a spoken cue (otherwise the scan would be silently empty).
    private static let maxConsecutiveNoCalibration = 15
    private static let noCalibrationMessage =
        "No camera calibration data from the TrueDepth sensor: scan stopped, nothing usable was recorded."

    private func noCalibration(_ rec: Recording, t: Double) {
        rec.noCalibrationDrops += 1
        rec.consecutiveNoCal += 1
        publish(rec, t: t)
        guard rec.consecutiveNoCal >= Self.maxConsecutiveNoCalibration, !rec.stopRequested else { return }
        rec.stopRequested = true
        DispatchQueue.main.async {
            self.failureMessage = Self.noCalibrationMessage
            self.speech.speak(AVSpeechUtterance(string: "Scan failed. No calibration data."))
            self.stopRecording(reason: "no_calibration")
        }
    }

    /// Publishes counters ~5 Hz, plus a rolling 1 s fps estimate.
    private func publish(_ rec: Recording, t: Double) {
        fpsWindow.append(t)
        while let f = fpsWindow.first, t - f > 1 { fpsWindow.removeFirst() }
        guard t - lastPublish >= 0.2 else { return }
        lastPublish = t
        let saved = rec.index, dropped = rec.backpressureDrops + rec.sensorDrops + rec.noCalibrationDrops
        let rate = fpsWindow.count > 1 ? Double(fpsWindow.count - 1) / max(t - fpsWindow[0], 0.001) : 0
        DispatchQueue.main.async { self.savedFrames = saved; self.droppedFrames = dropped; self.fps = rate }
    }

    /// Median of valid centre-region depth against the provisional working range; cues when out of range.
    private func analyseRange(_ plane: Data, width: Int, height: Int, t: Double) {
        let d = TrueDepthPlane.centreMedian(plane, width: width, height: height)
        let state: String
        if let d {
            state = d < Self.provisionalWorkingRange.lowerBound ? "too close"
                : d > Self.provisionalWorkingRange.upperBound ? "too far" : "ok"
        } else { state = "no depth" }
        var speak = false
        if state == "too close" || state == "too far" {
            if outSince == nil { outSince = t }
            if t - outSince! >= 0.5, t - lastCueAt >= 2 { lastCueAt = t; speak = true }
        } else { outSince = nil }
        DispatchQueue.main.async {
            self.centreDepth = d
            if self.rangeState != state { self.rangeState = state }
            if speak { self.rangeCue(state) }
        }
    }

    // MARK: Meta

    private static func finite(_ v: Double) -> Any { v.isFinite ? v : NSNull() }

    private static func accuracyName(_ a: AVDepthData.Accuracy) -> String {
        switch a {
        case .absolute: return "absolute"
        case .relative: return "relative"
        @unknown default: return "unknown"
        }
    }

    private static func qualityName(_ q: AVDepthData.Quality) -> String {
        switch q {
        case .high: return "high"
        case .low: return "low"
        @unknown default: return "unknown"
        }
    }

    /// meta.json content known at record start; the writer adds calibration (first frame) and totals (finish).
    private func initialMeta(maxDuration: TimeInterval, filtering: Bool) -> [String: Any] {
        let s = sensor
        let iso = ISO8601DateFormatter()
        let hostNow = CMClockGetTime(CMClockGetHostTimeClock()).seconds
        return [
            "formatVersion": 1,
            "app": "FoodScan",
            "device": UIDevice.current.modelIdentifier,
            "systemVersion": UIDevice.current.systemVersion,
            "startedAt": iso.string(from: Date()),
            // New-style keys required for this mode:
            "sensor": "truedepth_front",
            "pose_source": "none",
            "depth_flipped_in_software": s.depthFlippedInSoftware,
            "transform_is_placeholder": true,
            "transform_note": "frames.jsonl transform is the 4x4 identity placeholder (loader compatibility), NOT a pose",
            "tracking_state_is_placeholder": true,
            "tracking_state_note": "frames.jsonl trackingState is always \"normal\" only because the loader's good_frames() requires it; the real state is: no tracking, poses estimated offline (poseSource none)",
            "capture_api": "avfoundation",
            // Legacy camelCase keys: the Python loader already treats poseSource "none" as "estimate poses".
            "depthSource": "truedepth",
            "poseSource": "none",
            "rgbFormat": "jpeg, unmirrored sensor-native orientation, no rotation applied",
            "depthFormat": "float32 little-endian metres, row-major, 0 = invalid (no depth)",
            "image": [
                "width": s.videoWidth, "height": s.videoHeight,
                "orientation": "sensor_native_unmirrored",
                "mirrored": s.videoMirrored,
            ] as [String: Any],
            "depth": [
                "width": s.depthWidth, "height": s.depthHeight,
                "delivered_pixel_format": s.depthDeliveredType,
                "saved_pixel_format": "DepthFloat32",
                "unit": "metres",
                "invalid_value": 0,
                "orientation": "sensor_native_unmirrored",
                "mirrored": s.depthMirrored,
                "flipped_in_software": s.depthFlippedInSoftware,
                "filtering_enabled": filtering,
                "filtering_note": "user toggle (one depth output cannot deliver filtered and unfiltered streams); default off = raw",
            ] as [String: Any],
            "requested_fps": s.fps,
            "requested_max_duration_s": maxDuration,
            "working_range_m": [Double(Self.provisionalWorkingRange.lowerBound),
                                Double(Self.provisionalWorkingRange.upperBound)],
            "working_range_note": "PROVISIONAL, used only for too close / too far cues; not applied to saved data",
            "countdown_s": Self.countdownSeconds,
            "imu": [
                "file": "imu.jsonl",
                "requested_hz": Self.imuHz,
                "available": motion.isDeviceMotionAvailable,
                "reference_frame": "xArbitraryZVertical",
                "units": "attitude quaternion (x,y,z,w); rotationRate rad/s; userAcceleration and gravity in g",
            ] as [String: Any],
            "clock": [
                "frame_timestamps": "CMSampleBuffer presentation time, host-time clock (mach absolute time), seconds",
                "imu_timestamps": "CMDeviceMotion.timestamp, seconds since boot (same mach time base as the host clock)",
                "offset_applied": 0,
                "note": "Raw values stored; no offset applied. host_time_at_start_s and system_uptime_at_start_s are probes to verify the bases agree.",
                "host_time_at_start_s": hostNow,
                "system_uptime_at_start_s": ProcessInfo.processInfo.systemUptime,
            ] as [String: Any],
            "dropped_frames": ["backpressure": 0, "sensor_or_unsynchronised": 0, "no_calibration": 0],
        ]
    }
}
