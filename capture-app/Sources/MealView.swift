import SwiftUI

private func fmt(_ v: Double?, _ digits: Int = 0) -> String {
    v.map { String(format: "%.\(digits)f", $0) } ?? "—"   // null is "—", never 0
}

struct MealView: View {
    let mealId: String
    @State private var meal: Meal?
    @State private var error: String?
    @State private var renaming: MealItem?
    @State private var newName = ""
    @State private var busy = false
    @State private var pollKey = 0

    var body: some View {
        List {
            if let meal {
                statusSection(meal)
                if meal.stage == "done", let r = meal.result { resultSections(meal, r) }
            } else if let error {
                Text(error).foregroundStyle(.red)
            } else {
                ProgressView()
            }
        }
        .navigationTitle("Meal")
        .navigationBarTitleDisplayMode(.inline)
        // .task is cancelled when the view disappears, which stops the 5 s polling.
        .task(id: pollKey) { await poll() }
        .alert("Rename item", isPresented: Binding(get: { renaming != nil }, set: { if !$0 { renaming = nil } })) {
            TextField("Name", text: $newName)
            Button("Save") { if let it = renaming { edit(renames: [it.id: newName]) } }
            Button("Cancel", role: .cancel) {}
        }
        .disabled(busy)
    }

    private func poll() async {
        while !Task.isCancelled {
            do {
                meal = try await APIClient.meal(mealId)
                error = nil
                if meal?.isTerminal == true { return }
            } catch is CancellationError { return } catch {
                self.error = error.localizedDescription   // keep polling; the laptop may be briefly unreachable
            }
            try? await Task.sleep(for: .seconds(5))
        }
    }

    private func edit(renames: [Int: String] = [:], deletes: [Int] = []) {
        busy = true
        Task {
            do { try await APIClient.patch(mealId, renames: renames, deletes: deletes) }
            catch { self.error = error.localizedDescription }
            if let m = try? await APIClient.meal(mealId) { meal = m }
            busy = false
        }
    }

    @ViewBuilder private func statusSection(_ m: Meal) -> some View {
        if m.stage == "failed" {
            Section {
                Label(m.error ?? "Processing failed.", systemImage: "exclamationmark.octagon.fill")
                    .foregroundStyle(.red)
                Button("Retry") {
                    Task {
                        do { try await APIClient.retry(mealId); meal?.stage = "uploaded"; meal?.error = nil
                             pollKey += 1 }
                        catch { self.error = error.localizedDescription }
                    }
                }
            }
        } else if m.stage != "done" {
            Section {
                HStack { ProgressView(); Text("Status: \(m.stage)").padding(.leading, 8) }
            }
        }
        if let error { Section { Text(error).font(.caption).foregroundStyle(.orange) } }
    }

    @ViewBuilder private func resultSections(_ m: Meal, _ r: MealResult) -> some View {
        let badges = r.warnings ?? []   // includes the TrueDepth meal warning
        if r.capture_mode != nil || !badges.isEmpty {
            Section {
                if let mode = r.capture_mode {
                    Badge(text: mode == "truedepth" ? "TrueDepth" : "LiDAR", color: .blue)
                }
                ForEach(badges, id: \.self) { Badge(text: $0, color: .orange) }
            }
        }
        Section {
            AsyncImage(url: try? APIClient.imageURL(m.id, "overlay.png")) { img in
                img.resizable().scaledToFit()
            } placeholder: { ProgressView() }
        }
        Section("Items") {
            ForEach(r.items ?? []) { item in
                ItemRow(item: item)
                    .contentShape(Rectangle())
                    .onTapGesture { newName = item.name; renaming = item }
            }
            .onDelete { idx in edit(deletes: idx.compactMap { r.items?[$0].id }) }
        }
        if let t = r.totals {
            Section("Total") {
                HStack {
                    Text("\(fmt(t.mass_g)) g").frame(maxWidth: .infinity, alignment: .leading)
                    Text("\(fmt(t.kcal)) kcal").bold()
                }
                Text("P \(fmt(t.protein_g, 1))  C \(fmt(t.carb_g, 1))  F \(fmt(t.fat_g, 1)) g")
                    .font(.caption).foregroundStyle(.secondary)
            }
        }
    }
}

struct ItemRow: View {
    let item: MealItem
    var body: some View {
        HStack(alignment: .top) {
            RoundedRectangle(cornerRadius: 4)
                .fill(Color(hex: item.mask_color))
                .frame(width: 18, height: 18)
            VStack(alignment: .leading, spacing: 2) {
                Text(item.name).font(.body)
                Text("\(fmt(item.mass_g)) g · conf \(fmt(item.mass_confidence, 2)) · P \(fmt(item.protein_g, 1)) C \(fmt(item.carb_g, 1)) F \(fmt(item.fat_g, 1))")
                    .font(.caption).foregroundStyle(.secondary)
                ForEach(item.warnings ?? [], id: \.self) { Badge(text: $0, color: .orange) }
            }
            Spacer()
            Text("\(fmt(item.kcal)) kcal").bold()
        }
    }
}

struct Badge: View {
    let text: String
    let color: Color
    var body: some View {
        Text(text).font(.caption2.bold()).padding(.horizontal, 6).padding(.vertical, 2)
            .background(color.opacity(0.2), in: Capsule()).foregroundStyle(color)
    }
}

extension Color {
    init(hex: String?) {
        let v = UInt64((hex ?? "").dropFirst(), radix: 16) ?? 0x808080
        self.init(red: Double(v >> 16 & 255) / 255, green: Double(v >> 8 & 255) / 255, blue: Double(v & 255) / 255)
    }
}
