"""
Generate a beginner-friendly, talkable English + clean technical PDF
walking through the complete end-to-end working of MatchIQ.
"""
import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable, PageBreak
)
from reportlab.pdfgen import canvas


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            super().showPage()
        super().save()

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8.5)
        self.setFillColor(colors.HexColor("#64748B"))

        if self._pageNumber > 1:
            self.drawString(50, 758, "MatchIQ — Complete Beginner-Friendly Working Guide")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(50, 750, 562, 750)

        self.drawRightString(562, 34, f"Page {self._pageNumber} of {page_count}")
        self.drawString(50, 34, "MatchIQ Project Walkthrough — Plain English + Technical Precision")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(50, 45, 562, 45)
        self.restoreState()


def callout_box(html_text, bg="#F8FAFC", border="#CBD5E1", style=None):
    tbl = Table([[Paragraph(html_text, style)]], colWidths=[512])
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor(bg)),
        ('BOX', (0, 0), (-1, -1), 0.9, colors.HexColor(border)),
        ('PADDING', (0, 0), (-1, -1), 8.5),
    ]))
    return tbl


def styled_table(rows, col_widths):
    tbl = Table(rows, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 5.5),
    ]))
    return tbl


def create_pdf(output_filename=None):
    if output_filename is None:
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        output_filename = os.path.join(repo_root, "MatchIQ_Easy_Full_Working.pdf")

    doc = SimpleDocTemplate(
        output_filename,
        pagesize=letter,
        leftMargin=50,
        rightMargin=50,
        topMargin=52,
        bottomMargin=52
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=21, leading=25,
        textColor=colors.HexColor("#0F172A"), spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        'DocSubTitle', parent=styles['Normal'],
        fontName='Helvetica', fontSize=10.8, leading=14.5,
        textColor=colors.HexColor("#2563EB"), spaceAfter=10
    )
    h1_style = ParagraphStyle(
        'H1', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=13.5, leading=17.5,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=10, spaceAfter=5, keepWithNext=True
    )
    h2_style = ParagraphStyle(
        'H2', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=10.8, leading=14,
        textColor=colors.HexColor("#0369A1"),
        spaceBefore=7, spaceAfter=3, keepWithNext=True
    )
    body_style = ParagraphStyle(
        'Body', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9.4, leading=13.6,
        textColor=colors.HexColor("#334155"), spaceAfter=5
    )
    bullet_style = ParagraphStyle(
        'Bullet', parent=body_style,
        leftIndent=14, firstLineIndent=-9, spaceAfter=3
    )
    callout_style = ParagraphStyle(
        'Callout', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9.2, leading=13.4,
        textColor=colors.HexColor("#1E293B")
    )
    th_style = ParagraphStyle(
        'TH', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=8.4, leading=11,
        textColor=colors.white
    )
    td_style = ParagraphStyle(
        'TD', parent=styles['Normal'],
        fontName='Helvetica', fontSize=8.5, leading=11.5,
        textColor=colors.HexColor("#1E293B")
    )
    td_bold = ParagraphStyle(
        'TDBold', parent=td_style,
        fontName='Helvetica-Bold', textColor=colors.HexColor("#0F172A")
    )

    story = []

    # Cover
    story.append(Paragraph("How MatchIQ Works — Complete Easy Walkthrough", title_style))
    story.append(Paragraph("Spoken English Intuition Paired With Clean Technical Terms (Upload to Merged Export)", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2563EB"), spaceAfter=9))

    # Section 1: The Problem
    story.append(Paragraph("1. First: What Problem Are We Solving? (In Everyday Words)", h1_style))
    story.append(Paragraph(
        "Imagine a company or hospital has two separate customer spreadsheets—<b>Sheet A</b> (from an old billing system) and <b>Sheet B</b> "
        "(from a new mobile app). Both sheets list roughly the same real people, <b>but messy real-world data gets in the way</b>:",
        body_style
    ))
    story.append(Paragraph("• <b>Typos &amp; abbreviations:</b> <i>Rahul Kumar</i> in Sheet A vs <i>R. Kumaar</i> in Sheet B.", bullet_style))
    story.append(Paragraph("• <b>City renames &amp; phone formats:</b> <i>Bangalore</i> vs <i>Bengaluru</i>; <i>9876543210</i> vs <i>+91 98765-43210</i>; <i>MG Rd</i> vs <i>Mahatma Gandhi Road</i>.", bullet_style))
    story.append(Paragraph("• <b>Missing data &amp; different column titles:</b> Sheet A forgot the phone number, or calls it <i>Mobile_No</i> while Sheet B splits <i>given_name</i> and <i>surname</i>.", bullet_style))

    story.append(Spacer(1, 4))
    story.append(callout_box(
        "<b>Why normal tools fail:</b> A standard <b>SQL JOIN</b> needs character-for-character equality—one typo breaks it. Using an <b>LLM (like ChatGPT)</b> on two 5,000-row sheets requires checking <b>25 million pairs</b>, which leaks private customer info (PII) to external APIs, costs a fortune, and runs too slowly.<br/><br/>"
        "<b>What MatchIQ does:</b> It solves this <b>Entity Resolution (Record Linkage)</b> problem <b>100% locally</b> in seconds—finding who matches whom, assigning honest confidence scores (0%–100%), separating borderline cases for human review, and exporting one merged CSV.",
        bg="#EFF6FF", border="#93C5FD", style=callout_style
    ))

    # Section 2: 3 Parts
    story.append(Paragraph("2. The 3 Parts of the Software (How Everything Connects)", h1_style))
    story.append(Paragraph("Picture MatchIQ as three clean layers that each handle one clear responsibility:", body_style))

    parts_rows = [
        [Paragraph("Software Layer", th_style), Paragraph("What It Does in Plain English", th_style), Paragraph("Tech Stack &amp; Key Files", th_style)],
        [Paragraph("<b>1. Web UI (Frontend)</b>", td_bold),
         Paragraph("The dark IDE screen users click through: landing Trace Inspector, CSV upload &amp; column mapper, live progress bar, match review screen, and CSV export.", td_style),
         Paragraph("React 19, Vite, Tailwind CSS (<i>App.jsx</i>, <i>MappingView.jsx</i>, <i>ProgressView.jsx</i>, <i>ResultsView.jsx</i>)", td_style)],
        [Paragraph("<b>2. Web Server &amp; DB</b>", td_bold),
         Paragraph("The manager: receives CSVs, checks them, runs heavy matching in the background so your browser never freezes, and stores progress &amp; review clicks.", td_style),
         Paragraph("FastAPI + BackgroundTasks + SQLAlchemy (SQLite / Postgres): 4 tables (<i>Dataset, Job, MatchPair, ReviewLabel</i>)", td_style)],
        [Paragraph("<b>3. Pure ML Core</b>", td_bold),
         Paragraph("The brain: cleans text, filters impossible pairs, grades 28 clues, runs calibrated LightGBM trees, and locks 1-to-1 links—totally decoupled from FastAPI/DB.", td_style),
         Paragraph("Python (<i>core/matchiq/</i>): <i>pipeline.py</i>, <i>normalize/</i>, <i>rules.py</i>, <i>builder.py</i>, <i>lgbm_calibrated_v2</i>, <i>resolution.py</i>", td_style)],
    ]
    story.append(styled_table(parts_rows, [98, 226, 188]))

    story.append(PageBreak())

    # Section 3: Steps 1-8
    story.append(Paragraph("3. Step-by-Step Story: From Clicking Upload to Exporting Results", h1_style))

    steps = [
        ("Step 1 — Upload &amp; Auto-Check (POST /datasets, loader.py, profiler.py)",
         "When you upload two CSV files (or pick a built-in demo), <i>load_csv</i> tries UTF-8 then Latin-1 encoding, auto-detects commas vs tabs (<code>csv.Sniffer</code>), and immediately rejects empty files, unnamed columns, or duplicate headers. <i>profile_dataframe</i> counts rows and missing %, saves raw files to disk, and records dataset metadata in SQLite."),
        ("Step 2 — Column Mapping (mapping.py, MappingView.jsx)",
         "Because every dataset has different column names, you map raw headers onto standard buckets (<code>name</code>, <code>phone</code>, <code>email</code>, <code>address</code>, <code>city</code>, <code>postcode</code>)—and can stitch columns in order (e.g., <i>given_name + surname -&gt; name</i>). Because the AI only reads standard field meanings rather than raw column headers, <b>one trained model works on any CSV layout</b>."),
        ("Step 3 — Cleaning Messy Text / Normalization (normalize/)",
         "Before comparing anything, MatchIQ creates clean <code>_norm_*</code> columns: strips titles (<i>Mr, Dr, Shri, Smt</i>), uses Google's <i>phonenumbers</i> library to convert <i>+91-9876543210</i> into a standard 10-digit number, unifies Indian city renames (<i>Bangalore/Blr -&gt; bengaluru</i>, <i>Cochin -&gt; kochi</i>, <i>Bombay -&gt; mumbai</i>), expands address shortcuts (<i>rd -&gt; road</i>, <i>nr -&gt; near</i>), filters 6-digit Indian PINs, and converts placeholders like <i>N/A</i>, <i>null</i>, or <i>0000000000</i> into genuine blanks (<code>None</code>)."),
        ("Step 4 — Smart Filtering / 'Blocking' (blocking/rules.py)",
         "Checking 5,000 × 5,000 rows blindly requires <b>25 million comparisons</b> (and 50k × 55k is <b>2.75 billion pairs</b>—crashing RAM). Instead, <b>Union Blocking</b> puts records into quick buckets and only compares pairs sharing at least one clue: (1) <b>exact phone or email</b>; (2) <b>phonetic name key</b> (Metaphone sound of last name + first initial + city, so <i>Rahul Kumar</i> and <i>R. Kumaar</i> share a bucket even without phone); (3) <b>shared rare words</b> capped at <code>max_block_size = 1000</code> so generic words like <i>'kumar'</i> or <i>'road'</i> don't explode RAM; plus optional character TF-IDF offline. Blocking removes <b>~97%–99% of obvious strangers</b> while keeping ~100% of real matches!"),
        ("Step 5 — The 28-Clue Scorecard (features/builder.py &amp; similarity.py)",
         "Tree models work on numbers, not words. For every surviving pair, MatchIQ scores 28 clues across 6 fields: <b>Name (10)</b> spelling typos, word swaps (<i>'Kumar Rahul'</i>), initials (<i>'R. Kumar' ~ 'Rahul Kumar'</i>), Metaphone sound match, length diff; <b>Address (4)</b> shared words &amp; regex <code>\\d+</code> house number check (so Flat #42 doesn't merge with neighbor #44); <b>Phone (4)</b> exact, 1-digit typo, last-7 digits; <b>Email (4)</b>; <b>City (3)</b>; <b>Postcode (3)</b>. Crucially, blank fields become <b>NaN ('unknown')—never 0.0</b>—plus a <code>_missing</code> flag so blanks aren't treated like wrong numbers."),
        ("Step 6 — The Custom LightGBM Brain &amp; Honest Calibration (lgbm_calibrated_v2)",
         "Our model uses <b>100 decision trees</b> (<code>LGBMClassifier</code>) trained sequentially—each tree fixes mistakes earlier trees got wrong. Unlike rigid formulas, LightGBM learns rules like <i>'if phone is NaN, trust house number + name sound + city instead'</i> and handles <code>NaN</code> natively alongside <code>class_weight='balanced'</code>. We prevented test cheating via strict <b>60/20/20 entity splits</b>, used <b>25% field dropout</b> during training (lifting Hard-Mode F1 from 0.6903 to 0.9823), trained on <b>both Synthetic-India &amp; Febrl4</b> (dropping Febrl4 reviews from 917 to 46), and applied <b>5-fold Isotonic Calibration</b> so probabilities match reality (Brier score <b>0.00021</b>, PR-AUC <b>0.9992</b>)."),
        ("Step 7 — Three-Way Decision &amp; 1-to-1 Conflict Lock (pipeline.py, resolution.py)",
         "Using cutoffs tuned on validation data: <b>&ge; 0.80 (80%+) = MATCH</b> (auto-accepted; 99.76% combined test precision); <b>0.29 to &lt; 0.80 = REVIEW</b> (human triage queue); <b>&lt; 0.29 = NON-MATCH</b> (discarded while holding &ge; 99% recall). Then <b>Greedy 1-to-1 Resolution</b> sorts pairs from highest confidence down and marks matched IDs taken so one customer in Sheet A never accidentally links to two people in Sheet B."),
        ("Step 8 — Live Dashboard, Human Triage &amp; Joined CSV Export (runner.py, ResultsView.jsx)",
         "While running in <code>BackgroundTasks</code>, React polls <code>GET /jobs/{id}</code> for stage progress. When finished, MatchIQ saves all matches and borderline reviews into <code>match_pairs</code>, computes the KPI strip and 10-bin score chart, highlights exact matches vs typos in green/amber, lets humans resolve borderline pairs with <b>A / R / N</b> keys (saving labels to <code>review_labels</code>), and exports original <code>A_*</code> and <code>B_*</code> columns side-by-side via <code>GET /jobs/{id}/export</code>.")
    ]

    for title, desc in steps:
        story.append(KeepTogether([
            Paragraph(title, h2_style),
            Paragraph(desc, body_style),
        ]))

    story.append(Spacer(1, 8))
    story.append(callout_box(
        "<b>Your 'In One Breath' Soundbite for Tomorrow:</b><br/>"
        "<i>\"MatchIQ takes two messy CSVs, maps any column layout into standard fields, cleans text like cities and Indian phone numbers, uses fast blocking to eliminate ~98% of obvious non-matches, compares 28 clues per pair while treating blanks safely as NaN, runs our calibrated LightGBM model trained on both Indian and Australian datasets with field dropout, enforces strict 1-to-1 matches above thresholds 0.29 and 0.80, and sends only borderline pairs to a human review workbench with joined CSV export.\"</i>",
        bg="#F0FDF4", border="#86EFAC", style=callout_style
    ))

    story.append(Spacer(1, 10))
    story.append(Paragraph("4. Quick Pocket Cheat Sheet: Verified Numbers &amp; Demo Flow", h1_style))
    story.append(Paragraph("Keep these verified numbers and demo steps handy during your live presentation:", body_style))

    cheat_rows = [
        [Paragraph("Question / Topic", th_style), Paragraph("Exact Verified Fact to Say Out Loud", th_style)],
        [Paragraph("<b>How accurate is LightGBM vs rules?</b>", td_bold),
         Paragraph("5-fold CV F1: <b>0.9960</b> (India), <b>0.9935</b> (Hard Mode, no phone/email), <b>0.9977</b> (Febrl4) vs simple name rule B1 (<b>0.7820</b> on Febrl4) and weighted rule B2 (<b>0.3377</b> on India).", td_style)],
        [Paragraph("<b>Why does missing-field dropout matter?</b>", td_bold),
         Paragraph("Without training dropout, Hard-Mode F1 fell to <b>0.6903</b>; with 20% field dropout, F1 jumped to <b>0.9823</b> (E3).", td_style)],
        [Paragraph("<b>What about heavy typos / noise?</b>", td_bold),
         Paragraph("At 40% injected noise, rule B1 drops to <b>0.8875</b> F1 while LightGBM stays at <b>0.9921</b> F1 (E4).", td_style)],
        [Paragraph("<b>Why combine India + Febrl4 training?</b>", td_bold),
         Paragraph("Shrank Febrl4's review queue from <b>917 down to 46</b> at 100% auto precision; combined test Precision = <b>0.9976</b>, Recall = <b>0.9805</b>, F1 = <b>0.9890</b>, Brier = <b>0.00021</b>.", td_style)],
        [Paragraph("<b>How fast does it scale?</b>", td_bold),
         Paragraph("<b>50,000 × 55,000</b> rows (2.75B theoretical pairs) cut by <b>99.9957%</b> and resolved end-to-end in <b>13.356s</b> (E7).", td_style)],
    ]
    story.append(styled_table(cheat_rows, [165, 347]))
    story.append(Spacer(1, 8))

    story.append(callout_box(
        "<b>3-Minute Demo Checklist (http://localhost:5173/):</b><br/>"
        "<b>1. Trace Inspector (30s):</b> Click <i>Typo + Alias (0.994)</i>, <i>No Phone (0.968)</i>, and <i>Hard Negative family member (0.042)</i>.<br/>"
        "<b>2. Upload / Load Preset (45s):</b> Load <i>03_synthetic_india_hard_mode</i> (or drag CSVs), preview nulls &amp; multi-column mapping, click <b>Run Matching Job</b>.<br/>"
        "<b>3. Results &amp; Export (90s):</b> Point out KPI strip &amp; <b>29%/80%</b> histogram, inspect green/amber field diffs, open <b>Review -&gt; Triage</b>, press <b>A</b> or <b>R</b> live, and hit <b>Export</b>.",
        bg="#F8FAFC", border="#CBD5E1", style=callout_style
    ))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated PDF: {output_filename}")


if __name__ == "__main__":
    create_pdf()
