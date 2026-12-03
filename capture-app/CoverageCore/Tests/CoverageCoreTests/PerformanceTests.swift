import XCTest
@testable import CoverageCore

/// Cost of the core logic on THIS machine (a loaded x86 Linux server core), not a phone measurement.
/// Budget (stated, see docs/COVERAGE_UI.md): process() <= 10 ms median per recorded frame (15 fps = 66 ms between frames, so
/// <= 15 % of one core); analysis (4 Hz in the app) <= 100 ms at a typical 35k-voxel map and <= 600 ms at the 400k cap, where the app
/// spaces analyses out to 4x their duration. The asserts only run in release builds.
final class PerformanceTests: XCTestCase {
    func ms(_ f: () -> Void) -> Double {
        let t0 = DispatchTime.now().uptimeNanoseconds
        f()
        return Double(DispatchTime.now().uptimeNanoseconds - t0) / 1e6
    }
    func stats(_ v: [Double]) -> (median: Double, mean: Double, p95: Double, max: Double) {
        let s = v.sorted()
        return (s[s.count / 2], v.reduce(0, +) / Double(v.count), s[Int(Double(s.count - 1) * 0.95)], s.last!)
    }

    func testPerFrameAndAnalysisCost() {
        let (scene, _, _) = Synth.sphereScene()
        var rng = SplitMix(1), r = SplitMix(2)
        let poses = Synth.orbit(elevations: [58, 66, 75, 14, 20, 26], azStepDeg: 4, target: CovVec3(0, 0.03, 0), rng: &r)
        var frames: [CoverageFrame] = []
        for (i, p) in poses.enumerated() { frames.append(Synth.render(scene, pose: p, noise: NoiseModel(), rng: &rng, timestamp: Double(i) / 15)) }
        let e = CoverageEngine()
        var perFrame: [Double] = []
        var samples = 0
        for f in frames { perFrame.append(ms { samples += e.process(f).samples }) }
        let s = stats(perFrame)
        print(String(format: "[covtest] process(): %d frames of 256x192, pixel step 2 (%d samples/frame avg): median %.2f ms, mean %.2f, p95 %.2f, max %.2f",
                     frames.count, samples / frames.count, s.median, s.mean, s.p95, s.max))
        // second pass over the same frames: map already full of these voxels (no inserts, only hits)
        var again: [Double] = []
        for f in frames.prefix(150) { again.append(ms { e.process(f) }) }
        let s2 = stats(again)
        print(String(format: "[covtest] process() on a mature map (%d voxels): median %.2f ms, mean %.2f, p95 %.2f, max %.2f", e.table.count, s2.median, s2.mean, s2.p95, s2.max))

        var an: [Double] = [], anOv: [Double] = []
        for _ in 0..<10 { an.append(ms { _ = e.analyze() }) }
        for _ in 0..<10 { anOv.append(ms { _ = e.analyze(wantOverlay: true) }) }
        let sa = stats(an), so = stats(anOv)
        print(String(format: "[covtest] analyze() at %d voxels: median %.1f ms (max %.1f); with overlay: median %.1f ms (max %.1f)", e.table.count, sa.median, sa.max, so.median, so.max))

        // Worst case: a full 400k map (random voxels filling the ROI cylinder, plus a dense table layer).
        let big = CoverageEngine()
        big.process(frames[0])
        let c = big.centre!, vs = big.config.voxelSize
        var g = SplitMix(77)
        let ty = 0.0
        var n = 0
        while big.table.count < 400_000 && n < 3_000_000 {
            n += 1
            let ang = 2 * Double.pi * g.uniform(), rad = 0.2 * g.uniform().squareRoot()
            let isTable = g.uniform() < 0.3
            let y = isTable ? ty + 0.004 * g.uniform() : ty + 0.01 + 0.24 * g.uniform()
            let k = CovKey.pack(Int(((c.x + rad * cos(ang)) / vs).rounded(.down)), Int((y / vs).rounded(.down)), Int(((c.z + rad * sin(ang)) / vs).rounded(.down)))
            for _ in 0..<(isTable ? 30 : 1 + Int(g.next() % 14)) { big.table.observe(key: k, bit: UInt32(1) << UInt32(g.next() % 24)) }
        }
        var bigT: [Double] = [], bigO: [Double] = []
        for _ in 0..<5 { bigT.append(ms { _ = big.analyze() }) }
        for _ in 0..<5 { bigO.append(ms { _ = big.analyze(wantOverlay: true) }) }
        let sb = stats(bigT), sbo = stats(bigO)
        print(String(format: "[covtest] analyze() at the cap (%d voxels): median %.0f ms; with overlay (60k drawn): median %.0f ms", big.table.count, sb.median, sbo.median))

        // Summary + dump of the big map.
        var dumpData = Data()
        let tDump = ms { dumpData = CoverageDump.encode(engine: big) }
        print(String(format: "[covtest] voxel dump of %d voxels: %.1f MB in %.0f ms", big.table.count, Double(dumpData.count) / 1e6, tDump))

        XCTAssertEqual(big.table.count, 400_000)
        #if !DEBUG
        XCTAssertLessThanOrEqual(s.median, 10, "process() budget")
        XCTAssertLessThanOrEqual(s2.median, 10)
        XCTAssertLessThanOrEqual(sa.median, 100, "analysis budget at a typical map")
        XCTAssertLessThanOrEqual(so.median, 100)
        XCTAssertLessThanOrEqual(sbo.median, 600, "analysis budget at the cap")
        #endif
    }
}
