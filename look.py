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
[data-testid="stMain"] .stButton button {padding-inline: .4rem;}
[data-testid="stMain"] .stButton button * {white-space: normal; text-wrap: balance; font-size: .9rem;}
[data-testid="stForm"], [data-testid="stExpander"] details {background: #fff;}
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
.numbers div {background: #fff; border: 1px solid #DCE1EE; border-radius: 14px;
              padding: 14px 16px; font-size: .92rem; line-height: 1.3;}
.numbers b {display: block; font-size: 2.3rem; font-weight: 800; line-height: 1.1;}

.bars {background: #fff; border: 1px solid #DCE1EE; border-radius: 14px; padding: 16px 20px;}
.bars div {display: grid; grid-template-columns: 15em 1fr 2em; gap: 14px; align-items: center;
           padding: 6px 0;}
.bars i {display: block; height: 10px; border-radius: 9px; background: #3346D3;}
.bars b {text-align: right;}

@media (max-width: 640px) {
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
        <h1>Catch a bad vendor before the first payment</h1>
        <p>Send in a vendor's details and three documents. You get a decision in seconds,
        the reason for it, and a reply ready to send.</p>
        <div class="track">{steps}<div>Decision</div></div></div>""")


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
        colour = COLOURS[key][0] if key else "#141B34"
        boxes += f'<div><b style="color:{colour}">{number}</b>{escape(label)}</div>'
    st.html(f'<div class="numbers">{boxes}</div>')


def bars(counts):
    """counts is a list of (label, number), biggest first."""
    biggest = counts[0][1]
    rows = "".join(f'<div><span>{escape(label)}</span>'
                   f'<span><i style="width:{100 * number / biggest:.0f}%"></i></span>'
                   f'<b>{number}</b></div>' for label, number in counts)
    st.html(f'<div class="bars">{rows}</div>')
