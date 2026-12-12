"""Real-browser check of the SecondBowl supporter journey (Chromium via Playwright, mobile and desktop).
Needs both servers up and a freshly seeded database (python manage.py seed_demo)."""
import io, re, sqlite3, sys
import requests
from PIL import Image
from playwright.sync_api import sync_playwright, expect
WEB, API, DB, SHOTS = "http://127.0.0.1:3000", "http://127.0.0.1:8000/api/v1", "/home/claude/paws/api/db.sqlite3", "/home/claude/shots"
problems, step = [], lambda m: print("OK ", m, flush=True)
def staff_api(ref):
    s = requests.Session(); s.get(f"{API}/auth/csrf/"); h = lambda: {"X-CSRFToken": s.cookies["csrftoken"]}
    assert s.post(f"{API}/auth/login/", json={"username": "demo_admin", "password": "demo-pass-123"}).status_code == 200; s.get(f"{API}/auth/csrf/")
    for to in ["PROVIDER_CONFIRMED", "PREPARING", "FULFILLMENT_IN_PROGRESS", "DELIVERED"]:
        r = s.post(f"{API}/provider/orders/{ref}/advance/", json={"to": to}, headers=h()); assert r.status_code == 200, r.text
    ids = [r[0] for r in sqlite3.connect(DB).execute("select i.id from orders_orderitem i join orders_order o on o.id=i.order_id where o.reference=?", (ref,))]
    r = s.post(f"{API}/shelter/orders/{ref}/receipt/", json={"lines": [{"item_id": i, "received_qty": 2} for i in ids], "condition": "OK"}, headers=h()); assert r.status_code == 201, r.text
    buf = io.BytesIO(); Image.new("RGB", (120, 90), (240, 160, 60)).save(buf, "PNG")
    r = s.post(f"{API}/shelter/orders/{ref}/feeding-report/", data={"notes": "All dogs fed at 6pm"}, files=[("photos", ("a.png", buf.getvalue(), "image/png"))], headers=h()); assert r.status_code == 201, r.text
def watch(pg):
    pg.on("console", lambda m: m.type == "error" and "status of 40" not in m.text and problems.append(("console", m.text)))
    pg.on("pageerror", lambda e: problems.append(("pageerror", str(e)))); pg.on("response", lambda r: r.status >= 400 and r.status not in (403, 400) and problems.append(("http", r.status, r.url)))
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    # --- first run: welcome and onboarding, once only
    c0 = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True); q = c0.new_page(); watch(q)
    q.goto(WEB); q.wait_for_url(WEB + "/welcome"); expect(q.get_by_text("A fuller bowl. A kinder world.")).to_be_visible(); step("first visit lands on the SecondBowl welcome screen"); q.screenshot(path=f"{SHOTS}/1-welcome.png")
    q.get_by_role("link", name=re.compile("Get started")).click(); q.wait_for_url(WEB + "/onboarding"); expect(q.get_by_role("heading", name="Find verified shelters")).to_be_visible(); q.screenshot(path=f"{SHOTS}/2-onboarding.png")
    q.get_by_role("button", name="Continue").click(); expect(q.get_by_role("heading", name="Choose food approved for dogs")).to_be_visible(); q.get_by_role("button", name="Continue").click()
    expect(q.get_by_role("heading", name="Track it to the shelter")).to_be_visible(); q.get_by_role("button", name="Get started").click(); q.wait_for_url(WEB + "/"); step("three onboarding screens, then home")
    q.reload(); q.wait_for_timeout(500); assert q.url == WEB + "/"; step("returning visitors are not sent through onboarding again"); c0.close()
    # --- main journey (mobile)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True); ctx.add_init_script("localStorage.setItem('sb-onboarded','1')")
    pg = ctx.new_page(); watch(pg)
    pg.goto(WEB); expect(pg.get_by_role("heading", level=1)).to_contain_text("Who shall we feed today"); expect(pg.locator(".scard")).to_have_count(2); expect(pg.locator(".bottomnav a")).to_have_count(5); step("home: greeting, search, 2 verified shelters, 5-tab bottom nav"); pg.screenshot(path=f"{SHOTS}/3-home.png")
    pg.get_by_placeholder("Search shelters, places or needs").first.fill("kollam"); pg.keyboard.press("Enter"); pg.wait_for_url(re.compile("/explore\\?q=kollam")); expect(pg.locator(".scard")).to_have_count(1); step("home search opens Explore filtered to Kollam")
    pg.goto(WEB + "/explore"); expect(pg.locator(".scard")).to_have_count(2); pg.get_by_role("button", name="Alappuzha").click(); expect(pg.locator(".scard")).to_have_count(1); step("Explore district filter works"); pg.screenshot(path=f"{SHOTS}/4-explore.png")
    pg.get_by_placeholder("Search shelters, places or needs").fill("zzzz"); expect(pg.get_by_text("No shelter matches")).to_be_visible(); step("empty search shows the empty state")
    pg.goto(WEB + "/explore"); pg.locator(".scard h3 a").first.click(); expect(pg).to_have_url(re.compile("/shelters/demo-shelter-one")); expect(pg.locator("li.card")).to_have_count(3)
    expect(pg.get_by_role("button", name="Cooked meals")).to_be_visible(); pg.get_by_role("button", name="Dry food").click(); expect(pg.locator("li.card")).to_have_count(1); pg.get_by_role("button", name="Dry food").click(); expect(pg.locator("li.card")).to_have_count(3); step("shelter page: 3 approved foods, categories come from the data and filter")
    expect(pg.get_by_text("Demo address")).to_have_count(0); step("private address not on the page"); pg.screenshot(path=f"{SHOTS}/5-shelter.png")
    pg.get_by_role("link", name=re.compile("Plain rice and chicken")).last.click(); expect(pg.get_by_role("heading", name="Plain rice and chicken (no salt)")).to_be_visible(); expect(pg.get_by_text("rice, boiled chicken")).to_be_visible(); expect(pg.get_by_text("Storage and handling")).to_be_visible(); step("food details show ingredients, storage, approval"); pg.screenshot(path=f"{SHOTS}/6-food.png")
    pg.get_by_role("button", name="More").click(); pg.get_by_role("button", name=re.compile("Add to cart · ₹240")).click(); expect(pg).to_have_url(re.compile("/shelters/demo-shelter-one$")); expect(pg.get_by_role("link", name=re.compile("Open cart, 2 items"))).to_be_visible(); step("quantity 2 added from food details, cart pill shows 2 items")
    pg.goto(f"{WEB}/shelters/demo-shelter-two"); pg.get_by_role("button", name=re.compile("^Add Boiled egg")).click(); expect(pg.get_by_text("One order goes to one shelter")).to_be_visible(); pg.get_by_role("button", name="Keep my cart").click(); step("adding from another shelter asks before replacing")
    pg.get_by_role("link", name=re.compile("Open cart")).click(); expect(pg).to_have_url(WEB + "/cart"); expect(pg.get_by_role("link", name="Log in to check out")).to_be_visible(); step("cart asks you to log in"); pg.screenshot(path=f"{SHOTS}/7-cart.png")
    pg.get_by_role("link", name="Log in to check out").click(); pg.get_by_label("Username").fill("demo_supporter"); pg.get_by_label("Password").fill("wrong"); pg.get_by_role("button", name="Log in").click()
    expect(pg.locator("p.err")).to_contain_text("Wrong username"); pg.get_by_label("Password").fill("demo-pass-123"); pg.get_by_role("button", name="Log in").click(); expect(pg).to_have_url(WEB + "/cart"); step("bad password shows an error; good login returns to the cart with items kept")
    expect(pg.get_by_role("button", name="Check out · ₹280")).to_be_visible(); step("total ₹280 (2 x ₹120 + ₹40 delivery)")
    pg.get_by_role("button", name="Check out · ₹280").click(); pg.wait_for_url(re.compile("/pay/SB-")); ref = pg.url.rsplit("/", 1)[1]; expect(pg.get_by_text("This is a test. SecondBowl is not taking real payments yet.")).to_be_visible(); step(f"order {ref} placed; payment screen labels the test payment clearly"); pg.screenshot(path=f"{SHOTS}/8-pay.png")
    pg.get_by_role("button", name=re.compile("Pay ₹280")).click(); pg.wait_for_url(re.compile("/success")); expect(pg.get_by_role("heading", name="Order placed")).to_be_visible(); expect(pg.get_by_text("have been fed")).to_have_count(0); step("success screen: order placed, no claim that animals were fed"); pg.screenshot(path=f"{SHOTS}/9-success.png")
    pg.get_by_role("link", name="Track order").click(); expect(pg).to_have_url(WEB + f"/orders/{ref}"); expect(pg.get_by_text("Paid, waiting for the kitchen")).to_be_visible(); expect(pg.get_by_text("Not yet. Delivery by the kitchen is not the same")).to_be_visible(); expect(pg.get_by_text("Payment confirmed")).to_be_visible(); step("tracking: payment confirmed, shelter receipt not yet")
    staff_api(ref); pg.get_by_role("button", name="Refresh").click()
    expect(pg.get_by_text("The shelter confirmed receipt. Everything arrived")).to_be_visible(); expect(pg.get_by_text("All dogs fed at 6pm")).to_be_visible(); expect(pg.get_by_alt_text("Photo shared by the shelter")).to_be_visible()
    assert pg.evaluate("async () => { const i = document.querySelector('.photos img'); await i.decode(); return i.naturalWidth }") > 0; step("receipt, feeding note and photo (signed link) appear after the shelter acts"); pg.screenshot(path=f"{SHOTS}/10-order.png", full_page=True)
    pg.goto(WEB + "/impact"); vals = [pg.locator("li.card strong").nth(i).inner_text() for i in range(5)]; assert vals == ["1", "1", "1", "2", "1"], vals; step(f"impact counts {vals}"); pg.screenshot(path=f"{SHOTS}/11-impact.png")
    pg.goto(WEB + "/orders"); expect(pg.get_by_text(ref)).to_be_visible(); step("order history lists the order")
    pg.goto(WEB + "/shelters/demo-shelter-one"); pg.get_by_role("button", name=re.compile("^Save \\[DEMO\\] Sample Shelter One")).first.click(); expect(pg.get_by_role("button", name=re.compile("^Remove")).first).to_have_attribute("aria-pressed", "true")
    pg.goto(WEB + "/saved"); expect(pg.get_by_text("[DEMO] Sample Shelter One").first).to_be_visible(); pg.get_by_role("button", name=re.compile("^Remove")).first.click(); expect(pg.get_by_text("No saved shelters yet")).to_be_visible(); step("favourites: save, see on Saved, remove")
    pg.goto(WEB + "/"); expect(pg.get_by_text("Recently supported")).to_be_visible(); step("home shows recently supported shelters")
    pg.goto(WEB + "/profile"); expect(pg.get_by_text("demo_supporter").first).to_be_visible(); pg.screenshot(path=f"{SHOTS}/12-profile.png"); pg.get_by_role("button", name="Log out").click(); pg.wait_for_url(WEB + "/"); pg.goto(f"{WEB}/orders/{ref}"); expect(pg.get_by_text("Please log in")).to_be_visible(); step("profile, log out, order hidden from logged-out users")
    ctx.close()
    # --- desktop layout
    d = b.new_context(viewport={"width": 1280, "height": 800}); d.add_init_script("localStorage.setItem('sb-onboarded','1')"); dp = d.new_page(); watch(dp); dp.goto(WEB)
    box = dp.locator(".bottomnav").bounding_box(); assert box["y"] < 120 and box["height"] < 80, box; expect(dp.locator(".scard")).to_have_count(2); step("desktop: navigation moves to the top, cards use the wider layout"); dp.screenshot(path=f"{SHOTS}/13-desktop-home.png"); d.close(); b.close()
print("PROBLEMS:", problems or "none"); sys.exit(1 if problems else 0)
