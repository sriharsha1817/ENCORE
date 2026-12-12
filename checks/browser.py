"""Full reviewer journey in isolated customer, admin and scanner contexts."""
import base64
import io
import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from PIL import Image
import zxingcpp
from playwright.sync_api import sync_playwright, expect

BASE=os.environ["BASE_URL"]
def button(scope,name):
    return scope.get_by_role("button",name=name,exact=True)
def field(scope,name,value):
    scope.locator(f'[name="{name}"]').fill(str(value))
def capture(page,name):
    if os.getenv("SCREENSHOTS") and (page.viewport_size["width"]>600 or name=="mobile"):
        page.evaluate("document.fonts.ready")
        page.screenshot(path=f"docs/{name}.png")
def decode(img):
    data=img.get_attribute("src").split(",",1)[1]
    return zxingcpp.read_barcode(Image.open(io.BytesIO(base64.b64decode(data)))).text
def save(scope,action,**values):
    dialog=scope.get_by_role("dialog")
    for k,v in values.items(): field(dialog,k,v)
    button(dialog,action).click()
    expect(dialog).to_have_count(0)
def run(browser,width):
    size={"width":width,"height":880}
    ac=browser.new_context(viewport=size)
    cc=browser.new_context(viewport=size)
    sc=browser.new_context(viewport=size)
    admin=ac.new_page(); fan=cc.new_page(); scan=sc.new_page()
    for page in (admin,fan,scan):
        page.set_default_timeout(7000)
        page.on("pageerror",lambda e:print("PAGE ERROR",e,flush=True))
    admin.goto(BASE);capture(admin,"login");button(admin,"Administrator").click();capture(admin,"admin-login")
    field(admin,"email","admin@encore.test");field(admin,"password",os.environ["ADMIN_PASSWORD"])
    button(admin,"Sign in as admin").click()
    expect(admin.locator(".metrics")).to_be_visible()
    now=datetime.now()
    stamp=lambda days:(now+timedelta(days=days)).strftime("%Y-%m-%dT18:00")
    suffix=uuid.uuid4().hex[:5]
    name="Amber Sessions "+suffix
    later="Winter Preview "+suffix
    def create(title,code,days,release):
        button(admin,"Create event").click()
        save(admin,"Create event",name=title,code=code,venue="Hyderabad",category="Music",price="125.50",seats=2,starts=stamp(days),sale_opens=release)
    create(name,suffix,15,"")
    create(later,"F"+suffix,65,stamp(35))
    admin.get_by_label("Order inventory").select_option("capacity")
    queue=admin.get_by_role("button",name="Sold-out upcoming events",exact=False)
    queue.click()
    expect(admin.locator("#capacity-queue")).to_be_hidden()
    queue.click()
    search=admin.get_by_placeholder("Search by name, venue or code…")
    search.fill(suffix)
    rows=admin.locator(".admin-record")
    expect(rows).to_have_count(2)
    admin.get_by_label("Event status").select_option("upcoming")
    expect(rows).to_have_count(1)
    expect(rows.first).to_contain_text(later)
    admin.get_by_label("Event status").select_option("All")
    row=rows.filter(has_text=name)
    button(row,"Edit event").click();save(admin,"Edit event",venue="Hyderabad Hall")
    expect(row).to_contain_text("Hyderabad Hall")
    metrics=admin.locator(".metric-card b")
    before=[v.inner_text() for v in metrics.all()]
    fan.goto(BASE);button(fan,"New here? Create account").click()
    field(fan,"email",suffix+"@example.org");field(fan,"password","demo-password")
    button(fan,"Create account").click()
    expect(fan.locator(".month-tabs")).to_be_visible()
    capture(fan,"mobile" if width<600 else "explore")
    assert fan.evaluate("document.documentElement.scrollWidth <= innerWidth")
    fan.get_by_role("textbox",name="Search events").fill(suffix)
    cards=fan.locator(".event-card")
    expect(cards).to_have_count(2)
    live=cards.filter(has_text=name);future=cards.filter(has_text=later)
    expect(future.get_by_role("button",name="Opens",exact=False)).to_be_disabled()
    expect(live).to_contain_text("₹125.5")
    button(live,"Save "+name).click()
    button(fan,"Saved").click()
    fan.get_by_label("Sort events").select_option("price")
    button(fan,"List view").click()
    expect(fan.locator(".list-layout")).to_be_visible()
    expect(cards).to_have_count(1)
    button(live,"Book").click();button(fan,"More").click()
    button(fan,"Continue to payment").click()
    expect(fan.get_by_alt_text("Payment QR code")).to_be_visible()
    capture(fan,"order")
    pay=decode(fan.get_by_alt_text("Payment QR code"))
    scan.goto(pay);expect(scan.locator(".row.total")).to_contain_text("251.00")
    if width>600: scan.locator(".btn-pay").click()
    else: button(fan,"Confirm payment on this device").click()
    expect(fan.locator(".booking").filter(has_text=name)).to_be_visible()
    sold=admin.locator(".sold-out-record").filter(has_text=name)
    expect(sold).to_be_visible(timeout=10000)
    assert metrics.nth(2).inner_text()==str(int(before[2])+2)
    assert metrics.nth(3).inner_text()=="₹251"
    assert metrics.nth(4).inner_text()==str(int(before[4])+1)
    admin.evaluate("window.scrollTo(0,0)");capture(admin,"admin");capture(fan,"tickets")
    fan.get_by_role("button",name="confirmed 1",exact=False).click()
    button(fan,"View ticket").click()
    dlg=fan.get_by_role("dialog")
    expect(dlg.get_by_text("Ticket 1 of 2")).to_be_visible()
    links=[]
    for n in range(2):
        if n: button(dlg,"Next ticket").click()
        link=decode(dlg.locator(".qr-img"));links.append(link)
        scan.goto(link)
        expect(scan.locator(".ref")).to_have_text(dlg.locator(".qr-id").inner_text())
        expect(scan.locator("h1")).to_contain_text("VALID")
    assert links[0]!=links[1]
    capture(fan,"ticket")
    fan.emulate_media(media="print")
    expect(fan.locator(".print-tickets section")).to_have_count(2)
    expect(fan.locator(".print-tickets img").last).to_be_visible()
    fan.pdf(path=os.getenv("PRINT_FILE","/tmp/encore-passes.pdf") if os.name!="nt" else str(Path(os.environ["TEMP"])/"encore-passes.pdf"))
    fan.emulate_media(media="screen")
    dlg.get_by_role("button",name="Close",exact=True).last.click()
    button(fan,"Cancel").click();button(fan,"Confirm cancellation").click()
    expect(sold).to_have_count(0,timeout=10000)
    expect(row).to_contain_text("2 seats left")
    assert [v.inner_text() for v in metrics.all()]==before
    for link in links:
        scan.goto(link);expect(scan.locator("h1")).to_contain_text("CANCELLED")
    button(fan,"Explore").click()
    button(live,"Book").click()
    button(row,"Add seats").click();save(admin,"Add seats",seats=3)
    expect(fan.locator(".seats-note")).to_contain_text("5 seats",timeout=10000)
    button(fan.get_by_role("dialog"),"Close").click()
    button(row,"Delete event").click();save(admin,"Delete event")
    expect(row).to_have_count(0)
    assert admin.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for context in (ac,cc,sc):context.close()
    print(f"PASS {width}px: admin CRUD, filters, release gating, saved event, checkout, decoded payment and two admission QRs, live counts, print, cancellation, verification and live dialog inventory.",flush=True)

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=["--disable-gpu","--disable-dev-shm-usage"])
    for width in (1360,390):run(browser,width)
    browser.close()
