// Opens one page in the system WebKit and prints the pid of its page process: wk <url> <seconds> [collect garbage after this many seconds]
import Cocoa
import WebKit
setvbuf(stdout, nil, _IONBF, 0)
let a = CommandLine.arguments
class D: NSObject, WKNavigationDelegate, WKUIDelegate {
  func webViewWebContentProcessDidTerminate(_ w: WKWebView) { print("page process died") }
  func webView(_ w: WKWebView, didFinish n: WKNavigation!) { print("pid \(w.value(forKey: "_webProcessIdentifier") ?? 0)") }
  func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { print("fail \(e)") }
  func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { print("fail \(e)") }
}
let app = NSApplication.shared; app.setActivationPolicy(.accessory)
let win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 874, height: 402), styleMask: [.titled], backing: .buffered, defer: false)
let c = WKWebViewConfiguration(); c.websiteDataStore = .nonPersistent()
let w = WKWebView(frame: NSRect(x: 0, y: 0, width: 874, height: 402), configuration: c), d = D()
w.navigationDelegate = d
let s = Selector(("_setWindowOcclusionDetectionEnabled:")); if w.responds(to: s) { typealias F = @convention(c) (AnyObject, Selector, Bool) -> Void; unsafeBitCast(w.method(for: s), to: F.self)(w, s, false) } else { print("no occlusion switch") }
win.contentView = w; win.orderBack(nil)
w.load(URLRequest(url: URL(string: a[1])!))
if a.count > 3, let f = dlsym(dlopen("/System/Library/Frameworks/WebKit.framework/WebKit", RTLD_NOW), "WKContextGarbageCollectJavaScriptObjects") {
  typealias G = @convention(c) (UnsafeRawPointer) -> Void; let gc = unsafeBitCast(f, to: G.self)
  DispatchQueue.main.asyncAfter(deadline: .now() + Double(a[3])!) { gc(Unmanaged.passUnretained(w.configuration.processPool).toOpaque()); print("collected") }
} else if a.count > 3 { print("no collector") }
DispatchQueue.main.asyncAfter(deadline: .now() + (Double(a[2]) ?? 30)) { exit(0) }
app.run()
