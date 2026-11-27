import Charts
import SwiftUI

struct DashboardView: View {
    @State private var days: [DayTotals] = []
    @State private var today: [Meal] = []
    @State private var error: String?
    @State private var loaded = false

    private var todayRow: DayTotals? { days.last }
    private var empty: Bool { days.allSatisfy { ($0.meals ?? 0) == 0 } && today.isEmpty }

    var body: some View {
        NavigationStack {
            List {
                if let error { Text(error).foregroundStyle(.red) }
                if loaded && empty && error == nil {
                    ContentUnavailableView("No data yet", systemImage: "chart.bar",
                                           description: Text("Upload a scan to see your calories here."))
                } else if loaded {
                    Section("Calories, last 7 days") {
                        Chart(days, id: \.date) { d in
                            BarMark(x: .value("Day", shortDay(d.date)), y: .value("kcal", d.kcal ?? 0))
                        }
                        .frame(height: 180)
                    }
                    Section("Today's macros (g)") {
                        Chart(macros, id: \.0) { m in
                            BarMark(x: .value("Macro", m.0), y: .value("g", m.1)).foregroundStyle(by: .value("Macro", m.0))
                        }
                        .chartLegend(.hidden)
                        .frame(height: 140)
                    }
                    Section("Today's meals") {
                        if today.isEmpty { Text("None yet today").foregroundStyle(.secondary) }
                        ForEach(today) { m in
                            NavigationLink { MealView(mealId: m.id) } label: { MealRow(meal: m) }
                        }
                    }
                }
            }
            .navigationTitle("Dashboard")
            .refreshable { await load() }
            .task { await load() }
        }
    }

    private var macros: [(String, Double)] {
        [("Protein", todayRow?.protein_g ?? 0), ("Carb", todayRow?.carb_g ?? 0), ("Fat", todayRow?.fat_g ?? 0)]
    }

    private func shortDay(_ iso: String) -> String { String(iso.suffix(5)) }   // "MM-dd"

    private func load() async {
        do {
            async let d = APIClient.dashboard(days: 7)
            async let m = APIClient.meals()
            days = DayFill.fill(try await d)
            today = DayFill.todays(try await m)
            error = nil
        } catch is CancellationError {
        } catch { self.error = error.localizedDescription }
        loaded = true
    }
}
