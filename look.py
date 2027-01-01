"""How the app looks: colours, cards and banners. There are no rules in here."""

from html import escape

import streamlit as st

# Each result has one colour, used everywhere: (text colour, light background)
COLOURS = {
    "Approved": ("#0B7A55", "#E2F5EC"),
    "Vendor": ("#A65300", "#FDF0DC"),
    "Our team": ("#6237C8", "#EFE9FD"),
    "Rejected": ("#BE2638", "#FCE7E9"),
}

STAGES = ["Completeness", "Validity", "Documents", "Consistency", "History"]

CSS = """
<style>
.block-container {max-width: 1120px; padding: 4.6rem 2.2rem 5rem;}
[data-testid="stExpander"] details {background: #fff;}

/* The page: squared paper with two soft patches of colour */
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(46rem 30rem at 100% 8%, #D9DEFF 0, transparent 70%),
    radial-gradient(44rem 34rem at 22% 96%, #FFE9BF 0, transparent 70%),
    linear-gradient(#DFE4F5 1px, transparent 1px) 0 0 / 100% 26px,
    linear-gradient(90deg, #DFE4F5 1px, transparent 1px) 0 0 / 26px 100%, #EFF2FC;}
[data-testid="stHeader"] {background: #EFF2FCE6; backdrop-filter: blur(8px);}

/* Demo cards. They look like folders, and the whole card can be clicked. */
[class*="st-key-card-"] {position: relative; background: #fff; border: 1px solid #CDD5EE;
  border-radius: 4px 14px 14px 14px; padding: 16px 16px 14px; margin-top: 12px; gap: 6px;
  min-height: 168px; transition: transform .16s, box-shadow .16s, background .16s;}
[class*="st-key-card-"]::before {content: ""; position: absolute; top: -10px; left: -1px;
  width: 74px; height: 10px; background: #C4CDF3; border-radius: 8px 12px 0 0;}
[class*="st-key-card-"]:hover {transform: translateY(-4px); box-shadow: 0 12px 24px #141B3424;}
[class*="st-key-card-"]:hover::before {background: #FFC24B;}
[class*="st-key-card-"]:focus-within {outline: 3px solid #6E7FFF; outline-offset: 2px;}
[class*="st-key-card-"] button {position: static; padding: 0; min-height: 0; text-align: left;
  justify-content: flex-start;}
[class*="st-key-card-"] button::after {content: ""; position: absolute; inset: -10px 0 0;}
[class*="st-key-card-"] button * {font-weight: 700; font-size: 1rem; white-space: normal;
  line-height: 1.25;}
[class*="st-key-card-on-"] {background: #3346D3; border-color: #3346D3;}
[class*="st-key-card-on-"]::before {background: #FFC24B;}
[class*="st-key-card-on-"] button, [class*="st-key-card-on-"] button * {color: #fff !important;}
[class*="st-key-card-on-"] .card p {color: #DDE2FF;}
.card p {margin: 0 0 10px; font-size: .88rem; line-height: 1.35; color: #535D80;}
.chip {display: inline-block; border-radius: 6px; padding: 2px 9px; font-size: .8rem;
  font-weight: 700;}

/* The form: each part has its own colour */
[class*="st-key-panel-"] {border-radius: 16px; padding: 18px 18px 22px; border: 1px solid;}
.st-key-panel-company {background: #E4E9FF; border-color: #BECAFF;}
.st-key-panel-contact {background: #DBF3EF; border-color: #A9DDD5;}
.st-key-panel-bank {background: #FFEFD0; border-color: #F3D596;}
.st-key-panel-docs {background: #ECE5FC; border-color: #D0C2F5;}
.st-key-panel-review {background: #EFE9FD; border-color: #BCA6F2;}
[data-testid="stFileUploaderDropzone"] {background: #fff;}

.ready {background: #141B34; color: #fff; border-radius: 16px; padding: 18px 22px;}
.ready .row {display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 20px;
  font-weight: 600;}
.ready .rail {height: 10px; border-radius: 9px; background: #39446F; margin-top: 12px;
  overflow: hidden;}
.ready .rail i {display: block; height: 100%; border-radius: 9px; background: #FFC24B;
  transition: width .4s;}
.ready .rail i.full {background: #43C99A;}
.ready ul {margin: 12px 0 0; padding-left: 1.1em; color: #FFD78A;}
.ready li {overflow-wrap: anywhere;}
.st-key-run button {padding: .7rem 1.6rem;}
.st-key-run button * {font-size: 1.05rem; font-weight: 700;}
h3 {font-weight: 700 !important; letter-spacing: -.01em;}

.hero {background: #141B34; color: #fff; border-radius: 18px; padding: 34px 36px 30px;}
.hero h1 {color: #fff; font-size: clamp(1.9rem, 4vw, 2.9rem); font-weight: 800;
          line-height: 1.08; letter-spacing: -.025em; margin: 0; padding: 0; max-width: 15em;
          text-wrap: balance;}
.hero p {color: #BFC7E6; font-size: 1.06rem; margin: 12px 0 26px; max-width: 36em;}
.track {display: grid; grid-template-columns: repeat(5, 1fr) 1.15fr; gap: 6px;}
.track div {border-top: 4px solid #6E7FFF; padding-top: 9px; font-size: .88rem; color: #E8EBF7;}
.track div:last-child {border-color: #FFC24B; color: #FFC24B; font-weight: 700;}

.about {border-left: 5px solid; border-radius: 10px; padding: 14px 18px; margin: 4px 0;}
@media (prefers-reduced-motion: no-preference) {
  .verdict {animation: stamp .35s ease-out;}
  @keyframes stamp {from {transform: scale(1.06); opacity: 0;}}
}
.about b {display: block; margin-top: 6px;}

.verdict {border-radius: 16px; color: #fff; padding: 22px 28px; display: flex; flex-wrap: wrap;
          justify-content: space-between; align-items: center; gap: 10px 28px;}
.verdict strong {display: block; font-size: 2.1rem; font-weight: 800; line-height: 1.1;
                 letter-spacing: -.02em;}
.verdict span {font-size: 1.02rem;}
.verdict .case {text-align: right; font-weight: 600;}

.letter {background: #fff; border: 1px solid #DCE1EE; border-radius: 14px; overflow: hidden;}
.letter header {padding: 12px 18px; font-weight: 700; border-bottom: 1px solid #DCE1EE;}
.letter.team header {background: #EFE9FD; color: #4E27AC; border-color: #D9CCF8;}
.letter.team {border-color: #D9CCF8;}
.letter div {padding: 16px 18px; white-space: pre-wrap; line-height: 1.55;
             overflow-wrap: anywhere;}

.numbers {display: grid; grid-template-columns: repeat(auto-fit, minmax(122px, 1fr)); gap: 10px;}
.numbers div {border: 1px solid #0000; border-radius: 14px;
              padding: 14px 16px; font-size: .92rem; line-height: 1.3;}
.numbers b {display: block; font-size: 2.3rem; font-weight: 800; line-height: 1.1;}

.bars {background: #fff; border: 1px solid #DCE1EE; border-radius: 14px; padding: 16px 20px;}
.bars div {display: grid; grid-template-columns: 15em 1fr 2em; gap: 14px; align-items: center;
           padding: 6px 0;}
.bars i {display: block; height: 10px; border-radius: 9px; background: #3346D3;}
.bars b {text-align: right;}

@media (max-width: 640px) {
  [class*="st-key-card-"] {min-height: 0;}
  .hero {padding: 26px 22px;}
  .track {grid-template-columns: repeat(2, 1fr);}
  .verdict .case {text-align: left;}
  .bars div {grid-template-columns: 1fr 2em;}
  .bars i {display: none;}
}
</style>
"""


def colour_key(status, waiting_on):
    """Pending has two colours, because two different people could be next."""
    return waiting_on if status == "Pending" else status


def hero():
    steps = "".join(f"<div>{stage}</div>" for stage in STAGES)
    st.html(f"""<div class="hero">
        <h1>Approve new vendors with confidence</h1>
        <p>Send in a vendor's details and documents. You get a decision in seconds,
        the reason for it, and a reply ready to send.</p>
        <div class="track">{steps}<div>Decision</div></div></div>""")


def card_text(text, result, key):
    dark, light = COLOURS[key]
    st.html(f'<div class="card"><p>{escape(text)}</p>'
            f'<span class="chip" style="color:{dark};background:{light}">{escape(result)}</span>'
            '</div>')


def readiness(filled, fields, ready, documents, slips):
    """A bar that fills up as the form does, with any slips it can already see."""
    done, total = filled + ready, fields + documents
    full = done == total and not slips
    words = ("Ready to run" if full else "Fix these, or run it to see what happens" if slips
             else "Fill in the form, or pick a demo above" if not done else "Keep going")
    notes = "".join(f"<li>{escape(slip)}</li>" for slip in slips)
    st.html(f"""<div class="ready"><div class="row"><span>{words}</span>
        <span>{filled} of {fields} details, {ready} of {documents} documents</span></div>
        <div class="rail"><i class="{'full' if full else ''}"
        style="width:{100 * done / total:.0f}%"></i></div>{f'<ul>{notes}</ul>' if notes else ''}
        </div>""")


def about_demo(text, expected, key):
    dark, light = COLOURS[key]
    st.html(f'<div class="about" style="border-color:{dark};background:{light}">{escape(text)}'
            f'<b style="color:{dark}">Expected result: {escape(expected)}</b></div>')


def verdict(run):
    dark, _ = COLOURS[colour_key(run["status"], run["waiting_on"])]
    next_step = {"Approved": "Safe to add as a vendor",
                 "Rejected": "Do not pay this vendor"}.get(
                     run["status"], f"Waiting on {run['waiting_on'].lower()}")
    st.html(f"""<div class="verdict" style="background:{dark}">
        <div><strong>{run['status']}</strong><span>{next_step}</span></div>
        <div class="case">{run['case_id']}<br>Attempt {run['attempt']}</div></div>""")


def letter(title, text, team=False):
    st.html(f'<div class="letter{" team" if team else ""}"><header>{escape(title)}</header>'
            f'<div>{escape(text)}</div></div>')


def numbers(items):
    """items is a list of (number, label, colour key or None)."""
    boxes = ""
    for number, label, key in items:
        dark, light = COLOURS[key] if key else ("#3346D3", "#E4E9FF")
        boxes += (f'<div style="background:{light};border-color:{dark}40">'
                  f'<b style="color:{dark}">{number}</b>{escape(label)}</div>')
    st.html(f'<div class="numbers">{boxes}</div>')


def bars(counts):
    """counts is a list of (label, number), biggest first."""
    biggest = counts[0][1]
    rows = "".join(f'<div><span>{escape(label)}</span>'
                   f'<span><i style="width:{100 * number / biggest:.0f}%"></i></span>'
                   f'<b>{number}</b></div>' for label, number in counts)
    st.html(f'<div class="bars">{rows}</div>')
