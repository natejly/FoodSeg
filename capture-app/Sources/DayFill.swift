import Foundation

/// Foundation-only helpers for the Log/Dashboard tabs (compiled standalone by the verification driver).
enum DayFill {
    static func dayString(_ d: Date, calendar: Calendar = .current) -> String {
        let c = calendar.dateComponents([.year, .month, .day], from: d)
        return String(format: "%04d-%02d-%02d", c.year!, c.month!, c.day!)
    }

    /// Exactly `days` rows ending at `today`, oldest first; days the server omitted become zero rows.
    static func fill(_ rows: [DayTotals], days: Int = 7, today: Date = Date(),
                     calendar: Calendar = .current) -> [DayTotals] {
        let byDate = Dictionary(rows.map { ($0.date, $0) }, uniquingKeysWith: { a, _ in a })
        return (0..<days).reversed().map { back in
            let d = dayString(calendar.date(byAdding: .day, value: -back, to: today)!, calendar: calendar)
            return byDate[d] ?? DayTotals(date: d, kcal: 0, protein_g: 0, carb_g: 0, fat_g: 0, meals: 0)
        }
    }

    /// Server `created` is naive local ISO text ("2026-11-26T12:03:41"); tolerate a zone suffix too.
    static func parseCreated(_ s: String?) -> Date? {
        guard let s else { return nil }
        let f = ISO8601DateFormatter()
        if let d = f.date(from: s) { return d }
        let l = DateFormatter()
        l.locale = Locale(identifier: "en_US_POSIX")
        l.dateFormat = "yyyy-MM-dd'T'HH:mm:ss"
        return l.date(from: String(s.prefix(19)))
    }

    /// Meals whose `created` falls on `today` (local), newest first.
    static func todays(_ meals: [Meal], today: Date = Date(), calendar: Calendar = .current) -> [Meal] {
        let t = dayString(today, calendar: calendar)
        return meals.filter { parseCreated($0.created).map { dayString($0, calendar: calendar) == t } ?? false }
            .sorted { ($0.created ?? "") > ($1.created ?? "") }
    }
}
