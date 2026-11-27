import Foundation

/// Mirrors result.json schema v1 (pipeline/foodscan/main.py). Everything numeric may be null.
struct Totals: Codable {
    var kcal: Double?
    var protein_g: Double?
    var carb_g: Double?
    var fat_g: Double?
    var mass_g: Double?
}

struct MealItem: Codable, Identifiable {
    var id: Int
    var name: String
    var name_source: String?
    var mass_g: Double?
    var kcal: Double?
    var protein_g: Double?
    var carb_g: Double?
    var fat_g: Double?
    var mask_color: String?    // "#rrggbb"
    var warnings: [String]?
    var mass_confidence: Double?
}

struct MealResult: Codable {
    var capture_mode: String?
    var warnings: [String]?
    var items: [MealItem]?
    var totals: Totals?
}

/// One meal as returned by GET /meals and GET /meals/{id} (`result` only on the latter).
struct Meal: Codable, Identifiable {
    var id: String
    var created: String?
    var stage: String
    var error: String?
    var job_id: String?
    var totals: Totals?
    var thumb_url: String?
    var result: MealResult?
    var isTerminal: Bool { stage == "done" || stage == "failed" }
}

/// One row of GET /dashboard (per day; date is yyyy-MM-dd).
struct DayTotals: Codable {
    var date: String
    var kcal: Double?
    var protein_g: Double?
    var carb_g: Double?
    var fat_g: Double?
    var meals: Int?
}

struct Health: Codable { var ok: Bool; var bouchet: Bool; var detail: String? }

struct APIError: LocalizedError {
    let message: String
    var errorDescription: String? { message }
}

/// Server address lives in @AppStorage("serverURL") (IP:port). Reused by the Log/Dashboard tabs.
enum APIClient {
    static let defaultsKey = "serverURL"

    static func baseURL() throws -> URL {
        var s = (UserDefaults.standard.string(forKey: defaultsKey) ?? "").trimmingCharacters(in: .whitespaces)
        if s.isEmpty { throw APIError(message: "Set the server address in Settings first.") }
        if !s.contains("://") { s = "http://" + s }
        guard let u = URL(string: s) else { throw APIError(message: "Bad server address: \(s)") }
        return u
    }

    static func url(_ path: String) throws -> URL {
        guard let u = URL(string: path, relativeTo: try baseURL())?.absoluteURL else {
            throw APIError(message: "Bad path \(path)")
        }
        return u
    }

    private static func send(_ method: String, _ path: String, body: Data? = nil,
                             timeout: TimeInterval = 15) async throws -> Data {
        var req = URLRequest(url: try url(path), timeoutInterval: timeout)
        req.httpMethod = method
        if let body {
            req.httpBody = body
            req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        }
        let (data, resp) = try await URLSession.shared.data(for: req)
        try check(data, resp)
        return data
    }

    private static func check(_ data: Data, _ resp: URLResponse) throws {
        guard let http = resp as? HTTPURLResponse, !(200..<300).contains(http.statusCode) else { return }
        // FastAPI errors look like {"detail": "..."}
        let detail = (try? JSONSerialization.jsonObject(with: data) as? [String: Any])?["detail"] as? String
        throw APIError(message: detail ?? "Server returned HTTP \(http.statusCode).")
    }

    private static func get<T: Decodable>(_ path: String) async throws -> T {
        try JSONDecoder().decode(T.self, from: try await send("GET", path))
    }

    static func health() async throws -> Health { try await get("/health") }
    static func meal(_ id: String) async throws -> Meal { try await get("/meals/\(id)") }
    static func dashboard(days: Int = 7) async throws -> [DayTotals] { try await get("/dashboard?days=\(days)") }
    static func meals() async throws -> [Meal] { try await get("/meals") }
    static func delete(_ id: String) async throws { _ = try await send("DELETE", "/meals/\(id)") }
    static func retry(_ id: String) async throws { _ = try await send("POST", "/meals/\(id)/retry") }

    static func patch(_ id: String, renames: [Int: String] = [:], deletes: [Int] = []) async throws {
        let body = try JSONSerialization.data(withJSONObject: [
            "renames": Dictionary(uniqueKeysWithValues: renames.map { (String($0.key), $0.value) }),
            "deletes": deletes,
        ])
        // recompute runs on the laptop CPU; allow a little longer
        _ = try await send("PATCH", "/meals/\(id)/items", body: body, timeout: 60)
    }

    static func imageURL(_ id: String, _ name: String) throws -> URL { try url("/meals/\(id)/\(name)") }

    /// PUT the zip as the raw body; `progress` is called with 0...1 on an arbitrary queue.
    static func upload(zip: URL, progress: @escaping @Sendable (Double) -> Void) async throws -> String {
        var req = URLRequest(url: try url("/meals"), timeoutInterval: 600)
        req.httpMethod = "PUT"
        req.setValue("application/zip", forHTTPHeaderField: "Content-Type")
        let (data, resp) = try await URLSession.shared.upload(for: req, fromFile: zip,
                                                              delegate: ProgressDelegate(progress))
        try check(data, resp)
        guard let id = (try? JSONSerialization.jsonObject(with: data) as? [String: Any])?["meal_id"] as? String else {
            throw APIError(message: "Server reply had no meal_id.")
        }
        return id
    }
}

private final class ProgressDelegate: NSObject, URLSessionTaskDelegate {
    let cb: @Sendable (Double) -> Void
    init(_ cb: @escaping @Sendable (Double) -> Void) { self.cb = cb }
    func urlSession(_ session: URLSession, task: URLSessionTask, didSendBodyData bytesSent: Int64,
                    totalBytesSent: Int64, totalBytesExpectedToSend: Int64) {
        if totalBytesExpectedToSend > 0 { cb(Double(totalBytesSent) / Double(totalBytesExpectedToSend)) }
    }
}
