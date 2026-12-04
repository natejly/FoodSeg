import SwiftUI

/// SwiftUI pieces of the coverage guide. Not compiled yet: see docs/COVERAGE_UI.md.

/// Ring of 8 sector segments (red = the food of that side has only been seen from steep angles, green = seen from the low band,
/// grey = no food there) with the "surface covered" percentage in the middle (never the word "complete": the app does not
/// know that the scan is complete, see docs/BAYES_FUSION.md). The ring is drawn like a top view with the user at the
/// bottom: the segment at the bottom is the side of the plate facing the camera, and it turns as the user walks around.
struct CoverageRing: View {
    let sectors: [CoverageSectorState]
    let cameraAzimuth: Double
    let percent: Int
    let complete: Bool

    private func screenDegrees(_ s: Int) -> Double {
        // 90 deg = bottom of the ring (SwiftUI angles run clockwise from 3 o'clock). A target azimuth to the user's left
        // (relative angle > 0, see CovAngle) is drawn on the left of the ring.
        let rel = CovAngle.wrap(CovAngle.binCentre(s, bins: sectors.count) - cameraAzimuth) * 180 / Double.pi
        return 90 + rel
    }

    private func color(_ st: CoverageSectorState) -> Color {
        if !st.occupied { return Color.gray.opacity(0.35) }
        return st.lowSeen ? Color.green : Color.red
    }

    var body: some View {
        ZStack {
            Circle().stroke(Color.black.opacity(0.45), lineWidth: 16)
            ForEach(0..<sectors.count, id: \.self) { s in
                let span = 1.0 / Double(sectors.count)
                Circle()
                    .trim(from: 0.004, to: span - 0.004)
                    .stroke(color(sectors[s]), style: StrokeStyle(lineWidth: 12, lineCap: .butt))
                    .rotationEffect(.degrees(screenDegrees(s) - 180.0 * span))
            }
            VStack(spacing: 0) {
                if complete {
                    Image(systemName: "checkmark.circle.fill").font(.title2).foregroundStyle(.green)
                }
                Text("\(percent)%").font(.title3.bold().monospacedDigit()).foregroundStyle(.white)
                Text(CoverageGuidanceBuilder.coveredCaption).font(.system(size: 9)).foregroundStyle(.white.opacity(0.85))
            }
        }
        .frame(width: 104, height: 104)
        .padding(6)
        .background(.black.opacity(0.35), in: Circle())
    }
}

/// On-screen coverage guide: ring + percentage, one guidance line, re-centre button, cap warning, "surface covered" border.
/// Nothing is drawn in a free scan (`guideVisible` is false).
struct CoverageHUD: View {
    @ObservedObject var coverage: CoverageController

    var body: some View {
        if coverage.guideVisible {
            ZStack {
                if coverage.isComplete {
                    RoundedRectangle(cornerRadius: 12).stroke(Color.green, lineWidth: 6)
                        .ignoresSafeArea().allowsHitTesting(false)
                }
                HStack {
                    Spacer()
                    VStack(spacing: 8) {
                        CoverageRing(sectors: coverage.sectors, cameraAzimuth: coverage.cameraAzimuth,
                                     percent: coverage.completionPercent, complete: coverage.isComplete)
                        Text(coverage.guidanceText)
                            .font(.callout.bold()).multilineTextAlignment(.center)
                            .padding(8)
                            .background(.black.opacity(0.6), in: RoundedRectangle(cornerRadius: 8))
                            .foregroundStyle(coverage.isComplete ? Color.green
                                             : (coverage.guidanceText == "Hold steady" ? Color.orange : Color.white))
                            .frame(maxWidth: 170)
                        if coverage.capHit {
                            Text("Map full: new surface is no longer added")
                                .font(.caption2).foregroundStyle(.orange).frame(maxWidth: 170)
                        }
                        Button { coverage.requestRecentre() } label: {
                            Label("Re-centre", systemImage: "scope").font(.caption)
                                .padding(6)
                                .background(.black.opacity(0.5), in: RoundedRectangle(cornerRadius: 8))
                                .foregroundStyle(.white)
                        }
                    }
                    .padding(.trailing, 8)
                }
            }
        }
    }
}

/// Label under the stop button while a scan runs: the "surface covered" percentage of a guided scan, or a neutral
/// "free scan" tag (no number) so the mode cannot be forgotten.
struct CoverageStopBadge: View {
    @ObservedObject var coverage: CoverageController

    var body: some View {
        if coverage.guideVisible {
            Text("\(coverage.completionPercent)% covered")
                .font(.caption.bold().monospacedDigit())
                .padding(.horizontal, 8).padding(.vertical, 2)
                .background(coverage.isComplete ? Color.green : Color.black.opacity(0.6), in: Capsule())
                .foregroundStyle(.white)
        } else if coverage.freeScanActive {
            Text("free scan")
                .font(.caption.bold())
                .padding(.horizontal, 8).padding(.vertical, 2)
                .background(Color.black.opacity(0.6), in: Capsule())
                .foregroundStyle(.white)
        }
    }
}

/// Scan-screen switch (rear LiDAR mode): Guided (default) / Free scan (guide hidden, same recording, the choice is written to
/// meta.json as "guideMode") / Off (no coverage code at all). Latched when the recording starts.
struct CoverageModeRow: View {
    @AppStorage(CoverageGuideMode.storageKey) private var modeRaw = CoverageGuideMode.guided.rawValue

    var body: some View {
        Picker("Scan mode", selection: $modeRaw) {
            ForEach(CoverageGuideMode.allCases, id: \.rawValue) { m in
                Text(m.title).tag(m.rawValue)
            }
        }
        .pickerStyle(.segmented)
        .padding(4)
        .background(.black.opacity(0.5), in: RoundedRectangle(cornerRadius: 8))
    }
}

/// Settings rows: the same mode switch plus the optional voxel dump.
struct CoverageSettingsSection: View {
    @AppStorage(CoverageGuideMode.storageKey) private var modeRaw = CoverageGuideMode.guided.rawValue
    @AppStorage(CoverageController.dumpKey) private var dump = false

    var body: some View {
        Section {
            Picker("Scan mode", selection: $modeRaw) {
                ForEach(CoverageGuideMode.allCases, id: \.rawValue) { m in
                    Text(m.title).tag(m.rawValue)
                }
            }
            Toggle("Save voxel map with the scan (up to 7 MB)", isOn: $dump)
        } header: {
            Text("Coverage guide (rear LiDAR)")
        } footer: {
            Text("Guided shows how much of the surface has been covered, red to green, and where to move. Free scan hides the guide; nothing else changes. Off runs no coverage code. The mode is written into meta.json as \"guideMode\"; guided and free scans also get a \"coverage\" summary, the voxel map is a separate file.")
        }
    }
}
