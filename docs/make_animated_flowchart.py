"""
Animated flowchart of how Days Apply prepares a job application.

Scores, model names and file names are taken from app.py itself. The CV,
company and emails shown are fictional demo data.

Render from the repository root:
    pip install -r requirements.txt manim
    manim -qh docs/make_animated_flowchart.py DaysApplyFlow

Manim writes the video to media/videos/make_animated_flowchart/1080p60/.
"""

import re
import sys
import unicodedata
from pathlib import Path

from manim import *

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
import app  # noqa: E402


# Colours and fonts
BG = "#F8F7F4"
INK = "#23272E"
GREY = "#6B7280"
LIGHT = "#D9DCE1"
PAPER = "#F3F4F6"
ACCENT = "#C56E33"
ACCENT_SOFT = "#FBF0E7"
DONE = "#5E8C6E"
DONE_SOFT = "#EDF3EF"
AI = "#7E6A98"
AI_SOFT = "#F1ECF6"
BLUE = "#4C6A92"
BLUE_SOFT = "#EAEFF5"
CODE_BG = "#2B2F36"
STATUS_COLOURS = {"Sent": "#DE9A3C", "Interview": "#4F9B78", "Rejected": "#C0524A",
                  "Offer received": "#16324F", "Pending": "#8CA9BF"}
FONT = "Inter"
MONO = "DejaVu Sans Mono"

# Demo data
COMPANY, ROLE = "Acme Power", "Electrical Engineer"
DEMO_EMAILS = [
    ("alerts@pnet.co.za", "New jobs matching Electrical Engineer"),
    ("noreply@careers24.com", "Job alert: Graduate Electrical Engineer"),
    ("lerato@gmail.com", "Notes from today's lecture"),
    ("hr@acmepower.example", "We're hiring: Protection Technologist"),
    ("news@shop.example", "Weekend sale on laptops"),
]
DEMO_TRACKER = {"Sent": 7, "Interview": 3, "Rejected": 2, "Offer received": 1, "Pending": 1}

# Layout
COLUMN_X = -4.55
BOX_W, BOX_H, BOX_GAP = 4.6, 0.66, 0.28
FIRST_BOX_Y = 2.32
PANEL_LEFT, PANEL_RIGHT, PANEL_TOP, PANEL_BOTTOM = -1.75, 6.85, 2.65, -3.8
PANEL_X = (PANEL_LEFT + PANEL_RIGHT) / 2


def slugify(value):
    """Same file name rule as slugify() in static/index.html."""
    plain = unicodedata.normalize("NFD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "_", plain).strip("_") or "doc"


def text(content, size=18, colour=INK, weight=NORMAL, font=FONT):
    return Text(content, font=font, font_size=size, color=colour, weight=weight)


def card(title, subtitle, colour, fill, width=2.6, height=0.95):
    frame = RoundedRectangle(corner_radius=0.16, width=width, height=height, fill_color=fill, fill_opacity=1,
                             stroke_color=colour, stroke_width=2)
    name = text(title, 18, INK, BOLD)
    if subtitle:
        content = VGroup(name, text(subtitle, 13, GREY)).arrange(DOWN, buff=0.08)
    else:
        content = VGroup(name)
    if content.width > width - 0.25:
        content.scale_to_fit_width(width - 0.25)
    return VGroup(frame, content.move_to(frame))


def elbow(start, end, colour=GREY):
    """Connector with right angles only: horizontal, vertical, horizontal."""
    start, end = np.array(start), np.array(end)
    mid_x = (start[0] + end[0]) / 2
    corners = [start, [mid_x, start[1], 0], [mid_x, end[1], 0], end - RIGHT * 0.1]
    path = VMobject(stroke_color=colour, stroke_width=2.5)
    path.set_points_as_corners([np.array(c, dtype=float) for c in corners])
    tip = Triangle(fill_color=colour, fill_opacity=1, stroke_width=0).scale(0.07).rotate(-PI / 2)
    tip.move_to(end - RIGHT * 0.06)
    return VGroup(path, tip)


def document(width=0.9, height=1.15, colour=INK, lines=6):
    """Small page icon with grey text bars."""
    page = RoundedRectangle(corner_radius=0.06, width=width, height=height, fill_color=WHITE, fill_opacity=1,
                            stroke_color=colour, stroke_width=2)
    bars = VGroup(*[Line(LEFT * width * (0.32 if k % 3 == 2 else 0.36), RIGHT * width * 0.36,
                         stroke_color=LIGHT, stroke_width=3) for k in range(lines)])
    bars.arrange(DOWN, buff=height / (lines + 2), aligned_edge=LEFT).move_to(page)
    return VGroup(page, bars)


class DaysApplyFlow(Scene):

    def construct(self):
        self.camera.background_color = BG
        self.build_layout()
        self.step_master_cv()
        self.step_posting()
        self.step_inbox()
        self.step_request()
        self.step_ai()
        self.step_answer()
        self.step_review()
        self.step_send()
        self.outro()

    # Flowchart boxes and the side panel

    def build_layout(self):
        title = text("How Days Apply prepares a job application", 34, weight=BOLD).move_to([0, 3.55, 0])
        subtitle = text("One master CV in, a targeted CV and cover letter out, and you approve every send", 18, GREY)
        subtitle.next_to(title, DOWN, buff=0.14)

        steps = [
            ("Master CV", "Uploaded once, kept on your disk"),
            ("Find a posting", "Paste, fetch a link or scan your inbox"),
            ("Local request", "Rules, CV and posting joined"),
            ("AI provider", "Gemini (free) or Claude (paid)"),
            ("Structured answer", "JSON with four fields"),
            ("Review and PDF", "You edit, the app lays out A4"),
            ("Send and track", "Your own email account, then tracker"),
        ]
        self.boxes, self.links = [], []
        for i, (name, detail) in enumerate(steps):
            y = FIRST_BOX_Y - i * (BOX_H + BOX_GAP)
            self.boxes.append(self.make_box(i + 1, name, detail, y))
        for upper, lower in zip(self.boxes, self.boxes[1:]):
            self.links.append(self.make_link(upper[0].get_bottom(), lower[0].get_top()))

        panel = RoundedRectangle(corner_radius=0.22, width=PANEL_RIGHT - PANEL_LEFT, height=PANEL_TOP - PANEL_BOTTOM,
                                 fill_color=WHITE, fill_opacity=1, stroke_color=LIGHT, stroke_width=1.5)
        panel.move_to([PANEL_X, (PANEL_TOP + PANEL_BOTTOM) / 2, 0])
        divider = Line([PANEL_LEFT + 0.25, -2.92, 0], [PANEL_RIGHT - 0.25, -2.92, 0], stroke_color=LIGHT,
                       stroke_width=1)
        self.tag, self.counter, self.caption = VMobject(), VMobject(), VMobject()

        self.play(FadeIn(title, shift=DOWN * 0.2), FadeIn(subtitle), run_time=1)
        self.play(LaggedStart(*[FadeIn(b, shift=RIGHT * 0.2) for b in self.boxes], lag_ratio=0.12),
                  LaggedStart(*[FadeIn(l) for l in self.links], lag_ratio=0.12),
                  FadeIn(panel), Create(divider), run_time=2)

    def make_box(self, number, name, detail, y):
        frame = RoundedRectangle(corner_radius=0.16, width=BOX_W, height=BOX_H, fill_color=WHITE,
                                 fill_opacity=1, stroke_color=LIGHT, stroke_width=1.5).move_to([COLUMN_X, y, 0])
        badge = Circle(radius=0.2, fill_color=LIGHT, fill_opacity=1, stroke_width=0)
        badge.move_to([COLUMN_X - BOX_W / 2 + 0.36, y, 0])
        digit = text(str(number), 17, WHITE, BOLD).move_to(badge)
        name_text = text(name, 19, INK, BOLD)
        name_text.move_to([0, y + 0.13, 0]).align_to(frame, LEFT).shift(RIGHT * 0.74)
        detail_text = text(detail, 14, GREY)
        detail_text.move_to([0, y - 0.15, 0]).align_to(name_text, LEFT)
        return VGroup(frame, badge, digit, name_text, detail_text)

    def make_link(self, start, end):
        tip = Triangle(fill_color=LIGHT, fill_opacity=1, stroke_width=0).scale(0.06).rotate(PI)
        tip.move_to(end + UP * 0.05)
        line = Line(start, end + UP * 0.08, stroke_color=LIGHT, stroke_width=2.5)
        return VGroup(line, tip)

    def box_style(self, index, state):
        frame, badge = self.boxes[index][0], self.boxes[index][1]
        stroke, fill = {"active": (ACCENT, ACCENT_SOFT), "done": (DONE, DONE_SOFT)}[state]
        return [frame.animate.set_stroke(stroke, width=2.5 if state == "active" else 1.5).set_fill(fill),
                badge.animate.set_fill(stroke)]

    def activate(self, index):
        """Pulse down the link into the next box and light it up."""
        if index > 0:
            self.play(*self.box_style(index - 1, "done"), run_time=0.4)
            line = self.links[index - 1][0]
            pulse = Dot(radius=0.07, color=ACCENT).move_to(line.get_start())
            self.add(pulse)
            self.play(MoveAlongPath(pulse, line), self.links[index - 1].animate.set_color(DONE), run_time=0.5)
            self.remove(pulse)
        self.play(*self.box_style(index, "active"), run_time=0.4)

    def set_panel(self, tag, caption, colour=ACCENT):
        new_tag = text(tag.upper(), 15, colour, BOLD).move_to([0, 2.32, 0]).align_to([PANEL_LEFT + 0.3, 0, 0], LEFT)
        new_caption = text(caption, 17, INK)
        if new_caption.width > PANEL_RIGHT - PANEL_LEFT - 0.6:
            # Split long captions into two centred lines
            words = caption.split()
            cut = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(caption) / 2))
            new_caption = VGroup(text(" ".join(words[:cut]), 17, INK), text(" ".join(words[cut:]), 17, INK))
            new_caption.arrange(DOWN, buff=0.1)
        new_caption.move_to([PANEL_X, -3.36, 0])
        self.play(FadeOut(self.tag), FadeOut(self.caption), FadeOut(self.counter), FadeIn(new_tag, shift=RIGHT * 0.1),
                  FadeIn(new_caption, shift=UP * 0.1), run_time=0.5)
        self.tag, self.caption, self.counter = new_tag, new_caption, VMobject()

    def set_counter(self, value, unit, colour=ACCENT):
        number = text(value, 30, colour, BOLD)
        label = text(unit, 15, GREY)
        new = VGroup(number, label).arrange(RIGHT, buff=0.12, aligned_edge=DOWN)
        new.move_to([0, 2.32, 0]).align_to([PANEL_RIGHT - 0.3, 0, 0], RIGHT)
        self.play(FadeOut(self.counter, shift=UP * 0.1), FadeIn(new, shift=UP * 0.1), run_time=0.4)
        self.counter = new

    def travel(self, path, mobject, run_time=0.9):
        """Move a small mobject along a connector path."""
        mobject.move_to(path.get_start())
        self.add(mobject)
        self.play(MoveAlongPath(mobject, path), run_time=run_time, rate_func=smooth)
        self.remove(mobject)

    def fade_out(self, *mobjects):
        self.play(*[FadeOut(m) for m in mobjects], run_time=0.5)

    # Steps

    def step_master_cv(self):
        self.activate(0)
        self.set_panel("Step 1  Master CV",
                       "Your full CV is uploaded once. Its text is read and saved in data.json, next to the app.")
        cv = document(1.0, 1.3, INK)
        cv_label = text("CV.pdf or CV.docx", 14, GREY).next_to(cv, DOWN, buff=0.15)
        source = VGroup(cv, cv_label).move_to([-0.35, 0.35, 0])
        reader = card("Text extraction", "pypdf or python-docx", BLUE, BLUE_SOFT, 2.5).move_to([2.55, 0.5, 0])
        store = card("data.json", "stays on your disk", DONE, DONE_SOFT, 2.2).move_to([5.45, 0.5, 0])
        a = elbow(cv.get_right() + RIGHT * 0.05 + UP * 0.15, reader.get_left())
        b = elbow(reader.get_right(), store.get_left())

        lines = VGroup(*[Rectangle(width=w, height=0.09, fill_color=LIGHT, fill_opacity=1, stroke_width=0)
                         for w in (2.6, 3.4, 3.0, 3.6, 2.2, 3.2)])
        lines.arrange(DOWN, buff=0.13, aligned_edge=LEFT).move_to([2.55, -1.5, 0])
        lines_label = text("extracted text, ready for every posting", 14, GREY).next_to(lines, UP, buff=0.18)

        self.play(FadeIn(source, shift=UP * 0.2), run_time=0.6)
        self.play(Create(a), FadeIn(reader), run_time=0.6)
        self.travel(a[0], document(0.32, 0.4, INK, 3))
        self.play(FadeIn(lines_label), LaggedStart(*[GrowFromEdge(l, LEFT) for l in lines], lag_ratio=0.15),
                  run_time=1.2)
        self.play(Create(b), FadeIn(store), run_time=0.6)
        self.travel(b[0], document(0.32, 0.4, DONE, 3))
        self.set_counter("1", "upload for every posting")
        self.wait(1.4)
        self.fade_out(source, reader, store, a, b, lines, lines_label)

    def step_posting(self):
        self.activate(1)
        self.set_panel("Step 2  Find a posting",
                       "Three ways in. Fetch reads the page only when the site's robots.txt allows it.")
        sources = [
            card("Paste", "copy the posting text", INK, PAPER, 2.5),
            card("Fetch a link", "robots.txt checked first", BLUE, BLUE_SOFT, 2.5),
            card("Scan your inbox", "IMAP, read only, last 14 days", AI, AI_SOFT, 2.5),
        ]
        for card_, y in zip(sources, (1.25, 0.0, -1.25)):
            card_.move_to([0.05, y, 0])
        target = card("Posting text", f"{ROLE}, {COMPANY}", ACCENT, ACCENT_SOFT, 2.6, 1.1).move_to([5.3, 0, 0])
        arrows = [elbow(s.get_right(), target.get_left() + UP * dy, GREY)
                  for s, dy in zip(sources, (0.25, 0.0, -0.25))]

        robots = VGroup(text("LinkedIn blocks automatic reading,", 13, GREY), text("so its postings are pasted", 13, GREY))
        robots.arrange(DOWN, buff=0.06).next_to(target, DOWN, buff=0.25)

        self.play(LaggedStart(*[FadeIn(s, shift=RIGHT * 0.2) for s in sources], lag_ratio=0.25), run_time=1.0)
        self.play(FadeIn(target), *[Create(a) for a in arrows], run_time=0.8)
        for arrow, colour in zip(arrows, (INK, BLUE, AI)):
            self.travel(arrow[0], document(0.28, 0.36, colour, 3), run_time=0.7)
        self.play(FadeIn(robots), run_time=0.4)
        self.set_counter("3", "ways in")
        self.wait(1.4)
        self.fade_out(*sources, *arrows, robots)
        self.posting = target

    def step_inbox(self):
        self.set_panel("Step 2  Inbox scan",
                       "Job-site sender +3, each job keyword +2. Emails scoring 3 or more become candidates, best 25 shown.",
                       AI)
        self.play(self.posting.animate.scale(0.8).move_to([5.45, -2.25, 0]), run_time=0.5)
        rows = VGroup()
        for n, (sender, subject) in enumerate(DEMO_EMAILS):
            score = app.score_email(sender, subject, "")
            kept = score >= 3
            y = 1.55 - n * 0.62
            frame = RoundedRectangle(corner_radius=0.1, width=6.6, height=0.5, fill_color=WHITE if kept else PAPER,
                                     fill_opacity=1, stroke_color=LIGHT, stroke_width=1).move_to([1.85, y, 0])
            info = VGroup(text(sender, 13, GREY), text(subject, 15, INK, BOLD)).arrange(RIGHT, buff=0.25)
            info.move_to(frame).align_to(frame, LEFT).shift(RIGHT * 0.2)
            badge = RoundedRectangle(corner_radius=0.12, width=0.62, height=0.32, stroke_width=0,
                                     fill_color=DONE if kept else LIGHT, fill_opacity=1)
            badge.move_to([PANEL_RIGHT - 0.55, y, 0])
            value = text(f"{score}", 15, WHITE if kept else GREY, BOLD).move_to(badge)
            rows.add(VGroup(frame, info, badge, value))
        self.play(LaggedStart(*[FadeIn(r, shift=DOWN * 0.1) for r in rows], lag_ratio=0.15), run_time=1.4)
        header = text("score", 13, GREY).next_to(rows[0][2], UP, buff=0.12)
        self.play(FadeIn(header), run_time=0.3)
        dropped = [r for r, (s, sub) in zip(rows, DEMO_EMAILS) if app.score_email(s, sub, "") < 3]
        self.play(*[r.animate.set_opacity(0.35) for r in dropped], run_time=0.6)
        self.set_counter(str(len(rows) - len(dropped)), f"of {len(rows)} kept", AI)
        self.wait(2)
        self.fade_out(rows, header)

    def step_request(self):
        self.activate(2)
        self.set_panel("Step 3  Local request",
                       "The local Flask server joins strict writing rules, your CV and the posting into one request.")
        parts = [
            ("Rules: never invent experience, titles, dates or degrees", ACCENT, ACCENT_SOFT),
            ("Master CV", INK, PAPER),
            ("Reference letter (optional)", GREY, PAPER),
            (f"Company and role: {COMPANY}, {ROLE}", BLUE, BLUE_SOFT),
            ("Posting text", ACCENT, ACCENT_SOFT),
        ]
        strips = VGroup()
        for label, colour, fill in parts:
            frame = RoundedRectangle(corner_radius=0.1, width=4.9, height=0.46, fill_color=fill, fill_opacity=1,
                                     stroke_color=colour, stroke_width=1.5)
            label_text = text(label, 14, INK)
            if label_text.width > frame.width - 0.3:
                label_text.scale_to_fit_width(frame.width - 0.3)
            strips.add(VGroup(frame, label_text.move_to(frame)))
        strips.arrange(DOWN, buff=0.14).move_to([0.95, 0.15, 0])
        envelope = card("Request", "sent from 127.0.0.1 only", AI, AI_SOFT, 2.3, 1.1).move_to([5.35, 0.15, 0])
        joint = elbow(strips.get_right(), envelope.get_left(), GREY)

        self.play(ReplacementTransform(self.posting, strips[4]), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(s, shift=RIGHT * 0.2) for s in strips[:4]], lag_ratio=0.2), run_time=1.2)
        self.play(Create(joint), FadeIn(envelope), run_time=0.6)
        self.play(strips.animate.scale(0.25).move_to(envelope).set_opacity(0), run_time=0.9)
        self.set_counter("5", "parts, one request")
        self.wait(1.2)
        self.fade_out(joint, envelope)
        self.remove(strips)

    def step_ai(self):
        self.activate(3)
        self.set_panel("Step 4  AI provider",
                       "The request goes from your computer to the provider chosen in Settings, with your own API key.")
        request = card("Request", "", AI, AI_SOFT, 1.8, 0.7).move_to([-0.35, 0, 0])
        gemini = card("Google Gemini", f"free tier, {app.GEMINI_MODEL}", BLUE, BLUE_SOFT, 3.0).move_to([4.6, 1.0, 0])
        claude = card("Anthropic Claude", f"paid, {app.ANTHROPIC_MODEL}", AI, AI_SOFT, 3.0).move_to([4.6, -1.0, 0])
        to_gemini = elbow(request.get_right(), gemini.get_left(), BLUE)
        to_claude = elbow(request.get_right(), claude.get_left(), AI)
        fallback = text(f"if the model name is retired (404), one retry with {app.GEMINI_MODEL_FALLBACK}", 13, GREY)
        fallback.next_to(gemini, UP, buff=0.12).align_to(gemini, RIGHT)

        self.play(FadeIn(request), run_time=0.4)
        self.play(Create(to_gemini), Create(to_claude), FadeIn(gemini), FadeIn(claude), run_time=0.8)
        self.travel(to_gemini[0], Dot(radius=0.08, color=BLUE), run_time=0.8)
        self.play(FadeIn(fallback), run_time=0.4)
        self.travel(to_claude[0], Dot(radius=0.08, color=AI), run_time=0.8)
        self.set_counter("2", "providers")
        self.wait(1.4)
        self.fade_out(request, gemini, claude, to_gemini, to_claude, fallback)

    def step_answer(self):
        self.activate(4)
        self.set_panel("Step 5  Structured answer",
                       "The model must reply with valid JSON only, so the app can place each part in its own editor.")
        json_lines = [
            "{",
            '  "key_requirements": ["PLC programming",',
            '      "Protection settings", "AutoCAD"],',
            '  "visa_restriction": "",',
            '  "targeted_cv": "Electrical engineering',
            '      graduate with ...",',
            '  "cover_letter": "Dear Hiring Manager,',
            '      I hope you are well ..."',
            "}",
        ]
        rows = VGroup(*[text(line.strip(), 13, "#E6E8EB", font=MONO) for line in json_lines])
        rows.arrange(DOWN, buff=0.1, aligned_edge=LEFT)
        # Pango drops leading spaces, so indent each row by hand
        char_width = text("M" * 10, 13, font=MONO).width / 10
        for row, line in zip(rows, json_lines):
            row.shift(RIGHT * char_width * (len(line) - len(line.lstrip())))
        frame = RoundedRectangle(corner_radius=0.16, width=rows.width + 0.5, height=rows.height + 0.45,
                                 fill_color=CODE_BG, fill_opacity=1, stroke_width=0)
        code = VGroup(frame, rows.move_to(frame))
        code.move_to([0, 0, 0]).align_to([PANEL_LEFT + 0.3, 0, 0], LEFT)

        notes = [
            ((1, 2), "5 to 8 key requirements"),
            ((3, 3), "filled when only citizens may apply"),
            ((4, 5), "profile + 5 to 8 strengths, 150 words"),
            ((6, 7), "letter for this role, 250 to 300 words"),
        ]
        labels = VGroup()
        for (first_row, last_row), note in notes:
            y = (rows[first_row].get_y() + rows[last_row].get_y()) / 2
            marker = Line([frame.get_right()[0] + 0.05, y, 0], [frame.get_right()[0] + 0.3, y, 0],
                          stroke_color=ACCENT, stroke_width=2)
            label = text(note, 13, INK).next_to(marker, RIGHT, buff=0.1)
            if label.get_right()[0] > PANEL_RIGHT - 0.2:
                label.scale_to_fit_width(PANEL_RIGHT - 0.2 - label.get_left()[0])
            labels.add(VGroup(marker, label))

        self.play(FadeIn(frame), run_time=0.4)
        self.play(LaggedStart(*[AddTextLetterByLetter(r, time_per_char=0.012) for r in rows], lag_ratio=0.6),
                  run_time=3.0)
        for label in labels:
            self.play(Create(label[0]), FadeIn(label[1], shift=RIGHT * 0.1), run_time=0.4)
        self.set_counter("4", "fields")
        self.wait(1.6)
        self.fade_out(code, labels)

    def step_review(self):
        self.activate(5)
        self.set_panel("Step 6  Review and PDF",
                       "You read and edit everything first. The app then lays out both documents as A4 PDFs with jsPDF.")
        cv = document(1.3, 1.7, INK, 8)
        letter = document(1.3, 1.7, INK, 8)
        cv_label = text("Targeted CV", 15, INK, BOLD).next_to(cv, DOWN, buff=0.12)
        letter_label = text("Cover letter", 15, INK, BOLD).next_to(letter, DOWN, buff=0.12)
        docs = VGroup(VGroup(cv, cv_label), VGroup(letter, letter_label)).arrange(RIGHT, buff=0.5)
        docs.move_to([-0.05, 0.25, 0])

        edited = cv[1][3]
        cursor = Line(UP * 0.1, DOWN * 0.1, stroke_color=ACCENT, stroke_width=3).next_to(edited, RIGHT, buff=0.03)

        name_cv = f"CV_{slugify(COMPANY)}_{slugify(ROLE)}.pdf"
        name_letter = f"CoverLetter_{slugify(COMPANY)}_{slugify(ROLE)}.pdf"
        pdfs = VGroup()
        for name in (name_cv, name_letter):
            icon = document(0.5, 0.65, ACCENT, 4)
            tag = Rectangle(width=0.42, height=0.18, fill_color=ACCENT, fill_opacity=1, stroke_width=0)
            tag.move_to(icon[0].get_bottom() + UP * 0.14)
            pdfs.add(VGroup(icon, tag, text("PDF", 9, WHITE, BOLD).move_to(tag), text(name, 11, INK)))
        for item in pdfs:
            item[3].next_to(item[0], RIGHT, buff=0.15)
        pdfs.arrange(DOWN, buff=0.35, aligned_edge=LEFT).move_to([0, 0.25, 0]).align_to([2.2, 0, 0], LEFT)
        arrow = elbow(docs.get_right() + RIGHT * 0.1, pdfs.get_left() - RIGHT * 0.1, GREY)

        self.play(FadeIn(docs, shift=UP * 0.2), run_time=0.6)
        self.play(FadeIn(cursor), run_time=0.2)
        self.play(edited.animate.set_stroke(ACCENT), cursor.animate.shift(LEFT * 0.4), run_time=0.6)
        self.play(cursor.animate.shift(RIGHT * 0.4), run_time=0.4)
        self.play(FadeOut(cursor), Create(arrow), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(p, shift=RIGHT * 0.2) for p in pdfs], lag_ratio=0.3), run_time=0.9)
        self.set_counter("2", "PDF files, A4")
        self.wait(1.4)
        self.fade_out(docs, arrow, *[p[3] for p in pdfs])
        self.pdfs = VGroup(*[VGroup(*p[:3]) for p in pdfs])

    def step_send(self):
        self.activate(6)
        self.set_panel("Step 7  Send and track",
                       "Sent from your own email account after you check it. The tracker then counts sends, replies and interviews.")
        mail = card("Your email account", "SMTP, port 587, app password", BLUE, BLUE_SOFT, 2.8).move_to([2.0, 0.9, 0])
        recipient = card("Recruiter", "address given in the posting", DONE, DONE_SOFT, 2.4).move_to([5.3, 0.9, 0])
        self.play(self.pdfs.animate.arrange(RIGHT, buff=0.2).move_to([-0.75, 0.9, 0]), run_time=0.5)
        first = elbow(self.pdfs.get_right() + RIGHT * 0.05, mail.get_left(), GREY)
        second = elbow(mail.get_right(), recipient.get_left(), GREY)
        self.play(Create(first), FadeIn(mail), run_time=0.6)
        envelope = VGroup(Rectangle(width=0.42, height=0.28, stroke_color=INK, stroke_width=2, fill_color=WHITE,
                                    fill_opacity=1))
        envelope.add(VMobject(stroke_color=INK, stroke_width=2).set_points_as_corners(
            [envelope[0].get_corner(UL), envelope[0].get_center() + DOWN * 0.03, envelope[0].get_corner(UR)]))
        self.travel(first[0], envelope.copy(), run_time=0.7)
        self.play(Create(second), FadeIn(recipient), run_time=0.6)
        self.travel(second[0], envelope.copy(), run_time=0.7)

        # Tracker with the README demo numbers
        total = sum(DEMO_TRACKER.values())
        replies = DEMO_TRACKER["Interview"] + DEMO_TRACKER["Offer received"] + DEMO_TRACKER["Rejected"]
        bars = VGroup()
        for n, (status, count) in enumerate(DEMO_TRACKER.items()):
            y = -0.35 - n * 0.36
            label = text(status, 14, INK).move_to([0.0, y, 0], aligned_edge=RIGHT).shift(RIGHT * 0.9)
            bar = Rectangle(width=0.38 * count, height=0.22, fill_color=STATUS_COLOURS[status], fill_opacity=0.9,
                            stroke_width=0).move_to([1.1, y, 0], aligned_edge=LEFT)
            value = text(str(count), 14, GREY, BOLD).next_to(bar, RIGHT, buff=0.1)
            bars.add(VGroup(label, bar, value))
        title = text("Tracker", 15, GREY, BOLD).next_to(bars, UP, buff=0.15).align_to(bars, LEFT)
        summary = VGroup(
            VGroup(text(str(total), 26, DONE, BOLD), text("applications sent", 15, INK)),
            VGroup(text(str(replies), 26, DONE, BOLD), text("replies received", 15, INK)),
            VGroup(text(str(DEMO_TRACKER["Interview"]), 26, DONE, BOLD), text("interviews", 15, INK)),
        )
        for row in summary:
            row.arrange(RIGHT, buff=0.15, aligned_edge=DOWN)
        summary.arrange(DOWN, buff=0.18, aligned_edge=LEFT).move_to([0, -1.05, 0]).align_to([4.55, 0, 0], LEFT)
        self.play(FadeIn(title), LaggedStart(*[GrowFromEdge(b, LEFT) for b in bars], lag_ratio=0.15), run_time=1.2)
        self.play(LaggedStart(*[FadeIn(r, shift=UP * 0.1) for r in summary], lag_ratio=0.3), run_time=0.9)
        self.set_counter(str(total), "applications in one place", DONE)
        self.wait(2)
        self.fade_out(self.pdfs, first, second, mail, recipient, bars, title, summary)

    def outro(self):
        self.play(*self.box_style(6, "done"), run_time=0.4)
        self.set_panel("Days Apply", "Download and build it: github.com/johnnybmgz-glitch/days-apply", DONE)
        points = VGroup(
            text("Nothing is ever submitted automatically", 22, INK, BOLD),
            text("Your CV and keys stay in two local files", 22, INK, BOLD),
            text("Every document uses only facts from your CV", 22, INK, BOLD),
        ).arrange(DOWN, buff=0.38, aligned_edge=LEFT).move_to([PANEL_X + 0.25, -0.35, 0])
        ticks = VGroup(*[Circle(radius=0.13, fill_color=DONE, fill_opacity=1, stroke_width=0).next_to(p, LEFT, buff=0.2)
                         for p in points])
        self.play(FadeOut(self.counter), LaggedStart(*[FadeIn(VGroup(t, p), shift=RIGHT * 0.15)
                                                       for t, p in zip(ticks, points)], lag_ratio=0.3), run_time=1.4)
        self.wait(3)
