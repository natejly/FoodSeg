import ARKit
import AVFoundation
import SceneKit
import SwiftUI

/// Root: Scan / Log / Dashboard. The tab bar is hidden while a scan is arming or recording so the
/// full-screen AR capture view keeps all its space.
struct ContentView: View {
    @State private var recording = false

    var body: some View {
        TabView {
            ScanView(busy: $recording)
                .toolbar(recording ? .hidden : .visible, for: .tabBar)
                .tabItem { Label("Scan", systemImage: "camera.viewfinder") }
            LogView()
                .tabItem { Label("Log", systemImage: "list.bullet") }
            DashboardView()
                .tabItem { Label("Dashboard", systemImage: "chart.bar") }
        }
    }
}

struct ScanView: View {
    @Binding var busy: Bool
    @StateObject private var recorder = ScanRecorder()
    @StateObject private var frontRecorder = FrontScanRecorder()
    /// "rear" (ARKit + LiDAR) | "front" (AVFoundation + TrueDepth)
    @AppStorage("captureMode") private var mode = "rear"
    @State private var scanName = ""
    @State private var showScans = false
    @State private var showSettings = false
    @AppStorage("depthSource") private var depthSource = "lidar"

    @State private var recenter = 0

    private var frontSelected: Bool { mode == "front" && FrontScanRecorder.isAvailable }
    private var anyBusy: Bool { recorder.isRecording || recorder.isArming || frontRecorder.isBusy }

    /// Starts the sensor for the selected mode and releases the other camera.
    private func activate() {
        if frontSelected {
            // ARKit's pause() is synchronous; start the front session (queued on its own serial queue) after it.
            recorder.pause()
            frontRecorder.start()
        } else {
            if mode == "front" { mode = "rear" }   // saved choice but no TrueDepth on this device
            // Start ARKit only once the front session has fully stopped, so they never contend for the camera.
            frontRecorder.stopSession {
                if !frontSelected { recorder.start() }   // mode may have changed again meanwhile
            }
        }
    }

    var body: some View {
        Group {
            if frontSelected {
                frontLayout
            } else {
                HStack(spacing: 2) {
                    cameraPane
                    scanPane
                }
            }
        }
        .background(.black)
        .onAppear { activate() }
        .onDisappear { recorder.pause(); frontRecorder.stopSession() }
        .onChange(of: mode) { activate() }
        .onChange(of: depthSource) { if !frontSelected { recorder.start() } }
        .onChange(of: anyBusy) { busy = $0 }
        .sheet(isPresented: $showScans) { ScanListView() }
        .sheet(isPresented: $showSettings) {
            SettingsView(depthSource: $depthSource, locked: recorder.isRecording || recorder.isArming)
                .presentationDetents([.medium, .large])
        }
        .alert(depthSource == "truedepth" ? "TrueDepth not available" : "LiDAR depth not available",
               isPresented: .constant(!recorder.depthSupported && !frontSelected)) {
            Button("OK") {}
        } message: {
            Text(depthSource == "truedepth"
                 ? "This device has no TrueDepth (Face ID) camera. Choose LiDAR in Settings."
                 : "This device does not report ARKit scene depth. Use a LiDAR iPad Pro or iPhone Pro, or choose TrueDepth in Settings.")
        }
    }

    private var cameraPane: some View {
        ZStack {
            ARPreview(session: recorder.session, coverage: recorder.coverage)
            CoverageHUD(coverage: recorder.coverage)
            VStack {
                modePicker
                statusBar
                banner
                Spacer()
                controls
            }
            .padding()
        }
        .clipped()
    }

    /// Rear LiDAR / Front TrueDepth switch. Disabled while busy; front is disabled with a reason when unsupported.
    private var modePicker: some View {
        let frontOK = FrontScanRecorder.isAvailable
        return VStack(spacing: 4) {
            HStack(spacing: 0) {
                modeButton("Rear LiDAR", tag: "rear", enabled: true)
                modeButton("Front TrueDepth", tag: "front", enabled: frontOK)
            }
            .background(.black.opacity(0.5), in: RoundedRectangle(cornerRadius: 8))
            if !frontOK {
                Text("Front TrueDepth unavailable: this device has no TrueDepth (Face ID) camera.")
                    .font(.caption2).foregroundStyle(.orange)
            }
        }
        .disabled(anyBusy)
        .opacity(anyBusy ? 0.5 : 1)
    }

    private func modeButton(_ title: String, tag: String, enabled: Bool) -> some View {
        Button { mode = tag } label: {
            Text(title).font(.callout.bold())
                .frame(maxWidth: .infinity).padding(8)
                .background(mode == tag ? Color.accentColor : .clear, in: RoundedRectangle(cornerRadius: 8))
                .foregroundStyle(enabled ? .white : .gray)
        }
        .disabled(!enabled)
    }

    // MARK: Front (TrueDepth, AVFoundation) layout

    private var frontLayout: some View {
        ZStack {
            FrontCameraPreview(session: frontRecorder.session).ignoresSafeArea()
            VStack {
                modePicker
                frontStatus
                if let f = frontRecorder.failureMessage { bannerText(f, .red) }
                Spacer()
                frontControls
            }
            .padding()
            if frontRecorder.countdown > 0 {
                Text("\(frontRecorder.countdown)")
                    .font(.system(size: 220, weight: .heavy, design: .rounded))
                    .foregroundStyle(.white).shadow(radius: 8)
            }
            if frontRecorder.isBusy {
                // Full-screen tap target: the screen faces away from the user while scanning.
                ZStack(alignment: .bottom) {
                    Color.black.opacity(0.01)
                    Text(frontRecorder.countdown > 0 ? "TAP ANYWHERE TO CANCEL" : "TAP ANYWHERE TO STOP")
                        .font(.title2.bold()).padding(12)
                        .background(.black.opacity(0.6), in: RoundedRectangle(cornerRadius: 10))
                        .foregroundStyle(.white).padding(.bottom, 24)
                }
                .ignoresSafeArea()
                .contentShape(Rectangle())
                .onTapGesture { frontRecorder.stopOrCancel() }
            }
        }
        .clipped()
    }

    private var frontStatus: some View {
        let state = frontRecorder.rangeState
        let color: Color = state == "ok" ? .green : state == "no depth" ? .yellow : .red
        let range = FrontScanRecorder.provisionalWorkingRange
        return VStack(alignment: .leading, spacing: 4) {
            HStack {
                Circle().fill(color).frame(width: 12, height: 12)
                Text(frontRecorder.centreDepth.map { String(format: "%.0f cm  %@", $0 * 100, state) } ?? state)
                    .font(.caption.monospaced())
                Text(String(format: "(range %.0f-%.0f cm, provisional)", range.lowerBound * 100, range.upperBound * 100))
                    .font(.caption2.monospaced()).foregroundStyle(.white.opacity(0.6))
                Spacer()
                if frontRecorder.isRecording {
                    Text(String(format: "● %d frames  %.0f fps  %.0f s", frontRecorder.savedFrames,
                                frontRecorder.fps, frontRecorder.elapsed))
                        .foregroundStyle(.red).font(.caption.monospaced())
                    if frontRecorder.droppedFrames > 0 {
                        Text("dropped \(frontRecorder.droppedFrames)")
                            .font(.caption2.monospaced()).foregroundStyle(.orange)
                    }
                }
            }
            if !frontRecorder.sensorSummary.isEmpty {
                Text(frontRecorder.sensorSummary).font(.caption2.monospaced()).foregroundStyle(.white.opacity(0.6))
            }
        }
        .padding(8)
        .background(.black.opacity(0.5), in: RoundedRectangle(cornerRadius: 8))
        .foregroundStyle(.white)
    }

    private var frontControls: some View {
        VStack(spacing: 12) {
            if !frontRecorder.isBusy {
                TextField("meal name, e.g. chicken_rice_01", text: $scanName)
                    .textFieldStyle(.roundedBorder)
                    .autocorrectionDisabled()
                    .textInputAutocapitalization(.never)
                HStack(spacing: 24) {
                    Button { showScans = true } label: {
                        Image(systemName: "folder").font(.title2).frame(width: 56, height: 56)
                            .background(.black.opacity(0.5), in: Circle()).foregroundStyle(.white)
                    }
                    Button { frontRecorder.startRecording(name: scanName) } label: {
                        ZStack {
                            Circle().stroke(.white, lineWidth: 4).frame(width: 80, height: 80)
                            Circle().fill(.red).frame(width: 64, height: 64)
                        }
                    }
                    .disabled(!frontRecorder.isRunning)
                    Button { showSettings = true } label: {
                        Image(systemName: "gearshape").font(.title2).frame(width: 56, height: 56)
                            .background(.black.opacity(0.5), in: Circle()).foregroundStyle(.white)
                    }
                }
            }
        }
    }

    /// Live point cloud of what has been saved so far in this scan.
    private var scanPane: some View {
        ZStack(alignment: .top) {
            CloudView(geometry: recorder.previewGeometry, recenter: recenter)
            if recorder.previewGeometry == nil {
                Text(recorder.isRecording ? "Building scan…" : "Press record — the scan builds up here")
                    .font(.callout)
                    .foregroundStyle(.white.opacity(0.6))
                    .frame(maxHeight: .infinity)
            }
            HStack {
                Text("\(recorder.previewPoints.formatted()) points")
                    .font(.caption.monospaced())
                Spacer()
                Button { recenter += 1 } label: { Image(systemName: "scope") }
            }
            .padding(8)
            .background(.black.opacity(0.5), in: RoundedRectangle(cornerRadius: 8))
            .foregroundStyle(.white)
            .padding()
        }
        .clipped()
    }

    private var statusBar: some View {
        HStack {
            Label(recorder.trackingState, systemImage: trackingIcon)
                .font(.caption.monospaced())
            Spacer()
            if recorder.isRecording {
                Text("● \(recorder.savedFrames) frames")
                    .foregroundStyle(.red)
                    .font(.caption.monospaced())
                if recorder.droppedFrames > 0 {
                    Text("dropped \(recorder.droppedFrames)")
                        .font(.caption2.monospaced())
                        .foregroundStyle(.orange)
                }
            }
        }
        .padding(8)
        .background(.black.opacity(0.5), in: RoundedRectangle(cornerRadius: 8))
        .foregroundStyle(.white)
    }

    /// Readiness / failure / motion feedback under the status bar.
    private var banner: some View {
        VStack(spacing: 6) {
            if let f = recorder.failureMessage {
                bannerText(f, .red)
            } else if !recorder.isRecording, let g = recorder.gateMessage {
                bannerText(recorder.isArming ? g : "Not ready: \(g)", recorder.isArming ? .yellow : .orange)
            }
            if recorder.isRecording {
                let lin = recorder.linearSpeed * 100, ang = recorder.angularSpeed
                // Good scans: median 5-6.5, p90 8-10 cm/s; rotation drives blur so its limits are tighter.
                let level = max(lin > 25 ? 2 : lin > 15 ? 1 : 0, ang > 60 ? 2 : ang > 30 ? 1 : 0)
                let color: Color = [Color.green, .yellow, .red][level]
                HStack {
                    Circle().fill(color).frame(width: 12, height: 12)
                    Text(String(format: "%.0f cm/s  %.0f °/s", lin, ang)).font(.caption.monospaced())
                    if level > 0 { Text("Slow down").font(.caption.bold()).foregroundStyle(color) }
                }
                .padding(8)
                .background(.black.opacity(0.5), in: RoundedRectangle(cornerRadius: 8))
                .foregroundStyle(.white)
            }
            if recorder.lightWarning && (recorder.isRecording || recorder.isArming) {
                bannerText("Low light — motion blur likely", .orange)
            }
        }
    }

    private func bannerText(_ t: String, _ c: Color) -> some View {
        Text(t).font(.callout.bold()).padding(8)
            .background(.black.opacity(0.6), in: RoundedRectangle(cornerRadius: 8))
            .foregroundStyle(c)
    }

    private var trackingIcon: String {
        recorder.trackingState == "normal" ? "checkmark.circle" : "exclamationmark.triangle"
    }

    private var controls: some View {
        VStack(spacing: 12) {
            if !recorder.isRecording {
                TextField("meal name, e.g. chicken_rice_01", text: $scanName)
                    .textFieldStyle(.roundedBorder)
                    .autocorrectionDisabled()
                    .textInputAutocapitalization(.never)
            } else if let name = recorder.currentScanName {
                Text(name).font(.caption.monospaced()).foregroundStyle(.white)
            }
            if !recorder.isRecording && depthSource == "lidar" {
                CoverageModeRow().disabled(recorder.isArming)
            }

            HStack(spacing: 24) {
                Button {
                    showScans = true
                } label: {
                    Image(systemName: "folder")
                        .font(.title2)
                        .frame(width: 56, height: 56)
                        .background(.black.opacity(0.5), in: Circle())
                        .foregroundStyle(.white)
                }
                .disabled(recorder.isRecording || recorder.isArming)

                Button {
                    if recorder.isRecording {
                        recorder.stopRecording()
                    } else if recorder.isArming {
                        recorder.cancelArming()
                    } else {
                        recorder.startRecording(name: scanName)
                    }
                } label: {
                    ZStack {
                        Circle().stroke(.white, lineWidth: 4).frame(width: 80, height: 80)
                        if recorder.isRecording || recorder.isArming {
                            RoundedRectangle(cornerRadius: 6).fill(.red).frame(width: 34, height: 34)
                        } else {
                            Circle().fill(.red).frame(width: 64, height: 64)
                        }
                    }
                }
                .disabled(recorder.trackingState != "normal" && !recorder.isRecording && !recorder.isArming)
                .overlay(alignment: .bottom) { CoverageStopBadge(coverage: recorder.coverage).offset(y: 24) }

                Button {
                    showSettings = true
                } label: {
                    Image(systemName: "gearshape")
                        .font(.title2)
                        .frame(width: 56, height: 56)
                        .background(.black.opacity(0.5), in: Circle())
                        .foregroundStyle(.white)
                }
                .disabled(recorder.isRecording || recorder.isArming)
            }
        }
    }
}

/// Live preview of the front AVCaptureSession. The preview is mirrored (front-camera default) while the
/// saved frames are not; that is intentional (see docs/TRUEDEPTH_CAPTURE.md).
struct FrontCameraPreview: UIViewRepresentable {
    let session: AVCaptureSession

    final class PreviewView: UIView {
        override class var layerClass: AnyClass { AVCaptureVideoPreviewLayer.self }
        var previewLayer: AVCaptureVideoPreviewLayer { layer as! AVCaptureVideoPreviewLayer }

        override func layoutSubviews() {
            super.layoutSubviews()
            // The app is landscape-only; match the preview to the interface orientation.
            guard let conn = previewLayer.connection, conn.isVideoOrientationSupported,
                  let io = window?.windowScene?.interfaceOrientation else { return }
            switch io {
            case .landscapeLeft: conn.videoOrientation = .landscapeLeft
            case .landscapeRight: conn.videoOrientation = .landscapeRight
            default: break
            }
        }
    }

    func makeUIView(context: Context) -> PreviewView {
        let v = PreviewView()
        v.previewLayer.session = session
        v.previewLayer.videoGravity = .resizeAspectFill
        return v
    }

    func updateUIView(_ uiView: PreviewView, context: Context) {}
}

/// Live camera preview backed by the shared ARSession.
struct ARPreview: UIViewRepresentable {
    let session: ARSession
    /// Coverage heatmap overlay: a point-cloud node in ARKit world coordinates (the ARSCNView scene shares the session's world).
    @ObservedObject var coverage: CoverageController

    final class Coordinator { let overlay = SCNNode() }
    func makeCoordinator() -> Coordinator { Coordinator() }

    func makeUIView(context: Context) -> ARSCNView {
        let view = ARSCNView()
        view.session = session
        view.automaticallyUpdatesLighting = false
        view.debugOptions = [.showFeaturePoints]
        // `ARSCNView.scene` is declared optional on some SDKs and non-optional on others; `??` compiles either way.
        let scene: SCNScene = view.scene ?? SCNScene()
        view.scene = scene
        scene.rootNode.addChildNode(context.coordinator.overlay)
        return view
    }

    func updateUIView(_ uiView: ARSCNView, context: Context) {
        context.coordinator.overlay.geometry = coverage.overlayGeometry
    }
}

struct SettingsView: View {
    @Environment(\.dismiss) private var dismiss
    @AppStorage(APIClient.defaultsKey) private var serverURL = ""
    @State private var health = ""
    @Binding var depthSource: String
    let locked: Bool
    @AppStorage(FrontScanRecorder.filterKey) private var frontFilter = false
    @AppStorage(FrontScanRecorder.maxDurationKey) private var frontDuration = FrontScanRecorder.defaultMaxDuration

    var body: some View {
        NavigationStack {
            Form {
                Section("Server") {
                    TextField("192.168.1.20:8765", text: $serverURL)
                        .keyboardType(.URL).autocorrectionDisabled().textInputAutocapitalization(.never)
                    Button("Test connection") {
                        health = "Testing…"
                        Task {
                            do {
                                let h = try await APIClient.health()
                                health = "Server OK. Bouchet: \(h.bouchet ? "connected" : "NOT connected") \(h.detail ?? "")"
                            } catch { health = "Failed: \(error.localizedDescription)" }
                        }
                    }
                    if !health.isEmpty { Text(health).font(.caption) }
                }
                Section {
                    Picker("Rear-mode depth source", selection: $depthSource) {
                        Text("LiDAR (rear)").tag("lidar")
                        Text("TrueDepth (front, ARKit face tracking, legacy)").tag("truedepth")
                    }
                    .pickerStyle(.inline)
                    .disabled(locked)
                } footer: {
                    VStack(alignment: .leading, spacing: 4) {
                        if !ARWorldTrackingConfiguration.supportsFrameSemantics(.sceneDepth) {
                            Text("LiDAR is not supported on this device.")
                        }
                        if !ARFaceTrackingConfiguration.isSupported {
                            Text("TrueDepth is not supported on this device.")
                        }
                        Text("TrueDepth has no world tracking: poses are recomputed from depth on the PC. Range about 15-50 cm.")
                        Text("This picker applies to the rear (ARKit) mode. The Front TrueDepth mode on the Scan screen uses AVFoundation and has its own options below.")
                    }
                }
                Section {
                    Toggle("Filter TrueDepth depth", isOn: $frontFilter).disabled(locked)
                    Stepper("Auto-stop after \(Int(frontDuration)) s", value: $frontDuration, in: 5...300, step: 5)
                        .disabled(locked)
                } header: {
                    Text("Front TrueDepth mode")
                } footer: {
                    Text("Filtering off (default) records raw depth with holes as 0. Filtering on records Apple's smoothed, hole-filled depth. Stored in meta.json.")
                }
                CoverageSettingsSection()
            }
            .navigationTitle("Settings")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } }
            }
        }
    }
}

struct ScanListView: View {
    @Environment(\.dismiss) private var dismiss
    @State private var scans: [ScanSummary] = []

    var body: some View {
        NavigationStack {
            List {
                if scans.isEmpty {
                    Text("No scans yet. Scans are also visible in the Files app under On My iPad > FoodScan > scans.")
                        .foregroundStyle(.secondary)
                }
                ForEach(scans) { scan in
                    NavigationLink {
                        ScanDetailView(scan: scan)
                    } label: {
                        VStack(alignment: .leading) {
                            Text(scan.name).font(.body.monospaced())
                            Text("\(scan.frameCount) frames · \(String(format: "%.0f", scan.sizeMB)) MB")
                                .font(.caption).foregroundStyle(.secondary)
                        }
                    }
                }
                .onDelete { idx in
                    idx.map { scans[$0] }.forEach(ScanStore.delete)
                    scans = ScanStore.listScans()
                }
            }
            .navigationTitle("Scans")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Done") { dismiss() }
                }
            }
            .onAppear { scans = ScanStore.listScans() }
        }
    }
}

/// Orbitable point cloud of a saved scan, with raw (.zip) and point cloud (.ply) export.
struct ScanDetailView: View {
    let scan: ScanSummary
    @State private var cloud: PointCloud?
    @State private var geometry: SCNGeometry?
    @State private var shareURL: URL?
    @State private var exporting = false
    @State private var recenter = 0
    @State private var uploadProgress: Double?
    @State private var uploadError: String?
    @State private var mealId: String?

    var body: some View {
        ZStack(alignment: .bottom) {
            CloudView(geometry: geometry, recenter: recenter)
            if let cloud {
                VStack(spacing: 8) {
                    if let p = uploadProgress {
                        ProgressView(value: p) { Text("Uploading \(Int(p * 100))%") }
                            .tint(.white).foregroundStyle(.white).frame(maxWidth: 300)
                    } else {
                        Button("Upload & analyze") { upload() }.buttonStyle(.borderedProminent)
                    }
                    if let uploadError { Text(uploadError).font(.caption).foregroundStyle(.red) }
                    Text("\(cloud.count.formatted()) points · \(scan.frameCount) frames")
                        .font(.caption.monospaced())
                    if ScanStore.sensor(of: scan) == "truedepth_front" {
                        Text("Front TrueDepth scan: no poses on device (placeholder identity transforms, estimated offline), so there is no point cloud preview.")
                            .font(.caption).foregroundStyle(.orange).multilineTextAlignment(.center)
                    }
                }
                .padding(8)
                .background(.black.opacity(0.5), in: RoundedRectangle(cornerRadius: 8))
                .foregroundStyle(.white)
                .padding()
            } else {
                ProgressView("Building point cloud…")
                    .tint(.white).foregroundStyle(.white)
                    .frame(maxHeight: .infinity)
            }
        }
        .background(.black)
        .navigationTitle(scan.name)
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItemGroup(placement: .primaryAction) {
                Button { recenter += 1 } label: { Image(systemName: "scope") }
                Menu {
                    Button("Raw scan (.zip)") { exportZip() }
                    Button("Point cloud (.ply)") { exportPLY() }.disabled(cloud == nil)
                } label: {
                    Image(systemName: "square.and.arrow.up")
                }
                .disabled(exporting)
            }
        }
        .navigationDestination(item: $mealId) { MealView(mealId: $0) }
        .sheet(item: $shareURL) { url in
            ShareSheet(items: [url])
        }
        .onAppear {
            guard cloud == nil else { return }
            DispatchQueue.global(qos: .userInitiated).async {
                let c = PointCloud.load(scanDirectory: scan.url)
                let g = c.geometry()
                DispatchQueue.main.async { cloud = c; geometry = g }
            }
        }
    }

    private func upload() {
        uploadError = nil
        uploadProgress = 0
        ScanStore.zip(scan) { url in
            guard let url else {
                DispatchQueue.main.async { uploadProgress = nil; uploadError = "Could not zip the scan." }
                return
            }
            Task { @MainActor in
                do {
                    mealId = try await APIClient.upload(zip: url) { p in
                        Task { @MainActor in uploadProgress = p }
                    }
                } catch { uploadError = error.localizedDescription }
                uploadProgress = nil
                try? FileManager.default.removeItem(at: url)
            }
        }
    }

    private func exportZip() {
        exporting = true
        ScanStore.zip(scan) { url in
            DispatchQueue.main.async {
                exporting = false
                shareURL = url
            }
        }
    }

    private func exportPLY() {
        guard let cloud else { return }
        exporting = true
        DispatchQueue.global(qos: .userInitiated).async {
            let url = FileManager.default.temporaryDirectory.appendingPathComponent("\(scan.name).ply")
            let ok = (try? cloud.plyData().write(to: url)) != nil
            DispatchQueue.main.async {
                exporting = false
                shareURL = ok ? url : nil
            }
        }
    }
}

extension URL: Identifiable {
    public var id: String { absoluteString }
}

struct ShareSheet: UIViewControllerRepresentable {
    let items: [Any]
    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: items, applicationActivities: nil)
    }
    func updateUIViewController(_ vc: UIActivityViewController, context: Context) {}
}
