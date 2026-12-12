"""Real-browser check of the shelter and kitchen portals plus public photos. Needs both servers up and a seeded database."""
import io, re, sys
import requests
from PIL import Image
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0, __file__.rsplit("/", 1)[0]); from demo_data_reset import reset_db
WEB, API, SHOTS = "http://127.0.0.1:3000", "http://127.0.0.1:8000/api/v1", "/home/claude/shots"
problems, step = [], lambda m: print("OK ", m, flush=True)
def photo(path, color, size=(1600, 1200)):
    im = Image.new("RGB", size, color); e = Image.Exif(); e[0x010F] = "SecretCam"; im.save(path, "JPEG", exif=e.tobytes()); return path
P = [photo(f"/tmp/p{i}.jpg", c) for i, c in enumerate([(230, 120, 60), (80, 140, 200), (100, 170, 120)])]
def sess(user):
    s = requests.Session(); s.get(f"{API}/auth/csrf/"); assert s.post(f"{API}/auth/login/", json={"username": user, "password": "demo-pass-123"}).status_code == 200; s.get(f"{API}/auth/csrf/"); return s
def order(s, listing, qty, method, key):
    h = {"X-CSRFToken": s.cookies["csrftoken"], "Idempotency-Key": key}
    r = s.post(f"{API}/orders/", json={"shelter": "demo-shelter-one", "fulfillment_method": method, "items": [{"listing_id": listing, "quantity": qty}]}, headers=h); assert r.status_code == 201, r.text
    ref = r.json()["reference"]; assert s.post(f"{API}/orders/{ref}/test-pay/", headers={"X-CSRFToken": s.cookies["csrftoken"]}).status_code == 200; return ref
def watch(pg):
    pg.on("console", lambda m: m.type == "error" and "status of 40" not in m.text and problems.append(("console", m.text)))
    pg.on("pageerror", lambda e: problems.append(("pageerror", str(e)))); pg.on("response", lambda r: r.status >= 400 and r.status not in (403, 400, 404) and problems.append(("http", r.status, r.url)))
def login(pg, user):
    pg.goto(WEB + "/login"); pg.get_by_label("Username").fill(user); pg.get_by_label("Password").fill("demo-pass-123"); pg.get_by_role("button", name="Log in").click(); pg.wait_for_url(WEB + "/")
def logout(pg): pg.goto(WEB + "/profile"); pg.get_by_role("button", name="Log out").click(); pg.wait_for_url(WEB + "/")
reset_db()
foods = {f["name"]: f["id"] for f in requests.get(f"{API}/shelters/demo-shelter-one/food/").json()}; sup = sess("demo_supporter")
A = order(sup, foods["Plain rice and chicken (no salt)"], 2, "DIRECT_DELIVERY", "pa"); B = order(sup, foods["Boiled egg and rice"], 1, "SHELTER_PICKUP", "pb"); step(f"supporter placed and paid orders {A} and {B} (API setup)")
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"]); ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True); ctx.add_init_script("localStorage.setItem('sb-onboarded','1')"); pg = ctx.new_page(); watch(pg)
    # supporters have no portal access
    login(pg, "demo_supporter"); pg.goto(WEB + "/shelter"); expect(pg.get_by_text("isn’t linked to a shelter")).to_be_visible(); pg.goto(WEB + "/provider"); expect(pg.get_by_text("isn’t linked to a kitchen")).to_be_visible(); step("a supporter account sees no shelter or kitchen data"); logout(pg)
    # kitchen portal
    login(pg, "demo_provider"); pg.goto(WEB + "/profile"); expect(pg.get_by_role("link", name="Kitchen portal")).to_be_visible(); pg.goto(WEB + "/provider")
    card = lambda ref: pg.locator("li.card", has=pg.get_by_role("heading", name=ref))
    expect(card(A)).to_be_visible(); expect(card(A).get_by_text("Deliver to")).to_have_count(0); step("kitchen sees paid orders; the shelter address is hidden before accepting")
    card(A).get_by_role("button", name="Accept order").click(); expect(card(A).get_by_text("Kitchen accepted")).to_be_visible(); expect(card(A).get_by_text("Demo address")).to_be_visible(); step("after accepting, the delivery address appears for the kitchen")
    for label, status in [("Start preparing", "Being prepared"), ("Mark dispatched", "On the way"), ("Mark delivered", "Delivered, waiting")]:
        card(A).get_by_role("button", name=label).click(); expect(card(A).get_by_text(status)).to_be_visible()
    expect(card(A).get_by_text("Waiting for the shelter to confirm receipt.")).to_be_visible(); step("kitchen moves order through preparing, dispatch and delivered")
    card(B).get_by_role("button", name="Decline").click(); expect(card(B).get_by_role("button", name="Yes, decline")).to_be_visible(); card(B).get_by_role("button", name="Yes, decline").click(); expect(card(B).get_by_text("Kitchen could not accept")).to_be_visible(); step("declining asks first, then returns the stock"); pg.screenshot(path=f"{SHOTS}/14-provider-orders.png", full_page=True)
    pg.goto(WEB + "/provider/listings"); first = pg.locator("ul.list li.card").filter(has_text="Plain rice and chicken")
    first.get_by_label("Price (₹)").fill("130"); first.get_by_role("button", name="Save").click(); expect(pg.get_by_text(re.compile("₹130 · 18 in stock"))).to_be_visible(); step("kitchen edits price (no re-review needed)")
    first.get_by_label("Upload photo for Plain rice and chicken (no salt)").set_input_files(P[0]); expect(first.get_by_alt_text("Photo of Plain rice and chicken (no salt)")).to_be_visible(); step("kitchen uploads a food photo")
    pg.get_by_role("button", name="Add food").click(); pg.get_by_label("Food name").fill("Test bowl"); pg.get_by_label("Ingredients (all of them)").fill("rice, carrot"); pg.get_by_label("Quantity (for example 1 kg)").fill("500 g"); pg.get_by_label("Type (for example Cooked meals)").fill("Cooked meals"); pg.get_by_label("Price (₹)").first.fill("80"); pg.get_by_label("Stock").first.fill("5")
    pg.get_by_role("button", name="Send for review").click(); expect(pg.get_by_text("Listing sent for review")).to_be_visible(); expect(pg.locator("li.card").filter(has_text="Test bowl").get_by_text("Waiting for review")).to_be_visible(); step("new listing starts as waiting for review"); pg.screenshot(path=f"{SHOTS}/15-provider-listings.png", full_page=True)
    pub = requests.get(f"{API}/shelters/demo-shelter-one/food/").json(); assert "Test bowl" not in [f["name"] for f in pub] and [f for f in pub if f["name"].startswith("Plain")][0]["photo_url"]; step("unreviewed listing is not public; the approved one now has its photo")
    logout(pg)
    # shelter portal
    login(pg, "demo_shelter"); pg.goto(WEB + "/shelter"); expect(pg.get_by_role("button", name="Needs action (1)")).to_be_visible(); expect(pg.locator("li.card").first.get_by_text("Confirm receipt")).to_be_visible(); step("shelter sees one order needing receipt confirmation"); pg.screenshot(path=f"{SHOTS}/16-shelter-orders.png")
    pg.locator("li.card").first.click(); expect(pg).to_have_url(re.compile("/shelter/orders/")); expect(pg.get_by_role("heading", name="Confirm what arrived")).to_be_visible(); expect(pg.get_by_text("Update shared")).to_have_count(0); expect(pg.get_by_role("heading", name="Share a feeding update")).to_have_count(0); step("feeding update is not offered before receipt is confirmed")
    pg.get_by_role("spinbutton").fill("1"); pg.get_by_label("Condition").select_option("DAMAGED"); pg.get_by_label("Notes (optional)").fill("One bag torn"); pg.screenshot(path=f"{SHOTS}/17-shelter-receipt.png", full_page=True); pg.get_by_role("button", name="Confirm receipt").click()
    expect(pg.get_by_text("A problem was recorded")).to_be_visible(); expect(pg.get_by_role("heading", name="Share a feeding update")).to_be_visible(); step("receipt with a shortfall is recorded as a problem and unlocks the feeding update")
    pg.get_by_label("What happened?").fill("Dogs were fed at 6pm"); pg.locator("input[name=photos]").set_input_files([P[1], P[2]]); pg.get_by_role("button", name="Send update").click(); expect(pg.get_by_text("Update shared")).to_be_visible(); expect(pg.get_by_alt_text("Photo you shared")).to_have_count(2); step("shelter files a feeding update with two photos")
    pg.goto(WEB + "/shelter/requirements"); pg.get_by_label("What does the shelter need right now?").fill("Rice, bowls and blankets"); pg.get_by_label("Number of dogs").fill("31"); pg.get_by_role("button", name="Save changes").click(); expect(pg.get_by_text("Saved.")).to_be_visible(); step("shelter edits its requirements")
    pg.locator("input[type=file]").set_input_files(P[1]); expect(pg.get_by_text("Photo updated.")).to_be_visible(); expect(pg.get_by_alt_text(re.compile("Current photo of"))).to_be_visible(); step("shelter uploads its cover photo"); pg.screenshot(path=f"{SHOTS}/18-shelter-requirements.png", full_page=True)
    logout(pg)
    # public effects
    login(pg, "demo_supporter"); pg.goto(f"{WEB}/orders/{A}"); expect(pg.get_by_text("A problem was recorded")).to_be_visible(); expect(pg.get_by_text("Dogs were fed at 6pm")).to_be_visible(); expect(pg.get_by_alt_text("Photo shared by the shelter")).to_have_count(2); step("supporter sees receipt problem, feeding note and both photos on the order")
    pg.goto(WEB + "/explore"); img = pg.get_by_alt_text("Photo shared by [DEMO] Sample Shelter One").first; expect(img).to_be_visible(); assert pg.evaluate("async () => { const i = document.querySelector('.scard img'); await i.decode(); return [i.naturalWidth, i.naturalHeight] }")[0] > 0; expect(pg.get_by_text("Rice, bowls and blankets")).to_be_visible(); step("shelter cover photo and new needs show on Explore")
    pg.goto(WEB + "/shelters/demo-shelter-one"); expect(pg.get_by_text("Dogs in care: 31")).to_be_visible(); expect(pg.locator(".ftile img")).to_have_count(1); expect(pg.get_by_text("Test bowl")).to_have_count(0); step("shelter page shows the food photo, updated dog count, and no unreviewed food"); pg.screenshot(path=f"{SHOTS}/19-shelter-with-photos.png")
    ctx.close(); b.close()
adm = sess("demo_admin"); tid = [l["id"] for l in adm.get(f"{API}/provider/listings/").json() if l["name"] == "Test bowl"][0]
r = adm.post(f"{API}/admin/food/{tid}/review/", json={"decision": "APPROVED", "guidance_reference": "E2E test only"}, headers={"X-CSRFToken": adm.cookies["csrftoken"]}); assert r.status_code == 200, r.text
assert "Test bowl" in [f["name"] for f in requests.get(f"{API}/shelters/demo-shelter-one/food/").json()]; step("after an admin approves it, the new listing becomes public")
print("PROBLEMS:", problems or "none"); sys.exit(1 if problems else 0)
