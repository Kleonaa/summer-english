from pathlib import Path
import html
import re


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "week1.html"


ICONS = {
    "Shark Scanner": "🔍",
    "Evidence Hunt": "🕵",
    "Draw and Label": "🎨",
    "Mood Meter": "⚡",
    "Detective Notes": "✏",
    "Word Detector": "🔎",
    "Invent a Creature": "✨",
    "Space Word Hunt": "🚀",
    "Stronger Picture": "⭐",
    "Speech Bubbles": "💬",
    "Explorer Checklist": "✅",
    "True or False?": "☑",
    "Explorer's Advice": "!",
    "Cave Map": "🗺",
    "Guest Finder": "🔍",
    "Best Room": "🏨",
    "Fact Card": "★",
    "Award Words": "🏅",
    "Pick the Winner": "⭐",
    "Comic Strip": "🎨",
}

WOW_FACTS = [
    "Shark skin can feel rough, almost like sandpaper.",
    "Whippets are built for speed, but many also love a very serious nap.",
    "Lava is melted rock from deep inside Earth.",
    "On the Moon, footprints can last for ages because there is no wind or rain.",
    "Echoes can make tiny sounds seem enormous.",
    "Elephant shrews are small mammals with quick feet and pointy noses.",
    "One strong adjective can change the whole mood of a sentence.",
]


def parse_day(path):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    title = lines[0].lstrip("# ").strip()
    sections = {}
    current = None
    buf = []
    for line in lines[1:]:
        if line.startswith("## "):
            if current:
                sections[current] = "\n".join(buf).strip()
            current = line[3:].strip()
            buf = []
        elif current:
            buf.append(line)
    if current:
        sections[current] = "\n".join(buf).strip()

    activities = []
    raw = sections.get("Activities", "")
    current_title = None
    buf = []
    for line in raw.splitlines():
        if line.startswith("### "):
            if current_title:
                activities.append((current_title, "\n".join(buf).strip()))
            current_title = line[4:].strip()
            buf = []
        else:
            buf.append(line)
    if current_title:
        activities.append((current_title, "\n".join(buf).strip()))

    return {
        "title": title,
        "mission": sections.get("Mission Focus", ""),
        "read": sections.get("Read", ""),
        "activities": activities,
    }


def blocks(text):
    return [b.strip() for b in text.split("\n\n") if b.strip()]


def md_inline(text):
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    return text


def story_html(read_text):
    out = ['<section class="story">']
    for block in blocks(read_text):
        tag = "p"
        cls = ""
        if block.startswith("**") and block.endswith("**"):
            tag = "h2"
            block = block.strip("*")
            cls = ' class="story-subtitle"'
        out.append(f"<{tag}{cls}>{md_inline(block)}</{tag}>")
    out.append("</section>")
    return "\n".join(out)


def line_html(text):
    text = text.strip()
    if not text:
        return ""
    if set(text) <= {"_"}:
        return '<div class="write-line"></div>'
    numbered_blank = re.match(r"^(\d+\.)\s+_{5,}$", text)
    if numbered_blank:
        return '<div class="numbered-line"><span></span></div>'
    if "____" in text:
        safe = html.escape(text)
        safe = re.sub(r"_{5,}", '<span class="inline-line"></span>', safe)
        return f"<p>{safe}</p>"
    if text.startswith("□"):
        return f'<p class="checkline"><span>□</span>{html.escape(text[1:].strip())}</p>'
    if re.match(r"^[AB] □", text):
        return f'<p class="choice">{html.escape(text)}</p>'
    if text.startswith("+") or text.startswith("|"):
        return ""
    return f"<p>{md_inline(text)}</p>"


def evidence_html(lines):
    out = []
    if lines and lines[0].strip().upper() == "FIND THE CLUES":
        clue_lines = [l for l in lines[1:] if l and not set(l) <= {"_"}]
        out.append('<div class="clues clues-full">')
        for i in range(0, len(clue_lines), 2):
            label = clue_lines[i]
            question = clue_lines[i + 1] if i + 1 < len(clue_lines) else ""
            out.append(
                '<div class="clue clue-full">'
                f'<strong>{md_inline(label)}</strong>'
                f'<p>{md_inline(question)}</p>'
                '<span></span>'
                '</div>'
            )
        out.append("</div>")
        return "\n".join(out)
    prompts = [l for l in lines[1:] if l and "____" not in l]
    out.append('<div class="clues">')
    for prompt in prompts:
        out.append(f'<div class="clue"><span>{clue_label(prompt)}</span><span></span></div>')
    out.append("</div>")
    return "\n".join(out)


def clue_label(prompt):
    text = prompt.strip().rstrip(":?")
    replacements = {
        "The shark is hard to notice": "🦈 Hard to notice",
        "The shark is good at hunting": "🦈 Good hunter",
        "The deep ocean has unusual animals": "🦈 Strange animals",
        "The whippet does not trust human detective skills": "🐾 Human detectives?",
        "The hole under the shed seems mysterious": "🐾 Mysterious hole",
        "The whippet plans to investigate again tomorrow": "🐾 Coming back",
        "The base is not very safe": "🌋 Not safe",
        "The robot notices problems": "🤖 Problem spotted",
        "Which part of the story made you laugh or smile": "😄 Funny bit",
    }
    return html.escape(replacements.get(text, text))


def true_false_html(lines):
    statements = [l.replace("______", "").strip() for l in lines[1:] if "______" in l]
    out = [f"<p>{md_inline(lines[0])}</p>" if lines else ""]
    out.append('<table class="tf"><thead><tr><th>Statement</th><th>T</th><th>F</th></tr></thead><tbody>')
    for statement in statements:
        out.append(
            "<tr>"
            f"<td>{html.escape(statement)}</td><td>□</td><td>□</td>"
            "</tr>"
            '<tr class="evidence"><td colspan="3">Evidence: <span></span></td></tr>'
        )
    out.append("</tbody></table>")
    return "\n".join(out)


def matching_html(lines):
    intro = lines[0] if lines else ""
    pairs = [l for l in lines[1:] if l and "Underline" not in l]
    out = [f"<p>{md_inline(intro)}</p>", '<div class="match-grid">']
    for pair in pairs:
        parts = re.split(r"\s{2,}", pair)
        left = parts[0].strip()
        right = parts[-1].strip() if len(parts) > 1 else ""
        out.append(f"<span>{html.escape(left)}</span><span class='arrow'>→</span><span>{html.escape(right)}</span>")
    out.append("</div>")
    for line in lines:
        if "Underline" in line:
            out.append(f"<p>{md_inline(line)}</p>")
    return "\n".join(out)


def fact_card_html(lines):
    return """
<p>Make a fact card for one guest at the Weird Animal Hotel.</p>
<div class="trading-card">
  <div class="card-name">Name: <span></span></div>
  <div class="card-picture">Picture</div>
  <div class="card-feature"><strong>Special feature</strong><span></span></div>
  <div class="card-warning"><strong>Warning</strong><span></span></div>
  <div class="card-words"><strong>Interesting words</strong><span></span></div>
</div>
""".strip()


def speech_html(lines):
    body = "\n".join(line_html(l) for l in lines if "____" not in l)
    return body + """
<div class="bubble-row">
  <div><strong>Robot</strong><div class="bubble"></div></div>
  <div><strong>Astronaut</strong><div class="bubble"></div></div>
</div>
""".strip()


def comic_html(lines):
    body = "\n".join(line_html(l) for l in lines if l not in {"Beginning", "Middle", "End"})
    return body + """
<div class="comic-grid">
  <div><strong>Beginning</strong></div>
  <div><strong>Middle</strong></div>
  <div><strong>End</strong></div>
</div>
""".strip()


def advice_html(lines):
    intro = line_html(lines[0]) if lines else ""
    return intro + """
<div class="advice-lines">
  <div><span>Never</span><span></span></div>
  <div><span>because</span><span></span></div>
</div>
""".strip()


def activity_html(title, body, index, is_final=False):
    lines = [l.strip() for l in body.splitlines() if l.strip()]
    label = "Creative activity" if is_final else ["Mini challenge", "Discovery", "Tiny challenge", "Bonus spark"][min(index, 3)]
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if title == "Evidence Hunt":
        content = evidence_html(lines)
    elif title == "True or False?":
        content = true_false_html(lines)
    elif title == "Best Room":
        content = matching_html(lines)
    elif title == "Fact Card":
        content = fact_card_html(lines)
    elif title == "Speech Bubbles":
        content = speech_html(lines)
    elif title == "Comic Strip":
        content = comic_html(lines)
    elif title == "Explorer's Advice":
        content = advice_html(lines)
    elif title in {"Draw and Label", "Cave Map"}:
        content = "\n".join(line_html(l) for l in lines if "____" not in l) + '<div class="open-draw"></div>'
    elif title == "Invent a Creature":
        content = "\n".join(line_html(l) for l in lines) + '<div class="open-doodle"></div>'
    else:
        content = "\n".join(line_html(l) for l in lines)
    if title == "Evidence Hunt":
        heading = "🕵 FIND THE CLUES" if lines and lines[0].strip().upper() == "FIND THE CLUES" else "🕵 CLUES"
        label_html = ""
    else:
        heading = f"{ICONS.get(title, '✦')} {html.escape(title)}"
        label_html = f'<div class="activity-label">{label}</div>'
    return f"""
<section class="activity activity-{index + 1} activity-{slug}">
  {label_html}
  <h3>{heading}</h3>
  {content}
</section>
""".strip()


def day_html(day, index):
    activities = day["activities"]
    if len(activities) > 3:
        mini_items = activities[:-2]
        creative_items = activities[-2:]
        creative_zone_class = "creative-zone multi-creative"
    else:
        mini_items = activities[:-1]
        creative_items = activities[-1:]
        creative_zone_class = "creative-zone"
    mini_acts = "\n".join(activity_html(title, body, i, False) for i, (title, body) in enumerate(mini_items))
    creative = "\n".join(
        activity_html(title, body, len(mini_items) + i, i == len(creative_items) - 1)
        for i, (title, body) in enumerate(creative_items)
    )
    return f"""
<article class="page page-{index + 1}">
  <header>
    <p class="series">Summer English Adventure</p>
    <h1>{html.escape(day["title"])}</h1>
    <p class="mission"><strong>Mission Focus:</strong> {html.escape(day["mission"])}</p>
  </header>
  <div class="magazine-layout">
    {story_html(day["read"])}
    <aside class="wow"><strong>WOW!</strong><span>{html.escape(WOW_FACTS[index])}</span></aside>
    <div class="mini-zone">
      {mini_acts}
    </div>
    <div class="{creative_zone_class}">
      {creative}
    </div>
  </div>
</article>
""".strip()


CSS = """
@page {
  size: Letter;
  margin: 0;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: Arial, Helvetica, sans-serif;
  color: #000;
  background: #ececec;
}

.page {
  width: 8.5in;
  height: 11in;
  margin: 0 auto 20px;
  padding: 0.42in 0.52in 0.48in;
  background: #fff;
  page-break-after: always;
  position: relative;
  overflow: hidden;
}

.page::before {
  content: "";
  position: absolute;
  right: 0.22in;
  top: 0.2in;
  width: 1.25in;
  height: 1.25in;
  border-radius: 50%;
  border: 2px dashed #111;
  opacity: 0.12;
  pointer-events: none;
}

header {
  min-height: 0.78in;
  position: relative;
  z-index: 1;
}

.series {
  margin: 0 0 4px;
  font-size: 9.2pt;
  letter-spacing: 0;
  text-transform: uppercase;
  font-weight: 700;
  color: #555;
}

h1 {
  font-size: 22.5pt;
  line-height: 1.03;
  margin: 0 0 6px;
}

.mission {
  margin: 0;
  max-width: 6.4in;
  font-size: 10.2pt;
  line-height: 1.25;
  color: #444;
}

.magazine-layout {
  height: 9.18in;
  display: grid;
  grid-template-columns: 5.25in 1.92in;
  grid-template-rows: 4.42in 4.51in;
  column-gap: 0.2in;
  row-gap: 0.25in;
  position: relative;
  z-index: 1;
}

.story {
  grid-column: 1;
  grid-row: 1;
  padding: 0 0.06in 0 0.18in;
  border-left: 5px solid #111;
  max-width: 5.25in;
  overflow: hidden;
}

.story::before {
  content: "READ";
  display: inline-block;
  margin: 0 0 0.05in -0.18in;
  padding: 0.02in 0.08in;
  background: #111;
  color: #fff;
  font-size: 9pt;
  font-weight: 800;
  letter-spacing: 0;
}

.story p,
.story h2 {
  font-size: 10.85pt;
  line-height: 1.16;
  margin: 0 0 6px;
  max-width: none;
}

.story h2 {
  font-size: 11.7pt;
  line-height: 1.2;
  margin-bottom: 6px;
  break-after: avoid;
}

.wow {
  grid-column: 2;
  grid-row: 2;
  align-self: start;
  justify-self: end;
  width: 1.92in;
  min-height: 0.98in;
  padding: 0.1in 0.12in;
  border: 3px solid #111;
  transform: rotate(1deg);
  background: #fff7cc;
  box-shadow: 0.07in 0.07in 0 #111;
  z-index: 4;
}

.wow strong {
  display: block;
  font-size: 18pt;
  line-height: 0.95;
  margin-bottom: 0.05in;
}

.wow span {
  display: block;
  font-size: 10.4pt;
  line-height: 1.22;
  font-weight: 700;
}

.mini-zone {
  grid-column: 2;
  grid-row: 1;
  align-self: start;
  display: grid;
  gap: 0.1in;
  padding-bottom: 0.02in;
}

.creative-zone {
  grid-column: 1 / -1;
  grid-row: 2;
  min-height: 4.51in;
  position: relative;
}

.creative-zone::before {
  content: "";
  position: absolute;
  left: -0.1in;
  right: -0.02in;
  top: 0;
  border-top: 2px solid #111;
  opacity: 0.75;
}

.activity {
  position: relative;
  padding: 0;
  break-inside: avoid;
  page-break-inside: avoid;
}

.mini-zone .activity + .activity::before {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  top: -0.055in;
  border-top: 1.5px dotted #777;
}

.activity-label {
  display: inline-block;
  margin: 0 0 0.04in;
  font-size: 8.2pt;
  line-height: 1;
  text-transform: uppercase;
  font-weight: 900;
  letter-spacing: 0;
  color: #555;
}

.activity h3 {
  font-size: 13pt;
  line-height: 1.05;
  margin: 0 0 0.06in;
}

.mini-zone .activity h3 {
  font-size: 12.1pt;
  margin-bottom: 0.035in;
}

.creative-zone .activity {
  height: 100%;
  padding-top: 0.16in;
}

.creative-zone.multi-creative {
  display: grid;
  grid-template-rows: auto 1fr;
  gap: 0.12in;
}

.creative-zone.multi-creative .activity {
  height: auto;
}

.creative-zone.multi-creative .activity + .activity {
  border-top: 1.5px dotted #777;
  padding-top: 0.1in;
}

.creative-zone.multi-creative .activity-explorer-s-advice h3 {
  font-size: 15pt;
  margin-bottom: 0.04in;
}

.creative-zone.multi-creative .activity-explorer-s-advice p {
  font-size: 11.5pt;
  margin-bottom: 0.04in;
}

.creative-zone.multi-creative .advice-lines {
  grid-template-columns: 1fr 1fr;
  gap: 0.18in;
  margin-top: 0.03in;
}

.creative-zone.multi-creative .advice-lines div {
  grid-template-columns: 0.7in 1fr;
  font-size: 11pt;
}

.creative-zone.multi-creative .activity-cave-map h3 {
  font-size: 18pt;
  margin-bottom: 0.06in;
}

.creative-zone.multi-creative .activity-cave-map p {
  font-size: 11.7pt;
  line-height: 1.18;
  margin-bottom: 0.04in;
}

.creative-zone.multi-creative .activity-cave-map .open-draw {
  height: 1.55in;
  margin-top: 0.06in;
}

.creative-zone .activity-label {
  font-size: 9.5pt;
  color: #000;
  border-bottom: 2px solid #111;
}

.creative-zone .activity h3 {
  font-size: 21pt;
  line-height: 1.02;
  margin-bottom: 0.1in;
}

.activity p,
.activity li,
.activity td,
.activity th {
  font-size: 10.2pt;
  line-height: 1.2;
}

.mini-zone .activity p,
.mini-zone .activity li,
.mini-zone .activity td,
.mini-zone .activity th {
  font-size: 9.6pt;
  line-height: 1.15;
}

.activity p {
  margin: 0 0 0.07in;
}

.mini-zone .activity p {
  margin-bottom: 0.04in;
}

.creative-zone .activity p,
.creative-zone .activity li {
  font-size: 13.2pt;
  line-height: 1.28;
  max-width: 5.15in;
}

.checkline {
  display: grid;
  grid-template-columns: 0.2in 1fr;
  gap: 0.04in;
  margin-bottom: 0.07in !important;
}

.choice {
  margin-bottom: 0.06in !important;
}

.write-line,
.inline-line,
.evidence-row span:last-child,
.trading-card span {
  border-bottom: 1.7px solid #111;
}

.write-line {
  width: 100%;
  height: 0.22in;
  margin: 0 0 0.08in;
}

.creative-zone .write-line {
  width: 5.8in;
  height: 0.34in;
  margin-bottom: 0.14in;
}

.numbered-line {
  width: 5.2in;
  margin: 0.14in 0 0.18in;
}

.numbered-line span {
  display: block;
  border-bottom: 2px solid #111;
  height: 0.34in;
}

.activity-detective-notes {
  max-width: 5.35in;
}

.activity-detective-notes h3 {
  margin-bottom: 0.14in;
}

.activity-detective-notes p {
  max-width: 5.25in !important;
}

.advice-lines {
  display: grid;
  gap: 0.08in;
  margin-top: 0.06in;
}

.advice-lines div {
  display: grid;
  grid-template-columns: 0.62in 1fr;
  gap: 0.06in;
  align-items: end;
  font-size: 9pt;
  font-weight: 800;
  line-height: 1;
}

.advice-lines span:last-child {
  height: 0.2in;
  border-bottom: 1.7px solid #111;
}

.inline-line {
  display: inline-block;
  width: 1.35in;
  height: 0.16in;
}

.clues {
  display: grid;
  gap: 0.08in;
}

.clue {
  display: grid;
  grid-template-columns: 1fr;
  gap: 0.03in;
  align-items: end;
  font-size: 10.8pt;
  line-height: 1.1;
  font-weight: 700;
}

.clue span:last-child {
  border-bottom: 1.7px solid #111;
  height: 0.2in;
}

.clues-full {
  gap: 0.1in;
}

.clue-full {
  display: block;
}

.clue-full strong {
  display: block;
  font-size: 10.1pt;
  line-height: 1.05;
  margin-bottom: 0.03in;
}

.clue-full p {
  font-size: 8.6pt !important;
  line-height: 1.12 !important;
  margin-bottom: 0.025in !important;
}

.clue-full span:last-child {
  display: block;
  height: 0.18in;
}

.open-draw,
.open-doodle {
  height: 2.62in;
  margin-top: 0.12in;
  background: repeating-linear-gradient(
    0deg,
    transparent 0,
    transparent 0.42in,
    rgba(0, 0, 0, 0.10) 0.43in
  );
}

.open-doodle {
  height: 2.05in;
}

.activity-draw-and-label .open-draw,
.activity-cave-map .open-draw {
  background: none;
}

.tf {
  width: 100%;
  border-collapse: collapse;
  margin-top: 0.06in;
}

.tf th {
  text-align: left;
  border-bottom: 1.8px solid #111;
  padding: 0.04in;
  font-size: 9.8pt;
}

.tf th:nth-child(2),
.tf th:nth-child(3),
.tf td:nth-child(2),
.tf td:nth-child(3) {
  text-align: center;
  width: 0.24in;
}

.tf td {
  padding: 0.04in;
  border-bottom: 1px solid #bbb;
  vertical-align: middle;
  font-size: 9.6pt;
}

.tf .evidence td {
  font-size: 8.8pt;
  padding: 0.03in 0.04in 0.05in;
}

.tf .evidence span {
  display: inline-block;
  width: 1.0in;
  border-bottom: 1.4px solid #111;
}

.mini-zone .tf .evidence {
  display: none;
}

.mini-zone .tf th,
.mini-zone .tf td {
  font-size: 8.4pt;
  padding: 0.028in;
}

.creative-zone .tf th {
  font-size: 12.5pt;
}

.creative-zone .tf td {
  font-size: 12.4pt;
  padding: 0.08in;
}

.creative-zone .tf .evidence span {
  width: 5.2in;
}

.match-grid {
  display: grid;
  grid-template-columns: 0.78in 0.24in 0.86in;
  gap: 0.04in;
  align-items: center;
  margin: 0.05in 0 0.08in;
  font-size: 9pt;
  line-height: 1.2;
}

.arrow {
  text-align: center;
  font-weight: 800;
}

.trading-card {
  width: 6.5in;
  min-height: 3.0in;
  display: grid;
  grid-template-columns: 2.55in 1fr;
  grid-template-rows: 0.45in 0.99in 0.99in 0.57in;
  border: 3px solid #111;
  margin: 0.12in 0 0;
  transform: rotate(-0.6deg);
}

.trading-card > div {
  padding: 0.08in;
  border: 1.5px solid #111;
  font-size: 12.5pt;
}

.card-feature {
  padding-top: 0.16in !important;
  position: relative;
  overflow: hidden;
}

.card-feature::before {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  top: 0.14in;
  height: 0.28in;
  background: #fff;
  z-index: 0;
}

.card-name,
.card-words {
  grid-column: 1 / 3;
}

.card-picture {
  grid-row: 2 / 4;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  font-weight: 800;
  background: #f5f5f5;
}

.trading-card span {
  display: block;
  width: 100%;
  height: 0.28in;
  margin-top: 0.1in;
}

.card-feature strong,
.card-warning strong,
.card-words strong {
  display: inline-block;
  background: #fff;
  padding-right: 0.05in;
  position: relative;
  z-index: 1;
  margin-bottom: 0.08in;
}

.card-feature span,
.card-warning span {
  margin-top: 0.18in;
}

.card-feature strong {
  display: block;
  width: 100%;
  margin-left: -0.03in;
  padding-left: 0.06in;
}

.card-words span {
  display: none;
}

.bubble-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.42in;
  text-align: center;
  margin-top: 0.18in;
}

.bubble {
  width: 3.0in;
  height: 1.35in;
  border: 2.5px solid #111;
  border-radius: 22px;
  margin: 0.12in auto 0;
  position: relative;
}

.bubble::after {
  content: "";
  position: absolute;
  left: 0.35in;
  bottom: -0.23in;
  width: 0.35in;
  height: 0.35in;
  border-left: 2.5px solid #111;
  border-bottom: 2.5px solid #111;
  transform: skew(-25deg) rotate(-20deg);
  background: white;
}

.comic-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.12in;
  margin-top: 0.14in;
}

.comic-grid > div {
  min-height: 2.85in;
  border: 2.5px solid #111;
  padding: 0.1in;
  font-size: 13pt;
  background: #fff;
}

.page-4 .mini-zone,
.page-5 .mini-zone {
  gap: 0.07in;
}

.page-5 .magazine-layout {
  grid-template-rows: 3.9in 5.03in;
}

.page-5 .activity p,
.page-5 .activity td,
.page-5 .activity th {
  font-size: 8.25pt;
  line-height: 1.08;
}

.page-5 .tf .evidence span {
  width: 0.9in;
}

.page-5 .activity h3 {
  font-size: 10.8pt;
}

.page-5 .activity-label {
  font-size: 6.8pt;
}

.page-5 .wow {
  margin-top: 1.34in;
}

.page-5 .creative-zone.multi-creative .activity-cave-map .open-draw {
  height: 2.05in;
}

.page-3 .open-doodle {
  height: 1.05in;
}

@media print {
  body {
    background: white;
  }

  .page {
    margin: 0;
  }
}
"""


def main():
    days = [parse_day(ROOT / "week1" / f"day{i:02d}.md") for i in range(1, 8)]
    body = "\n".join(day_html(day, i) for i, day in enumerate(days))
    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Summer English Adventure - Week 1</title>
  <style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html_doc, encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
