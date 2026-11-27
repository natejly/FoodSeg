import SwiftUI

/// One meal row: thumbnail, time, kcal ("—" if null) and stage. Shared by Log and Dashboard.
struct MealRow: View {
    let meal: Meal
    var body: some View {
        HStack(spacing: 12) {
            AsyncImage(url: try? APIClient.imageURL(meal.id, "thumb.jpg")) { img in
                img.resizable().scaledToFill()
            } placeholder: {
                Color.secondary.opacity(0.2)
            }
            .frame(width: 56, height: 56)
            .clipShape(RoundedRectangle(cornerRadius: 8))
            VStack(alignment: .leading, spacing: 2) {
                Text(DayFill.parseCreated(meal.created)?.formatted(date: .abbreviated, time: .shortened) ?? "—")
                Text(meal.stage).font(.caption).foregroundStyle(meal.stage == "failed" ? .red : .secondary)
            }
            Spacer()
            Text(meal.totals?.kcal.map { "\(Int($0.rounded())) kcal" } ?? "—").monospacedDigit()
        }
    }
}

struct LogView: View {
    @State private var meals: [Meal] = []
    @State private var error: String?
    @State private var loaded = false

    var body: some View {
        NavigationStack {
            List {
                if let error { Text(error).foregroundStyle(.red) }
                ForEach(meals) { m in
                    NavigationLink { MealView(mealId: m.id) } label: { MealRow(meal: m) }
                }
                .onDelete { idx in
                    let ids = idx.map { meals[$0].id }
                    meals.remove(atOffsets: idx)
                    Task {
                        do { for id in ids { try await APIClient.delete(id) } }
                        catch { self.error = error.localizedDescription }
                        await load()
                    }
                }
            }
            .overlay {
                if loaded && meals.isEmpty && error == nil {
                    ContentUnavailableView("No meals yet", systemImage: "fork.knife",
                                           description: Text("Scan a plate and upload it."))
                }
            }
            .navigationTitle("Log")
            .refreshable { await load() }
            .task { await load() }
        }
    }

    private func load() async {
        do {
            meals = try await APIClient.meals().sorted { ($0.created ?? "") > ($1.created ?? "") }
            error = nil
        } catch is CancellationError {
        } catch { self.error = error.localizedDescription }
        loaded = true
    }
}
