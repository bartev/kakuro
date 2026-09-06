import AppKit
import SwiftUI

private let difficulties = ["easy", "medium", "hard", "expert"]

/// Minimal form UI: width/height, difficulty, optional seed, output
/// directory, and a Generate button that shells out to the `kakuro` CLI.
struct ContentView: View {
    @AppStorage("kakuroExecutablePath") private var kakuroPath: String = ""

    @State private var width: Int = 11
    @State private var height: Int = 11
    @State private var difficulty: String = "medium"
    @State private var seedText: String = ""
    @State private var outputDir: URL = FileManager.default
        .homeDirectoryForCurrentUser
        .appendingPathComponent("Desktop")
    @State private var name: String = "kakuro"

    @State private var isGenerating = false
    @State private var lastError: String?
    @State private var showErrorAlert = false

    var body: some View {
        Form {
            Section("Puzzle") {
                Stepper("Width: \(width)", value: $width, in: 3...50)
                Stepper("Height: \(height)", value: $height, in: 3...50)
                Picker("Difficulty", selection: $difficulty) {
                    ForEach(difficulties, id: \.self) { level in
                        Text(level.capitalized).tag(level)
                    }
                }
                TextField("Seed (optional)", text: $seedText)
                TextField("Name", text: $name)
            }

            Section("Output") {
                HStack {
                    Text(outputDir.path)
                        .lineLimit(1)
                        .truncationMode(.middle)
                    Spacer()
                    Button("Choose…") { chooseOutputDirectory() }
                }
            }

            Section("Advanced") {
                TextField("kakuro executable path (optional)", text: $kakuroPath)
                Text("Leave blank to resolve `kakuro` from PATH via /usr/bin/env.")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }

            Section {
                Button(isGenerating ? "Generating…" : "Generate") {
                    generate()
                }
                .disabled(isGenerating)

                if let lastError, !showErrorAlert {
                    Text(lastError)
                        .font(.caption)
                        .foregroundStyle(.red)
                }
            }
        }
        .padding()
        .frame(minWidth: 420, minHeight: 420)
        .alert("Generation Failed", isPresented: $showErrorAlert) {
            Button("OK", role: .cancel) {}
        } message: {
            Text(lastError ?? "Unknown error")
        }
    }

    private func chooseOutputDirectory() {
        let panel = NSOpenPanel()
        panel.canChooseFiles = false
        panel.canChooseDirectories = true
        panel.allowsMultipleSelection = false
        panel.directoryURL = outputDir
        panel.prompt = "Choose"

        if panel.runModal() == .OK, let url = panel.url {
            outputDir = url
        }
    }

    private func generate() {
        lastError = nil
        isGenerating = true

        let seed = Int(seedText.trimmingCharacters(in: .whitespaces))
        let request = PuzzleGenerationRequest(
            width: width,
            height: height,
            difficulty: difficulty,
            seed: seed,
            maxRunLength: nil,
            cellSize: nil,
            pageSize: nil,
            outputDir: outputDir,
            name: name.isEmpty ? nil : name
        )
        let pathOverride = kakuroPath.trimmingCharacters(in: .whitespaces)

        DispatchQueue.global(qos: .userInitiated).async {
            do {
                let result = try PuzzleGeneratorRunner.generate(
                    request: request,
                    kakuroPath: pathOverride.isEmpty ? nil : pathOverride
                )
                DispatchQueue.main.async {
                    isGenerating = false
                    revealInFinder(result: result)
                }
            } catch {
                DispatchQueue.main.async {
                    isGenerating = false
                    lastError = error.localizedDescription
                    showErrorAlert = true
                }
            }
        }
    }

    private func revealInFinder(result: PuzzleGenerationResult) {
        let urls = [result.puzzlePDF, result.solutionPDF].compactMap { $0 }
        guard !urls.isEmpty else { return }
        NSWorkspace.shared.activateFileViewerSelecting(urls)
    }
}

#Preview {
    ContentView()
}
