import ARKit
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
    @State private var scanName = ""
    @State private var showScans = false
    @State private var showSettings = false
    @AppStorage("depthSource") private var depthSource = "lidar"

    @State private var recenter = 0

    var body: some View {
        HStack(spacing: 2) {
            cameraPane
            scanPane
        }
        .background(.black)
        .onAppear { recorder.start() }
        .onDisappear { recorder.pause() }
        .onChange(of: depthSource) { recorder.start() }
        .onChange(of: recorder.isRecording || recorder.isArming) { busy = $0 }
        .sheet(isPresented: $showScans) { ScanListView() }
        .sheet(isPresented: $showSettings) {
            SettingsView(depthSource: $depthSource, locked: recorder.isRecording || recorder.isArming)
                .presentationDetents([.medium, .large])
        }
        .alert(depthSource == "truedepth" ? "TrueDepth not available" : "LiDAR depth not available",
               isPresented: .constant(!recorder.depthSupported)) {
            Button("OK") {}
        } message: {
            Text(depthSource == "truedepth"
                 ? "This device has no TrueDepth (Face ID) camera. Choose LiDAR in Settings."
                 : "This device does not report ARKit scene depth. Use a LiDAR iPad Pro or iPhone Pro, or choose TrueDepth in Settings.")
        }
    }

    private var cameraPane: some View {
        ZStack {
            ARPreview(session: recorder.session)
            VStack {
                statusBar
                banner
                Spacer()
                controls
            }
            .padding()
        }
        .clipped()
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

/// Live camera preview backed by the shared ARSession.
struct ARPreview: UIViewRepresentable {
    let session: ARSession

    func makeUIView(context: Context) -> ARSCNView {
        let view = ARSCNView()
        view.session = session
        view.automaticallyUpdatesLighting = false
        view.debugOptions = [.showFeaturePoints]
        return view
    }

    func updateUIView(_ uiView: ARSCNView, context: Context) {}
}

struct SettingsView: View {
    @Environment(\.dismiss) private var dismiss
    @AppStorage(APIClient.defaultsKey) private var serverURL = ""
    @State private var health = ""
    @Binding var depthSource: String
    let locked: Bool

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
                    Picker("Depth source", selection: $depthSource) {
                        Text("LiDAR (rear)").tag("lidar")
                        Text("TrueDepth (front)").tag("truedepth")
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
                    }
                }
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
