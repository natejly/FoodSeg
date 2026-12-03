import Foundation
@testable import CoverageCore

/// Deterministic RNG (SplitMix64) so every run of the tests sees the same noise.
struct SplitMix: RandomNumberGenerator {
    var state: UInt64
    init(_ seed: UInt64) { state = seed }
    mutating func next() -> UInt64 {
        state &+= 0x9E37_79B9_7F4A_7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return z ^ (z >> 31)
    }
    mutating func uniform() -> Double { Double(next() >> 11) / Double(1 << 53) }
    mutating func gauss() -> Double {
        let u1 = max(uniform(), 1e-12), u2 = uniform()
        return (-2 * log(u1)).squareRoot() * cos(2 * Double.pi * u2)
    }
}

// MARK: Shapes (ray casting, world frame +Y up)

protocol Shape { func hit(_ o: CovVec3, _ d: CovVec3) -> (t: Double, n: CovVec3)? }

struct PlaneShape: Shape {
    var y: Double
    func hit(_ o: CovVec3, _ d: CovVec3) -> (t: Double, n: CovVec3)? {
        guard abs(d.y) > 1e-9 else { return nil }
        let t = (y - o.y) / d.y
        return t > 1e-4 ? (t, CovVec3(0, d.y < 0 ? 1 : -1, 0)) : nil
    }
}

/// Sphere, optionally clipped below a height (a dome sitting on something).
struct SphereShape: Shape {
    var c: CovVec3, r: Double
    var clipBelowY: Double? = nil
    func hit(_ o: CovVec3, _ d: CovVec3) -> (t: Double, n: CovVec3)? {
        let oc = o - c
        let a = d.dot(d), b = 2 * oc.dot(d), cc = oc.dot(oc) - r * r
        let disc = b * b - 4 * a * cc
        guard disc >= 0 else { return nil }
        let sq = disc.squareRoot()
        for t in [(-b - sq) / (2 * a), (-b + sq) / (2 * a)] where t > 1e-4 {
            let p = o + d * t
            if let cl = clipBelowY, p.y < cl { continue }
            return (t, (p - c).normalized)
        }
        return nil
    }
}

/// Vertical cylinder (a plate): side wall and top cap.
struct CylinderShape: Shape {
    var cx: Double, cz: Double, r: Double, y0: Double, y1: Double
    func hit(_ o: CovVec3, _ d: CovVec3) -> (t: Double, n: CovVec3)? {
        var best: (t: Double, n: CovVec3)?
        func consider(_ t: Double, _ n: CovVec3) { if t > 1e-4, best == nil || t < best!.t { best = (t, n) } }
        // top cap
        if abs(d.y) > 1e-9 {
            let t = (y1 - o.y) / d.y
            let p = o + d * t
            if (p.x - cx) * (p.x - cx) + (p.z - cz) * (p.z - cz) <= r * r { consider(t, CovVec3(0, d.y < 0 ? 1 : -1, 0)) }
        }
        // side
        let ox = o.x - cx, oz = o.z - cz
        let a = d.x * d.x + d.z * d.z, b = 2 * (ox * d.x + oz * d.z), c = ox * ox + oz * oz - r * r
        if a > 1e-12 {
            let disc = b * b - 4 * a * c
            if disc >= 0 {
                let sq = disc.squareRoot()
                for t in [(-b - sq) / (2 * a), (-b + sq) / (2 * a)] where t > 1e-4 {
                    let p = o + d * t
                    if p.y >= y0 && p.y <= y1 { consider(t, CovVec3(p.x - cx, 0, p.z - cz).normalized) }
                }
            }
        }
        return best
    }
}

struct BoxShape: Shape {
    var lo: CovVec3, hi: CovVec3
    func hit(_ o: CovVec3, _ d: CovVec3) -> (t: Double, n: CovVec3)? {
        var t0 = -Double.infinity, t1 = Double.infinity
        var nEnter = CovVec3.zero
        let os = [o.x, o.y, o.z], ds = [d.x, d.y, d.z], los = [lo.x, lo.y, lo.z], his = [hi.x, hi.y, hi.z]
        for axis in 0..<3 {
            if abs(ds[axis]) < 1e-12 {
                if os[axis] < los[axis] || os[axis] > his[axis] { return nil }
                continue
            }
            var ta = (los[axis] - os[axis]) / ds[axis], tb = (his[axis] - os[axis]) / ds[axis]
            var sign = -1.0
            if ta > tb { swap(&ta, &tb); sign = 1.0 }
            if ta > t0 {
                t0 = ta
                var n = [0.0, 0.0, 0.0]; n[axis] = sign
                nEnter = CovVec3(n[0], n[1], n[2])
            }
            t1 = min(t1, tb)
            if t0 > t1 { return nil }
        }
        return t0 > 1e-4 ? (t0, nEnter) : nil
    }
}

struct Scene {
    var shapes: [Shape]
    func cast(_ o: CovVec3, _ d: CovVec3) -> (t: Double, n: CovVec3)? {
        var best: (t: Double, n: CovVec3)?
        for s in shapes { if let h = s.hit(o, d), best == nil || h.t < best!.t { best = h } }
        return best
    }
}

// MARK: Camera, noise, orbits

/// Sensor model. The confidence-vs-incidence curve is anchored on the iphone_v2 profile of docs/LOW_RING.md (low-confidence
/// probability 2 % at 40 deg incidence, 8 % at 70 deg; extended linearly to 20 % at 88 deg), NOT on a hard grazing cutoff.
/// Flying pixels are modelled where LiDAR produces them, at depth discontinuities (a bridging depth between the two sides of an
/// edge), plus a very small rate of uniform random outliers.
struct NoiseModel {
    var sigma = 0.0015           // m, Gaussian depth error (iphone_v2 median axial smooth error is 1.8 mm)
    var dropout = 0.015          // invalid pixels
    var edgeFlying = 0.25        // probability that a depth-edge pixel (neighbour differs by > 2 cm) is a bridging flying pixel
    var uniformOutliers = 0.0002 // random depth in 0.2...0.7 m
    var outlierFlagged = 0.8     // share of the flying / outlier pixels the sensor marks low confidence (ARKit marks most)
    var incidenceConfidence = true
    static let none = NoiseModel(sigma: 0, dropout: 0, edgeFlying: 0, uniformOutliers: 0, outlierFlagged: 0, incidenceConfidence: false)

    /// P(low confidence) at an incidence angle (degrees).
    static func pLow(incidenceDeg inc: Double) -> Double {
        if inc <= 45 { return 0.02 }
        if inc <= 70 { return 0.02 + 0.06 * (inc - 45) / 25 }
        return 0.08 + 0.12 * min(1, (inc - 70) / 18)
    }
}

struct CamPose { var eye: CovVec3; var target: CovVec3 }

enum Synth {
    static let width = 256, height = 192, imageW = 1920, imageH = 1440
    static let fxImage = 1500.0

    static func lookAt(_ eye: CovVec3, _ target: CovVec3) -> [Double] {
        let z = (eye - target).normalized
        let x = CovVec3(0, 1, 0).cross(z).normalized
        let y = z.cross(x)
        return [x.x, y.x, z.x, eye.x,
                x.y, y.y, z.y, eye.y,
                x.z, y.z, z.z, eye.z,
                0, 0, 0, 1]
    }

    /// Renders a depth + confidence frame of `scene` in the same convention the app feeds (planar depth, ARKit camera).
    static func render(_ scene: Scene, pose: CamPose, noise: NoiseModel, rng: inout SplitMix, timestamp: Double,
                       trackingNormal: Bool = true) -> CoverageFrame {
        let m = lookAt(pose.eye, pose.target)
        let c0 = CovVec3(m[0], m[4], m[8]), c1 = CovVec3(m[1], m[5], m[9]), c2 = CovVec3(m[2], m[6], m[10])
        let s = Double(width) / Double(imageW)
        let fx = fxImage * s, cx = Double(imageW) / 2 * s, cy = Double(imageH) / 2 * s
        let n = width * height
        var clean = [Double](repeating: 0, count: n)
        var incidence = [Double](repeating: 0, count: n)
        for v in 0..<height {
            let yn = -(Double(v) - cy) / fx
            for u in 0..<width {
                let xn = (Double(u) - cx) / fx
                let d = c0 * xn + c1 * yn - c2
                guard let h = scene.cast(pose.eye, d) else { continue }
                clean[v * width + u] = h.t
                if noise.incidenceConfidence {
                    incidence[v * width + u] = acos(min(1, abs(h.n.dot(d.normalized)))) * 180 / Double.pi
                }
            }
        }
        var depth = [Float](repeating: 0, count: n)
        var conf = [UInt8](repeating: 2, count: n)
        for v in 0..<height {
            for u in 0..<width {
                let i = v * width + u
                guard clean[i] > 0 else { continue }
                if noise.dropout > 0, rng.uniform() < noise.dropout { continue }
                var z = clean[i]
                var flying = false
                if noise.uniformOutliers > 0, rng.uniform() < noise.uniformOutliers {
                    z = 0.2 + 0.5 * rng.uniform(); flying = true
                } else if noise.edgeFlying > 0 {
                    // neighbour across the largest depth jump
                    var other = 0.0
                    for (du, dv) in [(1, 0), (-1, 0), (0, 1), (0, -1)] {
                        let uu = u + du, vv = v + dv
                        guard uu >= 0, uu < width, vv >= 0, vv < height else { continue }
                        let zn = clean[vv * width + uu]
                        if zn > 0, abs(zn - clean[i]) > 0.02, abs(zn - clean[i]) > abs(other - clean[i]) || other == 0 { other = zn }
                    }
                    if other > 0, rng.uniform() < noise.edgeFlying { z = clean[i] + (other - clean[i]) * rng.uniform(); flying = true }
                }
                if flying {
                    if rng.uniform() < noise.outlierFlagged { conf[i] = rng.uniform() < 0.5 ? 0 : 1 }
                } else {
                    if noise.sigma > 0 { z += noise.sigma * rng.gauss() }
                    if noise.incidenceConfidence, rng.uniform() < NoiseModel.pLow(incidenceDeg: incidence[i]) {
                        conf[i] = rng.uniform() < 0.5 ? 0 : 1
                    }
                }
                guard z > 0.05 else { continue }
                depth[i] = Float(z)
            }
        }
        return CoverageFrame(timestamp: timestamp, width: width, height: height, depth: depth, confidence: conf,
                             fx: fx, fy: fx, cx: cx, cy: cy, cameraToWorld: m, trackingNormal: trackingNormal)
    }

    /// Camera at azimuth a (rad), elevation e (deg) above `target`, distance `dist`.
    static func eye(azimuth a: Double, elevationDeg e: Double, dist: Double, target: CovVec3) -> CovVec3 {
        let er = e * Double.pi / 180
        return target + CovVec3(dist * cos(er) * cos(a), dist * sin(er), dist * cos(er) * sin(a))
    }

    /// Full or partial rings at the given elevations. Hand-held jitter: distance +-4 %, target +-5 mm, elevation +-1.5 deg.
    static func orbit(elevations: [Double], azStepDeg: Double = 4, azRangeDeg: ClosedRange<Double> = 0...360,
                      dist: Double = 0.35, target: CovVec3, rng: inout SplitMix) -> [CamPose] {
        var out: [CamPose] = []
        for (k, e) in elevations.enumerated() {
            var a = azRangeDeg.lowerBound + Double(k) * azStepDeg / 2   // stagger rings
            while a < azRangeDeg.upperBound {
                let jitterT = CovVec3(0.005 * rng.gauss(), 0.005 * rng.gauss(), 0.005 * rng.gauss())
                let el = e + 1.5 * rng.gauss()
                let d = dist * (1 + 0.04 * rng.gauss())
                out.append(CamPose(eye: eye(azimuth: a * Double.pi / 180, elevationDeg: el, dist: d, target: target),
                                   target: target + jitterT))
                a += azStepDeg
            }
        }
        return out
    }

    // MARK: Scenes

    /// Table y = 0 with a 45 mm sphere (a bun) resting on it: it has a real undercut below its equator.
    static func sphereScene(extra: [Shape] = []) -> (Scene, centre: CovVec3, radius: Double) {
        let c = CovVec3(0, 0.045, 0)
        return (Scene(shapes: [PlaneShape(y: 0), SphereShape(c: c, r: 0.045)] + extra), c, 0.045)
    }

    /// Table, 24 cm plate (18 mm thick) with a sphere (bun) and a box (cutlet) on it, off-centre.
    static func plateScene() -> Scene {
        Scene(shapes: [
            PlaneShape(y: 0),
            CylinderShape(cx: 0, cz: 0, r: 0.12, y0: 0, y1: 0.018),
            SphereShape(c: CovVec3(-0.035, 0.018 + 0.035, 0.01), r: 0.035),
            BoxShape(lo: CovVec3(0.01, 0.018, -0.05), hi: CovVec3(0.07, 0.018 + 0.022, 0.03)),
        ])
    }

    /// Fraction of GT surface points of a sphere (outside the contact zone) that have an observed voxel (count >= 2)
    /// within one voxel. `lower` restricts to the lower hemisphere (the undercut), else the whole surface.
    static func sphereSeenFraction(engine: CoverageEngine, centre c: CovVec3, radius r: Double, lower: Bool,
                                   minHeightAboveBase: Double = 0.006, base: Double = 0) -> Double {
        let n = 4000
        var seen = 0, total = 0
        let vs = engine.config.voxelSize
        let golden = Double.pi * (3 - 5.0.squareRoot())
        for i in 0..<n {
            let y = 1 - 2 * (Double(i) + 0.5) / Double(n)
            let rad = (1 - y * y).squareRoot()
            let th = golden * Double(i)
            let p = c + CovVec3(rad * cos(th), y, rad * sin(th)) * r
            if lower && y >= 0 { continue }
            if p.y < base + minHeightAboveBase { continue }
            total += 1
            let ix = Int((p.x / vs).rounded(.down)), iy = Int((p.y / vs).rounded(.down)), iz = Int((p.z / vs).rounded(.down))
            var found = false
            outer: for dx in -1...1 { for dy in -1...1 { for dz in -1...1 {
                if let e = engine.table.find(CovKey.pack(ix + dx, iy + dy, iz + dz)), engine.table.counts[e] >= 2 {
                    found = true; break outer
                }
            } } }
            if found { seen += 1 }
        }
        return total > 0 ? Double(seen) / Double(total) : 0
    }

    static func feed(_ engine: CoverageEngine, scene: Scene, poses: [CamPose], noise: NoiseModel, rng: inout SplitMix,
                     t0: Double = 0, dt: Double = 1.0 / 15) {
        for (i, p) in poses.enumerated() {
            engine.process(render(scene, pose: p, noise: noise, rng: &rng, timestamp: t0 + Double(i) * dt))
        }
    }
}
