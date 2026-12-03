import Foundation

/// Score -> colour. Hue runs linearly from red (score 0) through yellow (0.5) to green (1), full saturation and value.
enum CovColor {
    /// RGB components in 0...1.
    static func rgb(score: Double) -> (r: Float, g: Float, b: Float) {
        let s = score.isFinite ? min(1, max(0, score)) : 0
        // hue 0...120 degrees: red -> yellow -> green. r falls over the second half, g rises over the first.
        let r = s <= 0.5 ? 1.0 : 2 * (1 - s)
        let g = s <= 0.5 ? 2 * s : 1.0
        return (Float(r), Float(g), 0)
    }

    /// 0xRRGGBB, for the SwiftUI ring and the logs.
    static func hex(score: Double) -> UInt32 {
        let c = rgb(score: score)
        return (UInt32((c.r * 255).rounded()) << 16) | (UInt32((c.g * 255).rounded()) << 8) | UInt32((c.b * 255).rounded())
    }
}
