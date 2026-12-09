#!/usr/bin/env python3
"""Checks the terminal (site/terminal/) and its way in and out, in Chromium, WebKit and Firefox.

    cd site && python3 -m http.server 8765     # one window
    python3 content/check-terminal.py                        # another (or pass a different base URL)

Needs Playwright: pip install playwright && playwright install
"""
import json
import os
import pathlib
import re
import sys
from playwright.sync_api import sync_playwright

COMPANIES = [c for c in json.loads((pathlib.Path(__file__).parent / "data.json").read_text())["companies"] if c["section"] != "Angel"]
ALL, LATE = len(COMPANIES), sum(c["section"] == "Late Stage" for c in COMPANIES)
PEOPLE = sum(p["group"] != "Advisors" for p in json.loads((pathlib.Path(__file__).parent / "data.json").read_text())["team"])
NO_PICTURE = {"randy", "aarav", "brenton", "jihan", "krishna", "sonnet"}  # people with no photo or drawing yet: whois prints their text only

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765/"
EXIT = 'button.go[data-run="exit"]'  # the filled "exit" in the welcome text (help also lists a plain one)
fails = []


def check(ok, what):
    if not ok:
        fails.append(what)
        print("   FAIL", what)


def fresh(browser, errors, **kw):
    """A new visitor: empty session, window.open recorded instead of opening real sites."""
    ctx = browser.new_context(**kw)
    ctx.add_init_script("window.__opened = []; window.open = u => { window.__opened.push(u); };")
    # Google Analytics (site/analytics.js) gets an empty answer: test runs must not count as visits in the firm's GA,
    # and an offline run must not fail on a script that could not load.
    ctx.route(re.compile(r"^https://([\w-]+\.)*(googletagmanager|google-analytics|analytics\.google)\.com/"),
              lambda route: route.fulfill(status=204, body=""))
    pg = ctx.new_page()
    # "Transition was skipped" is Chrome saying a page cross-fade got cut short (the next click came early, or the phone
    # emulation resized the window). Nothing is broken, so it is not counted.
    note = lambda text: errors.append(f"{pg.url}: {text}") if "Transition was skipped" not in text else None
    pg.on("pageerror", lambda e: note(str(e)))
    pg.on("console", lambda m: note(f"{m.text} ({m.location.get('url', '')})") if m.type == "error" else None)  # the file it is about
    return pg


def cmd(pg, text):
    pg.keyboard.type(text)  # no delay: the old site scrambled fast typing ("help" came out "pleh")
    pg.keyboard.press("Enter")


def last(pg):
    return pg.locator("#out .b").last.inner_text()


def cells(pg):
    return pg.locator("#out .b").last.locator(".t > span").count()


def no_sideways_scroll(pg, where):
    check(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{where}: page scrolls sideways")


def desktop(browser, name):
    errors = []
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.goto(BASE)
    pg.wait_for_url("**/terminal/")
    check(pg.evaluate("document.activeElement === document.querySelector('input')"), "prompt is focused on load")

    cmd(pg, "help")
    check(last(pg).split("\n")[0].endswith("$ help"), f"fast typing echoes 'help', got {last(pg).splitlines()[0]!r}")
    check(cells(pg) == 24, "help lists 12 commands")
    cmd(pg, "team")
    check(cells(pg) == PEOPLE * 2 and "Teja Kalluri, Venture Fellow" in last(pg) and "Gaurav Jain, Venture Fellow" in last(pg), f"team lists {PEOPLE} people")
    for arg, n in [("", ALL), (" early", ALL - LATE), (" late", LATE)]:
        cmd(pg, "portfolio" + arg)
        check(cells(pg) == n * 2, f"portfolio{arg} lists {n}")
    cmd(pg, "portfolio")
    pg.wait_for_timeout(150)  # the scroll happens on the next frame
    check(10 < pg.evaluate("document.querySelector('#out .b:last-child').getBoundingClientRect().top") < 25, "a long list starts at the top of the window")
    cmd(pg, "whois roger")
    check("Roger Luo, Founder & Managing Partner" in last(pg) and "PhD in AI" in last(pg), "whois roger")
    check(pg.locator("#out .b:last-child pre.art").count() == 1, "whois roger prints his picture")
    # Value: protects=pictures stay out of copied text; fails_when=user-select:none is dropped from pre.art; why_new=no check read it; seam=none; no_claim=real clipboard contents
    check(pg.evaluate("(() => { const s = getComputedStyle(document.querySelector('#out .b:last-child pre.art')); return (s.userSelect || s.webkitUserSelect) === 'none'; })()"),
          "whois roger's picture is not selectable")
    check(pg.locator('#out .b:last-child a[href="https://www.linkedin.com/in/luojie/"]').count() == 1, "linkedin is a real link")
    pg.wait_for_timeout(150)
    check(pg.evaluate("(() => { const r = document.querySelector('input').getBoundingClientRect(); return r.top > 0 && r.bottom <= innerHeight; })()"),
          "after a short answer the prompt is on screen")
    cmd(pg, "whois gaurav")
    check("Gaurav Jain, Venture Fellow" in last(pg), "whois someone with no bio")
    # every fund company and every person has a picture, except people with no photo yet (adding one must not fail this)
    missing = pg.evaluate("[...TEAM.map(p => ['whois', p.key]), ...COS.map(c => ['whatis', c.key])].filter(([, k]) => !ART[k])")
    check({k for _, k in missing} <= NO_PICTURE, f"everyone has a picture in art.js, missing: {missing}")
    for verb, key in missing:
        cmd(pg, f"{verb} {key}")
        check(pg.locator("#out .b:last-child pre.art").count() == 0 and "not found" not in last(pg), f"{verb} {key}: text only, no picture")
    cmd(pg, "whois embedding vc")
    check("early stage venture firm" in last(pg) and pg.locator("#out .b:last-child pre.art").count() == 1, "whois embedding vc")
    cmd(pg, "whois embedding labs")
    check("research foundry" in last(pg) and "hello@embedding.studio" in last(pg), "whois embedding labs")
    check(pg.locator('#out .b:last-child a[href="mailto:hello@embedding.studio"]').count() == 1, "email is a mailto link")
    cmd(pg, "whois nobody")
    check("User nobody not found" in last(pg), "whois unknown")
    cmd(pg, "whatis respell")
    check("Acquired by Salesforce" in last(pg) and "Latest News" in last(pg), "whatis respell")
    check(pg.locator("#out .b:last-child pre.art").count() == 1, "whatis respell prints its logo")
    cmd(pg, "whatis weride")
    check("not found" in last(pg), "angel investments are not in the terminal")
    cmd(pg, "whatis nosuch")
    check("not found" in last(pg), "whatis unknown")
    for gone in ["email", "locate"]:  # the firm email and street address came off the site 2026-11-22
        cmd(pg, gone)
        check(f"Command not found: {gone}" in last(pg), f"{gone} is gone")
    cmd(pg, "linkedin")
    check(pg.evaluate("window.__opened.at(-1)") == "https://www.linkedin.com/company/embeddingvc/", "linkedin opens the firm page")

    # things a visitor types that must stay text
    for junk in ["pleh", "constructor", "__proto__", "toString", "hasOwnProperty x"]:
        cmd(pg, junk)
        check("Command not found" in last(pg), f"'{junk}' is an unknown command")
    cmd(pg, 'echo <img src=x onerror="window.__x=1"> <b>hi</b>')
    cmd(pg, "whois <img src=x onerror=window.__x=1>")
    pg.wait_for_timeout(200)
    check(pg.evaluate("window.__x === undefined && !document.querySelector('#out img, #out .b > div > b')"), "typed HTML is not rendered")

    # the small file system
    cmd(pg, "cd ..")
    check(pg.locator("form .w").inner_text() == "/home", "cd .. goes to /home")
    cmd(pg, "ls")
    check("guest" in last(pg) and "roger" in last(pg), "ls in /home")
    cmd(pg, "cd roger")
    check("permission" in last(pg), "cd into someone's home")
    cmd(pg, "cd nowhere")
    check("No such directory: nowhere" in last(pg), "cd nowhere")
    cmd(pg, "cd /")
    cmd(pg, "ls")
    check("bin   home" in last(pg), "ls in /")
    cmd(pg, "cd")
    cmd(pg, "pwd")
    check("/home/guest" in last(pg), "pwd")
    cmd(pg, "cat id_rsa")
    check("Nice try!" in last(pg), "cat id_rsa")
    cmd(pg, "history")
    check("1000  help" in last(pg), "history")
    cmd(pg, "kill 337")
    cmd(pg, "ps")
    check("cgminer" not in last(pg), "kill 337 stops the miner")

    # keys
    pg.keyboard.type("whoi")
    pg.keyboard.press("Tab")
    pg.keyboard.type("ro")
    pg.keyboard.press("Tab")
    check(pg.input_value("input") == "whois roger", f"tab completes, got {pg.input_value('input')!r}")
    pg.keyboard.press("Enter")
    pg.keyboard.press("ArrowUp")
    check(pg.input_value("input") == "whois roger", "arrow up recalls the last command")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.type("abc")
    pg.keyboard.press("Control+c")
    check(pg.input_value("input") == "" and last(pg).strip().endswith("abc^C"), "ctrl+c drops the line")
    pg.locator("#out .b").last.click()
    pg.keyboard.press("Tab")  # empty prompt: Tab is the browser's own (keyboard users can reach the links)
    cmd(pg, "clear")
    check(pg.locator("#out .b").count() == 1 and pg.locator("#out pre").count() == 3, "clear leaves only the banner")
    no_sideways_scroll(pg, "desktop")

    # out and back in
    pg.locator(EXIT).click()
    pg.wait_for_url(BASE)
    check(pg.locator("main.info").is_visible(), "'exit' in the welcome opens the web version")
    pg.reload()
    pg.wait_for_timeout(300)
    check(pg.url == BASE and pg.locator("main.info").is_visible(), "the web version survives a reload")
    pg.get_by_role("link", name="Terminal").click()
    pg.wait_for_url("**/terminal/")
    pg.wait_for_timeout(500)  # let the page cross-fade finish: leaving in the middle of it makes Chrome log "Transition was skipped"
    cmd(pg, "exit")
    pg.wait_for_url(BASE)
    check(not errors, f"no script errors: {errors[:3]}")
    pg.context.close()

    # old-site links (#whois-roger) and anything after a ? carry through
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.goto(BASE + "?from=x#whois-roger")
    pg.wait_for_url("**/terminal/?from=x#whois-roger")
    check("Roger Luo" in last(pg), "#whois-roger runs on arrival")
    pg.locator(EXIT).click()
    pg.wait_for_url(BASE + "?from=x")
    check(pg.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(84, 61, 113)", "the web version is plum")
    pg.context.close()

    # someone who arrives on an inner page is not thrown into the terminal by the Home link
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.goto(BASE + "portfolio/")
    pg.locator("a.home").click()
    pg.wait_for_timeout(500)
    check(pg.url == BASE and pg.locator("main.info").is_visible(), "Home from an inner page stays on the web version")
    pg.context.close()

    # the filled 'team' and 'portfolio' in the welcome text run those commands in the terminal
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.goto(BASE)
    pg.wait_for_url("**/terminal/")
    check(pg.locator("button.go").count() == 3, "welcome has three filled blocks: team, portfolio, exit")
    pg.locator('button.go[data-run="team"]').click()
    check("Roger Luo" in last(pg), "filled 'team' lists the team")
    pg.locator('button.go[data-run="portfolio"]').click()
    check(cells(pg) == ALL * 2, "filled 'portfolio' lists the companies")
    check(pg.url.endswith("/terminal/"), "neither leaves the terminal")
    pg.context.close()

    # the logo fits and exactly one size of it shows
    pg = fresh(browser, errors)
    for w in [320, 360, 390, 540, 759, 760, 900, 1089, 1090, 1280, 1440, 1920]:
        pg.set_viewport_size({"width": w, "height": 800})
        pg.goto(BASE + "terminal/")
        shown = pg.evaluate("[...document.querySelectorAll('#out pre')].filter(p => p.offsetParent).map(p => p.scrollWidth <= p.clientWidth)")
        check(shown == [True], f"logo at {w}px: {shown}")
        cmd(pg, "help") if w > 760 else pg.locator('[data-run="help"]').first.click()
        no_sideways_scroll(pg, f"{w}px")
    pg.context.close()


def phone(browser, name):
    errors = []
    kw = {"viewport": {"width": 390, "height": 844}, "has_touch": True}
    if name != "firefox":
        kw["is_mobile"] = True
    pg = fresh(browser, errors, **kw)
    pg.goto(BASE)
    pg.wait_for_url("**/terminal/")
    coarse = pg.evaluate("matchMedia('(pointer: coarse)').matches")
    if coarse:
        check(pg.evaluate("document.activeElement !== document.querySelector('input')"), "phone: keyboard is not popped up on load")
        check(pg.evaluate("parseFloat(getComputedStyle(document.querySelector('input')).fontSize)") >= 16, "phone: prompt is 16px (no iOS zoom)")
    check(all(pg.locator(f'button.go[data-run="{c}"]').is_visible() for c in ("team", "portfolio", "exit")), "phone: team, portfolio and exit are on the first screen")
    pg.locator('[data-run="help"]').first.tap()
    check(cells(pg) == 24, "phone: tapping help runs it")
    pg.locator('#out .b:last-child [data-run="portfolio"]').tap()
    check(cells(pg) == ALL * 2, "phone: tapping portfolio runs it")
    pg.locator('#out .b:last-child [data-run="whatis anthropic"]').tap()
    check("Anthropic" in last(pg), "phone: tapping a company runs whatis")
    check(pg.evaluate("(() => { const e = document.querySelector('#out .b:last-child pre.art'); return !!e && e.scrollWidth <= e.clientWidth; })()"),
          "phone: the company's picture fits the screen")
    no_sideways_scroll(pg, "phone")
    pg.wait_for_timeout(150)
    pg.locator(EXIT).tap()
    pg.wait_for_url(BASE)
    check(pg.locator("main.info").is_visible(), "phone: 'exit' in the welcome opens the web version")
    check(not errors, f"phone: no script errors: {errors[:3]}")
    pg.context.close()


def hardened(browser, name):
    """Added before launch: a link can only look things up, long input and long sessions stay bounded,
    every command survives junk, names of more than one word are found, and the hidden commands answer."""
    errors = []
    for tail, runs in [("#whois-roger", True), ("#whatis-respell", True), ("#whatis-magic-school", True), ("#whois-embedding-vc", True), ("#team", True), ("#echo-hacked", False), ("#email", False),
                       ("#exit", False), ("#whois-http://evil.example/x", False), ("#say-" + "a" * 5000, False)]:
        pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
        pg.goto(BASE + "terminal/" + tail)
        pg.wait_for_timeout(300)
        check("/terminal/" in pg.url and (pg.locator("#out .b").count() == 2) == runs, f"a link ending {tail[:30]} {'runs' if runs else 'is ignored'}")
        if tail == "#whois-roger":
            check(pg.locator("#out .b:last-child pre.art").count() == 1, "#whois-roger prints his picture")
        pg.context.close()

    # the pictures are optional: with art.js failing to load, a #whois link and typed commands still answer, in text
    seen = len(errors)
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.route("**/terminal/art.js*", lambda route: route.abort())
    pg.goto(BASE + "terminal/#whois-roger")
    pg.wait_for_timeout(300)
    check("Roger Luo" in last(pg) and pg.locator("#out pre.art").count() == 0, "without art.js, #whois-roger still answers")
    cmd(pg, "whatis groq")
    check("Groq" in last(pg), "without art.js, whatis still answers")
    pg.context.close()

    # and a stalled art.js (a request that never answers) does not hold the terminal up: it starts and answers in text
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    held = []  # requests for art.js, never answered; aborted before closing so Playwright has nothing left pending
    pg.route("**/terminal/art.js*", lambda route: held.append(route))
    pg.goto(BASE + "terminal/", wait_until="commit")
    pg.wait_for_timeout(1500)
    started = pg.locator("#out .b").count() == 1
    check(started, "with art.js stalled, the terminal still starts")
    if started:
        cmd(pg, "whatis groq")
        check("Groq" in last(pg), "with art.js stalled, whatis still answers")
    for r in held: r.abort()
    held.clear()
    pg.context.close()
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})  # a fresh page: a new hash alone wouldn't reload
    pg.route("**/terminal/art.js*", lambda route: held.append(route))
    pg.goto(BASE + "terminal/#whois-roger", wait_until="commit")
    pg.wait_for_timeout(300)
    cmd(pg, "help")  # typed while the link is still waiting: the link answers first, then help
    pg.wait_for_timeout(300)
    blocks = pg.locator("#out .b")
    check(blocks.count() == 3 and "Roger Luo" in blocks.nth(1).inner_text() and "help" in last(pg),
          "with art.js stalled, #whois-roger still answers, before what was typed")
    for r in held: r.abort()
    held.clear()
    pg.context.close()
    # nothing typed: the one-second timer answers the link on its own, in text
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.route("**/terminal/art.js*", lambda route: held.append(route))
    pg.goto(BASE + "terminal/#whois-roger", wait_until="commit")
    pg.wait_for_timeout(1500)
    check(pg.locator("#out .b").count() == 2 and "Roger Luo" in last(pg) and pg.locator("#out pre.art").count() == 0,
          "with art.js stalled and nothing typed, #whois-roger answers after a second")
    for r in held: r.abort()
    held.clear()
    pg.context.close()
    # Ctrl+C while the link waits: the link answers first, then the ^C line
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.route("**/terminal/art.js*", lambda route: held.append(route))
    pg.goto(BASE + "terminal/#whois-roger", wait_until="commit")
    pg.wait_for_timeout(300)
    pg.locator("input").type("ab")
    pg.keyboard.press("Control+c")
    blocks = pg.locator("#out .b")
    check(blocks.count() == 3 and "Roger Luo" in blocks.nth(1).inner_text() and last(pg).strip().endswith("ab^C"),
          "with art.js stalled, Ctrl+C lands after #whois-roger's answer")
    for r in held: r.abort()
    held.clear()
    pg.context.close()
    # Value: protects=Ctrl+L and tapping a [data-run] button run a waiting #link first, so it never lands after them;
    # fails_when=deepGo() is dropped from the Ctrl+L or click handler; why_new=only typed Enter and Ctrl+C were covered;
    # seam=none; no_claim=Tab completion ordering (same one-line call, not driven here)
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.route("**/terminal/art.js*", lambda route: held.append(route))
    pg.goto(BASE + "terminal/#whois-roger", wait_until="commit")
    pg.wait_for_timeout(300)
    pg.locator("input").focus()
    pg.keyboard.press("Control+l")
    pg.wait_for_timeout(1300)  # past the one-second timer: an unanswered link would print now
    check(pg.locator("#out .b").count() == 1 and "Roger Luo" not in pg.locator("#out").inner_text(),
          "with art.js stalled, Ctrl+L clears #whois-roger's answer instead of being followed by it")
    for r in held: r.abort()
    held.clear()
    pg.context.close()
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.route("**/terminal/art.js*", lambda route: held.append(route))
    pg.goto(BASE + "terminal/#whois-roger", wait_until="commit")
    pg.wait_for_timeout(300)
    pg.locator('[data-run="help"]').first.click()
    pg.wait_for_timeout(300)
    blocks = pg.locator("#out .b")
    check(blocks.count() == 3 and "Roger Luo" in blocks.nth(1).inner_text() and "help" in last(pg),
          "with art.js stalled, clicking a command lands after #whois-roger's answer")
    for r in held: r.abort()
    pg.context.close()
    errors[seen:] = [e for e in errors[seen:] if "art.js" not in e]  # the blocked or held file itself

    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.goto(BASE + "terminal/")
    for typed, want in [("whatis magic school", "Magic School"), ("whatis Augment Code", "Augment Code"), ("whois roger luo", "Roger Luo, Founder"),
                        ("whatis ???", "not found"), ("ls", "id_rsa"), ("ls -a", ".secrets"), ("cat .secrets", "embed hello world"),
                        ("sudo make me a sandwich", "Okay."), (":q", "not in vim"), ("konami", "Cheat code accepted"),
                        ("pitch", "investors@embedding.vc"), ("hey", "Hello")]:
        cmd(pg, typed)
        check(want in last(pg), f"'{typed}' answers with {want!r}, got {last(pg)[:90]!r}")
    cmd(pg, "ls")
    check(".secrets" not in last(pg), "plain ls does not show the hidden file")
    cmd(pg, "embed hello world")
    first = last(pg)
    cmd(pg, "embed hello world")
    check(first == last(pg) and "1536 dimensions" in first, "embed gives the same words the same vector")
    cmd(pg, "embed hello there")
    check(last(pg).split("\n")[1] != first.split("\n")[1], "embed gives different words a different vector")

    check(pg.evaluate("document.querySelector('input').maxLength") == 200, "the prompt takes 200 characters at most")
    pg.evaluate("run('echo ' + 'a'.repeat(100000))")
    check(len(last(pg)) < 450, "a huge line is cut to 200 characters")
    pg.evaluate("for (let i = 0; i < 400; i++) run('ping')")
    check(pg.locator("#out .b").count() == 300 and pg.locator("#out .b").first.locator("pre").count() == 3, "a long session keeps 300 blocks, the welcome block among them")
    cmd(pg, "history")
    check(len(last(pg).splitlines()) == 201, "history keeps the last 200 commands")
    pg.keyboard.press("Control+l")
    check(pg.locator("#out .b").count() == 1, "ctrl+l clears the screen")

    names = pg.evaluate("Object.keys(C)")
    leaves = {"exit", "quit", "stop", "logout"}  # these go somewhere else
    pg.evaluate("names => { for (const n of names) for (const tail of ['', ' -x', ' <b>y</b> ../../ 337 \\u{1F600}', ' __proto__ constructor']) run(n + tail); }",
                [n for n in names if n not in leaves])
    check(len(names) > 75, f"all the commands are there ({len(names)})")
    check(pg.evaluate("window.__x === undefined && !document.querySelector('#out img, #out .b > div > b')"), "junk after a command is never rendered as HTML")
    check(not errors, f"every command survives junk: {errors[:3]}")
    pg.context.close()

    # the web version's Konami code (with a stray extra "up" first) opens the terminal, which answers
    pg = fresh(browser, errors, viewport={"width": 1280, "height": 800})
    pg.goto(BASE + "about/")
    for key in ["ArrowUp", "ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"]:
        pg.keyboard.press(key)
    pg.wait_for_url("**/terminal/#konami")
    check("Cheat code accepted" in last(pg), "the Konami code on a web page opens the terminal with its answer")
    pg.context.close()


with sync_playwright() as p:
    # CHECK_BROWSERS=chromium,webkit runs a subset, e.g. where Firefox can't start headless; all three by default
    names = [b.strip() for b in os.environ.get("CHECK_BROWSERS", "chromium,webkit,firefox").split(",") if b.strip()]
    assert names and set(names) <= {"chromium", "webkit", "firefox"}, f"CHECK_BROWSERS: {names}"
    for name in names:
        print(name)
        browser = getattr(p, name).launch()
        desktop(browser, name)
        phone(browser, name)
        hardened(browser, name)
        browser.close()

print(f"\nPROBLEMS: {len(fails)}")
sys.exit(1 if fails else 0)
