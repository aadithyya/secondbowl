"""Cold-cache home page on a throttled phone profile (slow 4G, 4x CPU). Run after the servers are up."""
import json
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    for name, net, cpu in [("normal mobile", None, 1), ("slow 4G + 4x CPU", {"latency": 150, "downloadThroughput": 1.6 * 1024 * 1024 / 8, "uploadThroughput": 750 * 1024 / 8}, 4)]:
        c = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True); c.add_init_script("localStorage.setItem('sb-onboarded','1')"); q = c.new_page(); cdp = c.new_cdp_session(q)
        if net: cdp.send("Network.enable"); cdp.send("Network.emulateNetworkConditions", {"offline": False, **net})
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": cpu})
        q.add_init_script("window.__m={lcp:0,cls:0,inp:0};new PerformanceObserver(l=>{for(const e of l.getEntries())window.__m.lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.__m.cls+=e.value}).observe({type:'layout-shift',buffered:true});new PerformanceObserver(l=>{for(const e of l.getEntries())window.__m.inp=Math.max(window.__m.inp,e.duration)}).observe({type:'event',durationThreshold:16,buffered:true})")
        q.goto("http://127.0.0.1:3000/", wait_until="load"); q.wait_for_timeout(1200)
        q.get_by_placeholder("Search shelters, places or needs").first.fill("kollam"); q.wait_for_timeout(600)
        m = q.evaluate("window.__m"); r = q.evaluate("(()=>{const e=performance.getEntriesByType('resource');const sum=t=>e.filter(x=>t(x)).reduce((a,x)=>a+x.encodedBodySize,0);return {js_kb:Math.round(sum(x=>x.name.includes('.js'))/1024),img_kb:Math.round(sum(x=>/\\.(webp|png|svg)/.test(x.name))/1024),requests:e.length}})()")
        print(name, json.dumps({"LCP_ms": round(m["lcp"]), "CLS": round(m["cls"], 4), "worst_interaction_ms": round(m["inp"]), **r}), flush=True); c.close()
    b.close()
