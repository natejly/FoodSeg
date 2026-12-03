import Foundation

/// Sparse voxel map: open-addressing hash from a packed voxel key to a dense entry (key, direction mask, count).
///
/// Memory is bounded: at most `maxVoxels` entries (13 bytes each) plus a slot table of 2 x maxVoxels rounded up to a
/// power of two (4 bytes per slot). When full, `observe` still updates existing voxels but refuses new ones and
/// latches `capHit`. Not thread-safe: touch it from one queue only.
final class VoxelTable {
    private(set) var keys: [UInt64] = []
    private(set) var masks: [UInt32] = []
    private(set) var counts: [UInt8] = []
    private var slots: [Int32]
    private let shift: UInt64
    let maxVoxels: Int
    /// True once an insertion was refused because the map was full.
    private(set) var capHit = false
    /// Number of observations (not distinct voxels) refused for lack of space.
    private(set) var refusedObservations = 0

    init(maxVoxels: Int) {
        self.maxVoxels = maxVoxels
        var capacity = 1024, bits = 10
        while capacity < maxVoxels * 2 { capacity <<= 1; bits += 1 }
        slots = [Int32](repeating: -1, count: capacity)
        shift = UInt64(64 - bits)
        keys.reserveCapacity(min(maxVoxels, 1 << 15))
        masks.reserveCapacity(min(maxVoxels, 1 << 15))
        counts.reserveCapacity(min(maxVoxels, 1 << 15))
    }

    var count: Int { keys.count }

    @inline(__always) private func home(_ key: UInt64) -> Int {
        Int((key &* 0x9E37_79B9_7F4A_7C15) >> shift)
    }

    /// Adds one observation of `key` seen with direction bit `bit`. Returns false if the voxel is new and the map is full.
    @discardableResult
    func observe(key: UInt64, bit: UInt32) -> Bool {
        let wrapMask = slots.count - 1
        var s = home(key)
        while true {
            let e = Int(slots[s])
            if e < 0 {
                if keys.count >= maxVoxels { capHit = true; refusedObservations += 1; return false }
                slots[s] = Int32(keys.count)
                keys.append(key); masks.append(bit); counts.append(1)
                return true
            }
            if keys[e] == key {
                masks[e] |= bit
                if counts[e] < 255 { counts[e] += 1 }
                return true
            }
            s = (s + 1) & wrapMask
        }
    }

    /// Inserts a voxel with known contents (restore from a dump). Returns false if full or already present.
    @discardableResult
    func insertRaw(key: UInt64, mask: UInt32, count: UInt8) -> Bool {
        if find(key) != nil { return false }
        guard observe(key: key, bit: mask) else { return false }
        let e = keys.count - 1
        masks[e] = mask
        counts[e] = count
        return true
    }

    func find(_ key: UInt64) -> Int? {
        let wrapMask = slots.count - 1
        var s = home(key)
        while true {
            let e = Int(slots[s])
            if e < 0 { return nil }
            if keys[e] == key { return e }
            s = (s + 1) & wrapMask
        }
    }

    /// Rebuilds the map keeping only the entries for which `keep` returns true (used when the ROI moves).
    func rebuild(keeping keep: (UInt64) -> Bool) {
        let k = keys, m = masks, c = counts
        keys.removeAll(keepingCapacity: true); masks.removeAll(keepingCapacity: true); counts.removeAll(keepingCapacity: true)
        for i in 0..<slots.count { slots[i] = -1 }
        for i in 0..<k.count where keep(k[i]) { insertRaw(key: k[i], mask: m[i], count: c[i]) }
    }

    func removeAll() {
        keys.removeAll(keepingCapacity: true); masks.removeAll(keepingCapacity: true); counts.removeAll(keepingCapacity: true)
        for i in 0..<slots.count { slots[i] = -1 }
        capHit = false
        refusedObservations = 0
    }
}
