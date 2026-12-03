import Foundation

/// Minimal vector type (no simd: this file compiles on Linux too).
struct CovVec3: Equatable {
    var x: Double, y: Double, z: Double
    init(_ x: Double, _ y: Double, _ z: Double) { self.x = x; self.y = y; self.z = z }
    static let zero = CovVec3(0, 0, 0)
    static func + (a: CovVec3, b: CovVec3) -> CovVec3 { CovVec3(a.x + b.x, a.y + b.y, a.z + b.z) }
    static func - (a: CovVec3, b: CovVec3) -> CovVec3 { CovVec3(a.x - b.x, a.y - b.y, a.z - b.z) }
    static func * (a: CovVec3, s: Double) -> CovVec3 { CovVec3(a.x * s, a.y * s, a.z * s) }
    func dot(_ b: CovVec3) -> Double { x * b.x + y * b.y + z * b.z }
    var length: Double { dot(self).squareRoot() }
    var normalized: CovVec3 { let l = length; return l > 0 ? self * (1 / l) : self }
    func cross(_ b: CovVec3) -> CovVec3 { CovVec3(y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x) }
}

/// Angle conventions, shared by the map, the guidance and the UI.
///
/// World frame = ARKit world with `worldAlignment = .gravity`: +Y up, camera looks along its -Z. Azimuth of a
/// horizontal vector (dx, dz) is atan2(dz, dx) in (-pi, pi]. Bin b of n covers
/// [-pi + b*2pi/n, -pi + (b+1)*2pi/n).
///
/// Handedness (derived and unit-tested against real camera matrices): a viewer standing at azimuth a and
/// facing the centre has his LEFT hand toward increasing azimuth, so a target azimuth t is on the viewer's left
/// when wrap(t - a) > 0.
enum CovAngle {
    static func wrap(_ a: Double) -> Double {
        var r = a.truncatingRemainder(dividingBy: 2 * Double.pi)
        if r > Double.pi { r -= 2 * Double.pi }
        if r <= -Double.pi { r += 2 * Double.pi }
        return r
    }

    static func azimuthBin(dx: Double, dz: Double, bins: Int) -> Int {
        let u = (atan2(dz, dx) + Double.pi) / (2 * Double.pi)
        return min(bins - 1, max(0, Int(u * Double(bins))))
    }

    /// Centre azimuth (rad) of bin b.
    static func binCentre(_ b: Int, bins: Int) -> Double {
        -Double.pi + (Double(b) + 0.5) * 2 * Double.pi / Double(bins)
    }

    /// Circular distance between bins.
    static func binDistance(_ a: Int, _ b: Int, bins: Int) -> Int {
        let d = abs(a - b) % bins
        return min(d, bins - d)
    }
}

/// Voxel key: three 21-bit offset integer coordinates of the world grid (|coordinate| < 4 km at 4 mm).
enum CovKey {
    static let offset = 1 << 20

    @inline(__always) static func pack(_ ix: Int, _ iy: Int, _ iz: Int) -> UInt64 {
        (UInt64(ix + offset) << 42) | (UInt64(iy + offset) << 21) | UInt64(iz + offset)
    }

    @inline(__always) static func unpack(_ k: UInt64) -> (Int, Int, Int) {
        let m: UInt64 = 0x1FFFFF
        return (Int((k >> 42) & m) - offset, Int((k >> 21) & m) - offset, Int(k & m) - offset)
    }

    static func inRange(_ i: Int) -> Bool { i > -offset && i < offset - 1 }
}

/// View-direction bits. Bit index = band * azimuthBins + azimuthBin; band 0 is the LOW band, so the low-band
/// bits are the lowest `azimuthBins` bits.
enum CovBits {
    /// Band (0 low, 1 mid, 2 high) from the sine of the camera elevation seen from the point.
    @inline(__always) static func band(sinElevation s: Double, sinLow: Double, sinHigh: Double) -> Int {
        s < sinLow ? 0 : (s < sinHigh ? 1 : 2)
    }

    /// Low-band bits whose view azimuth is within `tol` bins of `sector`.
    static func alignedLowMask(sector: Int, bins: Int, tol: Int) -> UInt32 {
        var m: UInt32 = 0
        for a in 0..<bins where CovAngle.binDistance(a, sector, bins: bins) <= tol { m |= 1 << UInt32(a) }
        return m
    }

    static func bandMask(_ band: Int, bins: Int) -> UInt32 {
        ((UInt32(1) << UInt32(bins)) - 1) << UInt32(band * bins)
    }
}
