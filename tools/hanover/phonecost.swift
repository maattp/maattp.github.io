// A bare window of this Mac's Safari engine: phonecost URL seconds. Prints what the page posts through webkit.messageHandlers.out; "DONE" ends it.
import Cocoa
import WebKit
class H: NSObject, WKScriptMessageHandler { func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) { print(m.body); fflush(stdout); if "\(m.body)" == "DONE" { exit(0) } } }
let app = NSApplication.shared; app.setActivationPolicy(.accessory)
let c = WKWebViewConfiguration(), h = H(); c.userContentController.add(h, name: "out"); c.websiteDataStore = .nonPersistent()
for k in ["hiddenPageDOMTimerThrottlingEnabled", "pageVisibilityBasedProcessSuppressionEnabled"] { c.preferences.setValue(false, forKey: k) }      // the screen may be off: a hidden page would be slowed down
let w = NSWindow(contentRect: NSRect(x: 40, y: 40, width: 874, height: 402), styleMask: [.titled], backing: .buffered, defer: false); w.title = "Hanover test"; w.level = .floating
let v = WKWebView(frame: w.contentLayoutRect, configuration: c); w.contentView = v; let sel = NSSelectorFromString("_setWindowOcclusionDetectionEnabled:"); if v.responds(to: sel) { typealias F = @convention(c) (AnyObject, Selector, Bool) -> Void; unsafeBitCast(v.method(for: sel), to: F.self)(v, sel, false) }; w.orderFrontRegardless(); v.load(URLRequest(url: URL(string: CommandLine.arguments[1])!))
DispatchQueue.main.asyncAfter(deadline: .now() + (Double(CommandLine.arguments[2]) ?? 120)) { print("TIMEOUT"); exit(2) }
app.run()
