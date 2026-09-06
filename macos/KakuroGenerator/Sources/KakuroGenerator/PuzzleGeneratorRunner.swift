import Foundation

/// Parameters for a single `kakuro generate` invocation.
struct PuzzleGenerationRequest {
    var width: Int
    var height: Int
    var difficulty: String
    var seed: Int?
    var maxRunLength: Int?
    var cellSize: Double?
    var pageSize: String?
    var outputDir: URL
    var name: String?
}

/// Captured result of running the `kakuro` CLI.
struct PuzzleGenerationResult {
    var exitCode: Int32
    var stdout: String
    var stderr: String

    var puzzlePDF: URL?
    var solutionPDF: URL?
}

enum PuzzleGeneratorError: LocalizedError {
    case launchFailed(String)
    case nonZeroExit(Int32, String)

    var errorDescription: String? {
        switch self {
        case .launchFailed(let message):
            return "Couldn't launch the kakuro CLI: \(message)"
        case .nonZeroExit(let code, let stderr):
            return "kakuro exited with status \(code):\n\(stderr)"
        }
    }
}

/// Wraps `Process` invocation of the `kakuro` CLI, per the contract in
/// `docs/superpowers/specs/2026-09-05-kakuro-puzzle-generator-design.md`.
enum PuzzleGeneratorRunner {
    /// Runs `kakuro generate ...` and returns captured output plus the
    /// resolved output file paths.
    ///
    /// - Parameters:
    ///   - request: generation parameters, mirroring the CLI's flags.
    ///   - kakuroPath: optional override for the `kakuro` executable; when
    ///     nil, `/usr/bin/env kakuro` is used so `PATH` resolves it.
    static func generate(
        request: PuzzleGenerationRequest,
        kakuroPath: String?
    ) throws -> PuzzleGenerationResult {
        let process = Process()
        process.executableURL = URL(fileURLWithPath: "/usr/bin/env")

        var arguments = [String]()
        if let kakuroPath, !kakuroPath.isEmpty {
            arguments.append(kakuroPath)
        } else {
            arguments.append("kakuro")
        }
        arguments.append(contentsOf: buildArguments(for: request))
        process.arguments = arguments

        let stdoutPipe = Pipe()
        let stderrPipe = Pipe()
        process.standardOutput = stdoutPipe
        process.standardError = stderrPipe

        do {
            try process.run()
        } catch {
            throw PuzzleGeneratorError.launchFailed(error.localizedDescription)
        }
        process.waitUntilExit()

        let stdoutData = stdoutPipe.fileHandleForReading.readDataToEndOfFile()
        let stderrData = stderrPipe.fileHandleForReading.readDataToEndOfFile()
        let stdout = String(data: stdoutData, encoding: .utf8) ?? ""
        let stderr = String(data: stderrData, encoding: .utf8) ?? ""

        guard process.terminationStatus == 0 else {
            throw PuzzleGeneratorError.nonZeroExit(process.terminationStatus, stderr)
        }

        let name = request.name ?? "kakuro"
        let puzzlePDF = request.outputDir.appendingPathComponent("\(name)_puzzle.pdf")
        let solutionPDF = request.outputDir.appendingPathComponent("\(name)_solution.pdf")

        return PuzzleGenerationResult(
            exitCode: process.terminationStatus,
            stdout: stdout,
            stderr: stderr,
            puzzlePDF: puzzlePDF,
            solutionPDF: solutionPDF
        )
    }

    private static func buildArguments(for request: PuzzleGenerationRequest) -> [String] {
        var args = [
            "generate",
            "--width", String(request.width),
            "--height", String(request.height),
            "--difficulty", request.difficulty,
        ]

        if let seed = request.seed {
            args.append(contentsOf: ["--seed", String(seed)])
        }
        if let maxRunLength = request.maxRunLength {
            args.append(contentsOf: ["--max-run-length", String(maxRunLength)])
        }
        if let cellSize = request.cellSize {
            args.append(contentsOf: ["--cell-size", String(cellSize)])
        }
        if let pageSize = request.pageSize {
            args.append(contentsOf: ["--page-size", pageSize])
        }
        args.append(contentsOf: ["--output-dir", request.outputDir.path])
        if let name = request.name, !name.isEmpty {
            args.append(contentsOf: ["--name", name])
        }

        return args
    }
}
