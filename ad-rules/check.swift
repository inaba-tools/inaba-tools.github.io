// 作ったルールが、本物のSafariの部品で読めるかを確かめる。1つでも読めなければ配らない
import Foundation
import WebKit
let dir = FileManager.default.temporaryDirectory.appendingPathComponent("rules-\(UUID().uuidString)")
try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
Task { @MainActor in
    guard let store = WKContentRuleListStore(url: dir) else { print("NG: store"); exit(1) }
    for p in CommandLine.arguments.dropFirst() {
        do {
            let t = Date()
            let list = try await store.compileContentRuleList(forIdentifier: "x", encodedContentRuleList: String(contentsOfFile: p, encoding: .utf8))
            guard list != nil else { print("NG: \(p)"); exit(1) }
            print("OK: \(p) \(Int(Date().timeIntervalSince(t)))秒")
        } catch { print("NG: \(p) \(error)"); exit(1) }
    }
    exit(0)
}
RunLoop.main.run()
