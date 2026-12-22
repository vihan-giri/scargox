# FitTrack Pro — equivalent custom site in Python (stdlib only).
# Same pages/content/design as custom-site.cargox: home with hero,
# strip, stats, program cards, bar chart, testimonials, CTA; plans
# with pricing tiers, comparison table, FAQ; classes with live
# search + tabs; join form with validation + storage to leads.txt;
# JSON API; nav/footer; dark premium theme.
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from html import escape

CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font-family:Inter,system-ui,-apple-system,'Segoe UI',
Roboto,Helvetica,Arial,sans-serif;background:#07080c;color:#f4f6f8;
line-height:1.6;-webkit-font-smoothing:antialiased}
nav{position:sticky;top:0;z-index:10;display:flex;align-items:center;
gap:2rem;padding:.9rem max(1.25rem,6vw);background:rgba(7,8,12,.82);
backdrop-filter:blur(14px);border-bottom:1px solid rgba(255,255,255,.09)}
nav .brand{color:#f4f6f8;font-weight:700;font-size:1.05rem;
letter-spacing:-.02em;text-decoration:none;white-space:nowrap;
display:flex;align-items:center;gap:.55rem}
nav .brand::before{content:'';width:.62rem;height:.62rem;
border-radius:3px;background:#7aa2ff}
nav .links{display:flex;gap:1.35rem;align-items:center;overflow-x:auto;
scrollbar-width:none;margin-left:auto;padding:.15rem 0}
nav .links a{color:#9aa3b2;text-decoration:none;font-size:.92rem;
font-weight:500;white-space:nowrap}
nav .links a:hover{color:#f4f6f8}
main{max-width:1080px;margin:0 auto;padding:0 max(1.25rem,6vw) 5rem}
h1{font-size:clamp(2.4rem,6vw,4rem);line-height:1.05;
letter-spacing:-.035em;font-weight:750;margin:.35em 0 .45em}
h2{font-size:clamp(1.5rem,3vw,2rem);letter-spacing:-.025em;
line-height:1.15;margin:0 0 .5em}
h3{margin:0 0 .4rem}
.hero{padding:5.5rem 0 3.5rem;text-align:left}
.lead{font-size:1.28rem;line-height:1.55;color:#9aa3b2;max-width:40rem}
.hero-actions{display:flex;gap:.8rem;flex-wrap:wrap;margin-top:2rem}
.eyebrow,.kicker{display:inline-block;font-size:.78rem;font-weight:700;
letter-spacing:.14em;text-transform:uppercase;color:#7aa2ff;
border:1px solid rgba(255,255,255,.22);border-radius:999px;
padding:.3rem .8rem;margin-bottom:1.2rem}
.kicker{border:0;padding:0;margin-bottom:.4rem}
.section{padding:2.6rem 0 0}
.btn{display:inline-block;background:#f4f6f8;color:#07080c;
font-weight:600;text-decoration:none;border-radius:12px;
padding:.8rem 1.5rem;border:1px solid #f4f6f8;cursor:pointer;
font-size:1rem}
.btn.ghost{background:transparent;color:#f4f6f8;
border-color:rgba(255,255,255,.22)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));
gap:1rem;margin:1.2rem 0}
.card{background:rgba(255,255,255,.03);
border:1px solid rgba(255,255,255,.09);border-radius:16px;
padding:1.4rem}
.card p{color:#9aa3b2}
.price{font-weight:700;color:#7aa2ff;white-space:nowrap;
font-size:1.05rem}
.offer .price{margin:.8rem 0 0}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));
gap:1rem;margin:1.4rem 0}
.stat{background:rgba(255,255,255,.03);
border:1px solid rgba(255,255,255,.09);border-radius:16px;
padding:1.2rem}
.stat b{display:block;font-size:1.9rem;letter-spacing:-.02em}
.stat span{color:#9aa3b2;font-size:.92rem}
.strip{display:flex;gap:.6rem;flex-wrap:wrap;margin:1.4rem 0}
.strip span{border:1px solid rgba(255,255,255,.22);
border-radius:999px;padding:.32rem .85rem;font-size:.85rem;
color:#9aa3b2}
.quote p{font-size:1.05rem}
.quote .who{color:#7aa2ff;font-weight:600;font-size:.9rem}
.faq details{border:1px solid rgba(255,255,255,.09);
border-radius:14px;padding:1rem 1.2rem;margin:.6rem 0;
background:rgba(255,255,255,.03)}
.faq summary{cursor:pointer;font-weight:600}
.cta{text-align:center;padding:2.6rem 1.5rem}
.cta p{margin-left:auto;margin-right:auto}
.flabel{display:block;font-weight:600;margin-bottom:.35rem}
.finput{width:100%;margin-bottom:1.1rem;background:#0d0f16;
color:#f4f6f8;border:1px solid rgba(255,255,255,.22);
border-radius:10px;padding:.75rem .9rem;font-size:1rem}
table{width:100%;border-collapse:collapse;margin:1rem 0}
th,td{text-align:left;padding:.7rem .9rem;
border-bottom:1px solid rgba(255,255,255,.09)}
th{color:#9aa3b2;font-size:.85rem;text-transform:uppercase;
letter-spacing:.06em}
footer{display:flex;justify-content:space-between;gap:2rem;
flex-wrap:wrap;padding:2rem max(1.25rem,6vw);
border-top:1px solid rgba(255,255,255,.09);color:#9aa3b2;
font-size:.92rem}
.chart-row{display:flex;align-items:center;gap:.8rem;margin:.45rem 0}
.chart-row .lbl{width:7rem;text-align:right;color:#9aa3b2}
.chart-track{flex:1;background:rgba(255,255,255,.03);
border-radius:6px}
.chart-bar{height:1.4rem;border-radius:6px;background:#7aa2ff}
@media(max-width:640px){.hero{padding:3.2rem 0 2.2rem}nav{gap:1rem}}
"""

BRAND = "FitTrack Pro"
NAV = [("/", "Home"), ("/plans", "Plans"), ("/classes", "Classes"),
       ("/join", "Join")]


def layout(body):
    links = "".join(f'<a href="{p}">{escape(t)}</a>' for p, t in NAV)
    return f"""<!DOCTYPE html><html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(BRAND)}</title><style>{CSS}</style></head><body>
<nav><a class="brand" href="/">{escape(BRAND)}</a>
<div class="links">{links}</div></nav>
<main>{body}</main>
<footer><span>{escape(BRAND)}</span>
<span>Made with Python</span></footer></body></html>"""


def hero(title, sub, btn, path):
    return f"""<section class="hero"><span class="eyebrow">{escape(BRAND)}</span>
<h1>{escape(title)}</h1><p class="lead">{escape(sub)}</p>
<div class="hero-actions"><a class="btn" href="{path}">{escape(btn)}</a>
</div></section>"""


def block(kicker, title, body):
    return f"""<section class="section"><div class="kicker">{escape(kicker)}</div>
<h2>{escape(title)}</h2>{body}</section>"""


def strip(items):
    spans = "".join(f"<span>{escape(i)}</span>" for i in items)
    return f'<div class="strip">{spans}</div>'


def stats(items):
    cells = "".join(
        f'<div class="stat"><b>{escape(v)}</b><span>{escape(l)}</span></div>'
        for v, l in items)
    return f'<div class="stats">{cells}</div>'


def cards(items):
    out = []
    for title, desc, price in items:
        out.append(f"""<div class="card offer"><h3>{escape(title)}</h3>
<p>{escape(desc)}</p><p class="price">{escape(price)}</p></div>""")
    return f'<div class="grid">{"".join(out)}</div>'


def chart(items):
    peak = max(v for _, v in items)
    rows = []
    for label, value in items:
        pct = int(value * 100 / peak)
        rows.append(f"""<div class="chart-row"><span class="lbl">{escape(label)}</span>
<div class="chart-track"><div class="chart-bar" style="width:{pct}%"></div></div>
<b>{value}</b></div>""")
    return f'<div class="card">{"".join(rows)}</div>'


def quotes(items):
    out = []
    for text, who in items:
        out.append(f"""<div class="card quote"><p>&ldquo;{escape(text)}&rdquo;</p>
<p class="who">{escape(who)}</p></div>""")
    return f'<div class="grid">{"".join(out)}</div>'


def cta(title, sub, btn, path):
    return f"""<section class="section"><div class="card cta"><h2>{escape(title)}</h2>
<p>{escape(sub)}</p><div class="hero-actions" style="justify-content:center">
<a class="btn" href="{path}">{escape(btn)}</a></div></div></section>"""


def pricing(tiers):
    out = []
    for i, (name, price, feats) in enumerate(tiers):
        hot = ' style="border:2px solid #7aa2ff"' if len(tiers) >= 3 and i == 1 else ""
        lis = "".join(f"<li>{escape(f)}</li>" for f in feats)
        out.append(f"""<div class="card offer"{hot}><h3>{escape(name)}</h3>
<p class="price" style="font-size:1.6rem">{escape(price)}</p>
<ul style="padding-left:1.1rem;margin:.6rem 0">{lis}</ul></div>""")
    return f'<div class="grid">{"".join(out)}</div>'


def table(rows):
    out = ["<table>"]
    for i, row in enumerate(rows):
        tag = "th" if i == 0 else "td"
        cells = "".join(f"<{tag}>{escape(c)}</{tag}>" for c in row)
        out.append(f"<tr>{cells}</tr>")
    out.append("</table>")
    return "".join(out)


def faq(items):
    out = []
    for q, a in items:
        out.append(f"""<details><summary>{escape(q)}</summary>
<p>{escape(a)}</p></details>""")
    return f'<div class="faq">{"".join(out)}</div>'


def searchbox(items):
    out = ["""<input type="search" class="finput" placeholder="Search..."
oninput="var q=this.value.toLowerCase();document.querySelectorAll(
'.search-item').forEach(function(e){e.style.display=
e.textContent.toLowerCase().includes(q)?'':'none'})">"""]
    for title, desc in items:
        out.append(f"""<div class="card search-item" style="margin:.5rem 0">
<h3 style="margin:.2rem 0">{escape(title)}</h3>
<p style="margin:0;color:#9aa3b2">{escape(desc)}</p></div>""")
    return "".join(out)


def tabs(items):
    buttons = []
    panels = []
    for i, (label, content) in enumerate(items):
        cls = "btn" if i == 0 else "btn ghost"
        buttons.append(f"""<button class="{cls}" onclick="document.querySelectorAll(
'.tab-panel').forEach(function(e){{e.style.display='none'}});
document.getElementById('tab-{i}').style.display='block'">
{escape(label)}</button>""")
        disp = "block" if i == 0 else "none"
        panels.append(f"""<div class="tab-panel card" id="tab-{i}"
style="display:{disp};margin-top:1rem"><p>{escape(content)}</p></div>""")
    return (f'<div style="display:flex;gap:.6rem;flex-wrap:wrap">'
            f'{"".join(buttons)}</div>{"".join(panels)}')


def form(action, fields):
    out = [f"""<div class="card" style="max-width:640px">
<form method="post" action="{action}">"""]
    for label, ftype, options in fields:
        name = label.lower().replace(" ", "_").replace("-", "_")
        out.append(f'<label class="flabel">{escape(label)}</label>')
        if ftype == "textarea":
            out.append(f"""<textarea name="{name}" rows="4" required
class="finput" placeholder="{escape(label)}"></textarea>""")
        elif ftype == "select":
            opts = "".join(f"<option>{escape(o)}</option>" for o in options)
            out.append(f'<select name="{name}" class="finput">{opts}</select>')
        else:
            out.append(f"""<input type="{ftype}" name="{name}" required
class="finput" placeholder="{escape(label)}">""")
    out.append("""<button class="btn" type="submit" style="width:100%">
Send</button></form></div>""")
    return "".join(out)


def home_page():
    body = hero("Train smarter, recover faster",
                "AI coaching, live classes and nutrition in one app.",
                "See plans", "/plans")
    body += strip(["No joining fee", "Certified coaches", "Free trial",
                   "Cancel anytime"])
    body += stats([("5k+", "members"), ("40+", "weekly classes"),
                   ("4.9", "rating"), ("12", "coaches")])
    body += block("Programs", "Pick your path", cards([
        ("Strength", "Barbells and progressive plans.", "₹1,499/mo"),
        ("HIIT", "Burn fast with coach-led intervals.", "₹1,199/mo"),
        ("Yoga", "Mobility, breath and balance daily.", "₹999/mo"),
    ]))
    body += block("Results", "Members this year", chart([
        ("Jan", 42), ("Feb", 55), ("Mar", 61), ("Apr", 74),
        ("May", 88), ("Jun", 96),
    ]))
    body += quotes([
        ("Down 9 kg in four months.", "Vikram T."),
        ("Coaches watch your form like hawks.", "Neha D."),
        ("Best equipped gym in the area.", "Karan S."),
    ])
    body += cta("Start your free trial", "First week free. No card needed.",
                "Book trial", "/join")
    return layout(body)


def plans_page():
    body = block("Pricing", "Simple plans", pricing([
        ("Starter", "₹999/mo", ["Gym access", "1 class/week",
                                 "App tracking"]),
        ("Pro", "₹1,499/mo", ["All classes", "Coach check-ins",
                               "Nutrition plan", "Recovery zone"]),
        ("Elite", "₹2,999/mo", ["Personal trainer", "Custom meals",
                                 "Physio", "Guest passes"]),
    ]))
    body += block("Compare", "Plan details", table([
        ["Feature", "Starter", "Pro", "Elite"],
        ["Classes", "1/week", "Unlimited", "Unlimited"],
        ["Coach", "-", "Monthly", "Weekly"],
        ["Recovery", "-", "Yes", "Yes"],
    ]))
    body += faq([
        ("Is there a joining fee?", "No joining fee on annual plans."),
        ("Can I pause?", "Yes, up to 30 days a year free."),
        ("Do you offer diet plans?", "Every plan includes a starter guide."),
    ])
    return layout(body)


def classes_page():
    body = block("Classes", "Find a class", searchbox([
        ("Power Yoga", "Mon 7am with Asha"),
        ("Spin Sprint", "Tue 6pm with Rohan"),
        ("Deadlift Club", "Wed 5pm with Vikram"),
        ("Zumba Party", "Thu 7pm with Meera"),
        ("Boxing Basics", "Fri 6pm with Arjun"),
        ("Sunrise Run", "Sat 6am with Sana"),
    ]))
    body += tabs([
        ("Beginners", "Start with foundation classes, light weights, "
                      "coach beside you."),
        ("Advanced", "Heavy compounds, periodised blocks, "
                     "competition prep."),
        ("Recovery", "Steam, stretching and physio-led mobility."),
    ])
    return layout(body)


def join_page():
    body = block("Join", "Book your free trial", form("/thanks", [
        ("Name", "text", None),
        ("Email", "email", None),
        ("Phone", "tel", None),
        ("Goal", "select", ["Weight loss", "Muscle gain", "Fitness"]),
        ("Message", "textarea", None),
    ]))
    return layout(body)


PAGES = {"/": home_page, "/plans": plans_page,
         "/classes": classes_page, "/join": join_page}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_body(self, code, body, ctype="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/plans":
            self.send_body(200, json.dumps(
                {"plans": ["Starter", "Pro", "Elite"]}),
                "application/json; charset=utf-8")
        elif path in PAGES:
            self.send_body(200, PAGES[path]())
        else:
            self.send_body(404, layout(hero(
                "This page wandered off.", "It does not exist.",
                "Go home", "/")))

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/thanks":
            self.send_body(404, layout(hero(
                "This page wandered off.", "It does not exist.",
                "Go home", "/")))
            return
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8")
        params = {k: v[0] for k, v in parse_qs(raw).items()}
        with open("leads.txt", "a", encoding="utf-8") as fh:
            fh.write("\t".join(f"{k}={v}" for k, v in params.items())
                     + "\t\n")
        name = params.get("name", "friend")
        email = params.get("email", "you")
        body = hero(f"Welcome, {name}!",
                    f"Your trial is booked. We will email {email} shortly.",
                    "Back home", "/")
        self.send_body(200, layout(body))


if __name__ == "__main__":
    print("Website running at http://localhost:8462/")
    HTTPServer(("127.0.0.1", 8462), Handler).serve_forever()
