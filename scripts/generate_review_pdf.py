"""
Generate a clean, human-friendly PDF review & viva guide for MatchIQ
combining plain-English intuition with crisp technical precision.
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
            self.drawString(50, 758, "MatchIQ — Human-Friendly Project Review & Viva Prep Guide")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(50, 750, 562, 750)

        self.drawRightString(562, 34, f"Page {self._pageNumber} of {page_count}")
        self.drawString(50, 34, "MatchIQ Mini-Project Review Prep (lgbm_calibrated_v2)")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(50, 45, 562, 45)
        self.restoreState()


def make_callout(text, bg_hex="#F1F5F9", border_hex="#CBD5E1", style=None):
    table = Table([[Paragraph(text, style)]], colWidths=[512])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor(bg_hex)),
        ('BOX', (0, 0), (-1, -1), 0.9, colors.HexColor(border_hex)),
        ('PADDING', (0, 0), (-1, -1), 9),
    ]))
    return table


def create_pdf(output_filename=None):
    if output_filename is None:
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        output_filename = os.path.join(repo_root, "MatchIQ_Viva_Review_Guide.pdf")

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
        fontName='Helvetica-Bold', fontSize=22, leading=26,
        textColor=colors.HexColor("#0F172A"), spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        'DocSubTitle', parent=styles['Normal'],
        fontName='Helvetica', fontSize=11, leading=15,
        textColor=colors.HexColor("#2563EB"), spaceAfter=12
    )
    h1_style = ParagraphStyle(
        'Header1', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=14, leading=18,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=12, spaceAfter=6, keepWithNext=True
    )
    h2_style = ParagraphStyle(
        'Header2', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=11, leading=14,
        textColor=colors.HexColor("#0369A1"),
        spaceBefore=8, spaceAfter=3, keepWithNext=True
    )
    body_style = ParagraphStyle(
        'Body', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9.5, leading=13.8,
        textColor=colors.HexColor("#334155"), spaceAfter=5
    )
    bullet_style = ParagraphStyle(
        'Bullet', parent=body_style,
        leftIndent=14, firstLineIndent=-9, spaceAfter=3.5
    )
    callout_style = ParagraphStyle(
        'Callout', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9.3, leading=13.5,
        textColor=colors.HexColor("#1E293B")
    )
    th_style = ParagraphStyle(
        'TH', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=8.5, leading=11,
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

    # Header
    story.append(Paragraph("MatchIQ — Project Review & Viva Guide", title_style))
    story.append(Paragraph("Plain-English Explanations Paired With Technical Proof & Exact Numbers", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2563EB"), spaceAfter=10))

    story.append(make_callout(
        "<b>How to use this sheet tomorrow:</b> Start every answer with the <b>plain-English intuition</b> (so any panel member immediately gets what you built), then drop in the <b>exact technical detail & verified number</b> so you show real engineering depth.",
        bg_hex="#EFF6FF", border_hex="#93C5FD", style=callout_style
    ))
    story.append(Spacer(1, 8))

    # --- Section 1 ---
    story.append(Paragraph("1. How to Pitch MatchIQ in 30 Seconds", h1_style))
    story.append(make_callout(
        "\"Imagine two messy customer spreadsheets from two different branches—one has typos like <b>Rahul vs Rahuul</b>, initials like <b>R. Kumar vs Rahul Kumar</b>, city renames like <b>Bangalore vs Bengaluru</b>, or missing phone numbers. A normal SQL join misses all of them, and sending millions of private customer records to ChatGPT violates privacy and costs a fortune.<br/><br/>"
        "<b>MatchIQ</b> solves this <b>Entity Resolution (Record Linkage)</b> problem 100% locally. It cleans messy text, uses smart filtering (<b>blocking</b>) to skip ~98% of obvious non-matches, evaluates <b>28 similarity clues</b> per pair, and runs our custom <b>calibrated LightGBM model</b> to sort pairs into <b>Auto-Match</b>, <b>Human Review</b>, or <b>Discard</b>—all inside an interactive web workbench with CSV export.\"",
        bg_hex="#F8FAFC", border_hex="#CBD5E1", style=callout_style
    ))
    story.append(Spacer(1, 6))

    why_table = Table([
        [Paragraph("If Examiner Asks", th_style), Paragraph("Simple Plain-English Answer", th_style), Paragraph("Technical Backing", th_style)],
        [Paragraph("<b>Why not SQL JOIN?</b>", td_bold),
         Paragraph("SQL needs exact character-for-character equality. One typo, extra space, or +91 prefix breaks the join.", td_style),
         Paragraph("Zero tolerance for typos, abbreviations, phonetics, or differing schemas.", td_style)],
        [Paragraph("<b>Why not GPT / LLMs?</b>", td_bold),
         Paragraph("Two 5,000-row sheets = 25 million pairs. Sending private customer PII to an external API is slow, costly, and unsafe.", td_style),
         Paragraph("MatchIQ runs locally in seconds (~0.5s for 500 rows; 13.4s for 50k rows) with zero API cost.", td_style)],
    ], colWidths=[110, 212, 190])
    why_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1E293B")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(why_table)
    story.append(Spacer(1, 8))

    # --- Section 2 ---
    story.append(Paragraph("2. System Architecture (The 3-Layer Assembly Line)", h1_style))
    story.append(Paragraph("We kept the Machine Learning engine completely separate from the website and database so every layer can be tested and upgraded independently:", body_style))
    arch_table = Table([
        [Paragraph("Layer", th_style), Paragraph("What It Does (Plain English)", th_style), Paragraph("Tech Stack & Key Files", th_style)],
        [Paragraph("<b>1. Web Workbench</b>", td_bold),
         Paragraph("Dark IDE-style screen where users upload CSVs, map columns, watch live progress, review borderline pairs, and export.", td_style),
         Paragraph("React 19, Vite, Tailwind CSS (App, MappingView, ProgressView, ResultsView)", td_style)],
        [Paragraph("<b>2. Server & Storage</b>", td_bold),
         Paragraph("Receives files, validates them, runs matching in the background without freezing the browser, and saves review clicks.", td_style),
         Paragraph("FastAPI, BackgroundTasks, SQLAlchemy (SQLite local / Postgres ready), disk CSV storage", td_style)],
        [Paragraph("<b>3. ML Core Engine</b>", td_bold),
         Paragraph("Pure Python pipeline: cleans text, filters candidates, builds 28 clues, runs LightGBM, and enforces 1-to-1 links.", td_style),
         Paragraph("LightGBM, Scikit-learn (Isotonic Calibration), RapidFuzz, Jellyfish Metaphone", td_style)],
    ], colWidths=[105, 222, 185])
    arch_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1E293B")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(arch_table)
    story.append(Spacer(1, 8))

    # --- Section 3 ---
    story.append(Paragraph("3. Step-by-Step Walkthrough (From Upload to Merged CSV)", h1_style))
    steps = [
        ("1. Smart Upload & Health Preview (loader.py, profiler.py)",
         "Users upload two CSVs (or pick a built-in demo). MatchIQ auto-detects delimiters and encoding (UTF-8/Latin-1), rejects malformed or duplicate headers, and shows row counts, missing %, and 5 preview rows."),
        ("2. Flexible Column Mapping (mapping.py)",
         "One file may say <i>Mobile</i> while the other splits <i>given_name</i> + <i>surname</i>. Users map columns to standard buckets (name, phone, email, address, city, postcode) and can merge multiple columns in order. Because our model looks at standard field meanings—not raw column headers—it works on unseen CSVs without retraining."),
        ("3. Cleaning Messy Text / Normalization (normalize/)",
         "Before comparing, we standardize everything: strip titles (<i>Mr/Dr/Shri/Smt</i>), turn <i>+91-9876543210</i> into a 10-digit phone number (Google <i>phonenumbers</i>), unify city aliases (<i>Bangalore/Blr -> bengaluru</i>, <i>Bombay -> mumbai</i>, <i>Cochin -> kochi</i>), expand address shortcuts (<i>rd -> road</i>, <i>nr -> near</i>), and convert fake placeholders (<i>N/A, null, 0000000000</i>) into true blanks."),
        ("4. Smart Filtering / Blocking (blocking/rules.py)",
         "Checking 5,000 x 5,000 rows equals 25 million comparisons. Blocking quickly shortlists only pairs sharing at least one clue: (a) exact normalized phone/email, (b) surname Metaphone sound + first initial + city (so <i>Rahul Kumar</i> & <i>R. Kumar</i> share a bucket), or (c) shared uncommon words capped at 1,000 records per token. Cuts comparisons by <b>97.39% to 98.85%</b> with <b>100%</b> offline match recall!"),
        ("5. Building a 28-Clue Scorecard (features/builder.py)",
         "For every shortlisted pair, MatchIQ measures 28 signals: <b>Name (10)</b> spelling, word-order tolerance, initials match, phonetic match, length diff; <b>Address (4)</b> shared street words & house number check; <b>Phone (4)</b> exact, 1-digit typo, last-7 digits; <b>Email (4)</b>; <b>City (3)</b>; <b>Postcode (3)</b>. Crucially, blank fields stay <i>NaN ('unknown')</i>—never <i>0.0</i>—plus a missing flag so blanks aren't mistaken for mismatches."),
        ("6. Calibrated LightGBM Model (lgbm_calibrated_v2)",
         "Our LightGBM classifier scores the 28 clues, and <b>Isotonic Calibration</b> aligns outputs with true real-world probabilities (Brier score <b>0.00021</b>). Trained on <b>both</b> Synthetic-India (with 25% phone/email dropout) and Febrl4 (Australian records), cutting Febrl4's review queue from <b>917 down to 46</b> at 100% auto-match precision."),
        ("7. Three-Way Decision & Greedy 1-to-1 Lock (pipeline.py, resolution.py)",
         "Cutoffs tuned on validation split: <b>&ge; 80% = MATCH</b> (auto-accepted), <b>29%–80% = REVIEW</b> (human triage), <b>&lt; 29% = NON-MATCH</b> (discarded). Pairs are sorted highest score first and matched greedily 1-to-1 so one person in Sheet A never accidentally links to two people in Sheet B."),
        ("8. Interactive Triage & Joined Export (ResultsView.jsx)",
         "Users inspect KPIs, confidence histogram, and side-by-side green/amber field diffs, resolve borderline pairs with single-key shortcuts (<b>A</b> Approve, <b>R</b> Reject, <b>N</b> Skip), and export original <i>A_*</i> and <i>B_*</i> columns joined side-by-side.")
    ]
    for title, desc in steps:
        story.append(KeepTogether([
            Paragraph(title, h2_style),
            Paragraph(desc, body_style)
        ]))

    story.append(PageBreak())

    # --- Section 4 ---
    story.append(Paragraph("4. Proof & Verified Numbers (What to Quote in Review)", h1_style))
    story.append(Paragraph("All scores below come directly from our saved experiment logs (<i>experiments/results/</i>):", body_style))

    bench_table = Table([
        [Paragraph("Method Compared (5-Fold CV)", th_style),
         Paragraph("India F1", th_style),
         Paragraph("Hard Mode F1*", th_style),
         Paragraph("Febrl4 F1", th_style),
         Paragraph("Takeaway in Plain English", th_style)],
        [Paragraph("Rule 1 (B1): Name Fuzzy &ge; 0.92", td_style), Paragraph("0.9180", td_style), Paragraph("0.9180", td_style), Paragraph("0.7820", td_style), Paragraph("Misses initials & heavier typos (Febrl4).", td_style)],
        [Paragraph("Rule 2 (B2): Weighted Avg &ge; 0.60", td_style), Paragraph("0.3377", td_style), Paragraph("0.1107", td_style), Paragraph("0.0546", td_style), Paragraph("Too many false alarms on shared city/surname.", td_style)],
        [Paragraph("Logistic Regression", td_style), Paragraph("0.9742", td_style), Paragraph("0.9656", td_style), Paragraph("0.9968", td_style), Paragraph("Linear model dips when phone/email missing.", td_style)],
        [Paragraph("Random Forest", td_style), Paragraph("0.9971", td_style), Paragraph("0.9913", td_style), Paragraph("0.9957", td_style), Paragraph("Very strong, slower inference (0.182s).", td_style)],
        [Paragraph("XGBoost", td_style), Paragraph("0.9978", td_style), Paragraph("0.9936", td_style), Paragraph("0.9980", td_style), Paragraph("Virtually tied at the top (0.060s).", td_style)],
        [Paragraph("<b>LightGBM (Calibrated) — Chosen</b>", td_bold), Paragraph("<b>0.9960</b>", td_bold), Paragraph("<b>0.9935</b>", td_bold), Paragraph("<b>0.9977</b>", td_bold), Paragraph("<b>~99.6% F1, native NaNs, 0.101s inference.</b>", td_bold)],
    ], colWidths=[150, 56, 70, 56, 180])
    bench_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1E293B")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor("#F8FAFC")]),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#EFF6FF")),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('PADDING', (0, 0), (-1, -1), 5.5),
    ]))
    story.append(bench_table)
    story.append(Paragraph("<i>*Hard Mode = Phone and Email columns completely removed to prove the model relies on names, addresses, and cities too.</i>", ParagraphStyle('Footnote', parent=body_style, fontSize=8, textColor=colors.HexColor("#64748B"), spaceBefore=3, spaceAfter=6)))

    story.append(Paragraph("<b>4 Headline Highlights to Drop Into Conversation:</b>", body_style))
    story.append(Paragraph("• <b>Missing-Field Training Works (E3):</b> Without training dropout, Hard Mode F1 fell to <b>0.6903</b>; with 20% field dropout, it jumped to <b>0.9823</b>.", bullet_style))
    story.append(Paragraph("• <b>Handles Heavy Noise (E4):</b> Even with 40% corrupted fields, Rule B1 drops to <b>0.8875</b> F1 while LightGBM stays at <b>0.9921</b>.", bullet_style))
    story.append(Paragraph("• <b>Combined Production Model (E5, lgbm_calibrated_v2):</b> Test Precision <b>0.9976</b>, Recall <b>0.9805</b>, F1 <b>0.9890</b>, PR-AUC <b>0.9992</b>.", bullet_style))
    story.append(Paragraph("• <b>Scales to Millions of Combinations (E7):</b> 50k x 55k entities (<b>2.75 billion</b> theoretical pairs) cut by <b>99.9957%</b> and finished in <b>13.36s</b>.", bullet_style))
    story.append(Spacer(1, 6))

    # --- Section 5 ---
    story.append(Paragraph("5. 3-Minute Live Demo Flow", h1_style))
    story.append(make_callout(
        "<b>Start Servers:</b> Backend: <code>cd core && uv run uvicorn matchiq.api.main:app --host 127.0.0.1 --port 8000</code> | Frontend: <code>cd frontend && npm run dev -- --host 0.0.0.0 --port 5173</code><br/>"
        "<b>1. Landing Page (30s):</b> Click through the live <b>Trace Inspector</b> (Typo+Alias <i>0.994</i>, No Phone <i>0.968</i>, Hard Negative family member <i>0.042</i>).<br/>"
        "<b>2. Workbench & Mapping (45s):</b> Load <i>03_synthetic_india_hard_mode</i> or drag CSVs, preview nulls, show multi-column mapping (<i>given_name + surname</i>), click <b>Run Matching Job</b>.<br/>"
        "<b>3. Results, Triage & Export (90s):</b> Highlight KPI strip & <b>29%/80%</b> histogram, inspect green/amber diffs in PairInspector, open <b>Review -> Triage</b>, press <b>A/R</b> live, and hit <b>Export</b>.",
        bg_hex="#F0FDF4", border_hex="#86EFAC", style=callout_style
    ))
    story.append(Spacer(1, 8))

    # --- Section 6 ---
    story.append(Paragraph("6. Conversational Viva Q&amp;A (Ready-to-Speak Answers)", h1_style))

    qas = [
        ("Q1: Did you train your own AI model, or call an external API?",
         "We built and trained our own custom <b>LightGBM</b> classifier from scratch on our own 28 similarity clues, entity-safe data splits, and Isotonic Calibration. Nothing leaves our server."),
        ("Q2: Why choose LightGBM over Logistic Regression or Deep Learning?",
         "For tabular pair clues with lots of blanks, deep neural nets are heavy overkill. Logistic Regression slipped to 0.9656 on Hard Mode because straight-line rules can't adapt when phone numbers disappear. LightGBM natively routes <i>NaN</i> blanks, hits 0.9960 F1, and scores in 0.10s."),
        ("Q3: Why did the Weighted Average rule (B2) score only 0.3377 F1?",
         "Because a fixed 0.60 average rule lets in too many lookalikes who merely live in the same city or share a surname—crashing precision (~20%). That proved why learned ML boundaries are necessary."),
        ("Q4: How did you prevent data leakage (cheating during testing)?",
         "We split strictly by <b>entity cluster</b>, never by individual pairs—so no person or record ever appears in both training and testing. Thresholds (0.29 and 0.80) were tuned only on validation data."),
        ("Q5: Why not report Accuracy (like 99.8%)?",
         "Because ~98% of candidate pairs are non-matches! A broken model predicting 'No Match' every time would score 98% accuracy while finding zero matches. Precision, Recall, F1, and PR-AUC tell the real story."),
        ("Q6: What happens if a customer row is missing a phone number or email?",
         "We never replace a blank with 0.0—that would make the model think 'missing phone = wrong person'. We keep it as <i>NaN</i> plus a missing indicator, and trained with 25% random field dropout so the model learns to rely on name, address, and city."),
        ("Q7: Why calibrate probabilities, and where did 0.29 and 0.80 come from?",
         "Raw tree scores aren't true percentages. Isotonic Calibration turns them into honest probabilities (Brier score 0.00021). Then validation sweeping picked <b>0.80</b> for ultra-safe auto-matches and <b>0.29</b> so 99%+ of true matches reach Auto-Match or Review."),
        ("Q8: Why combine Synthetic-India and Febrl4 during training?",
         "A model trained only on Indian data flagged <b>917</b> Australian Febrl4 pairs for manual review because Febrl4 lacked phones/emails and 6-digit PINs. Combined training cut that review queue from <b>917 down to 46</b>."),
        ("Q9: Why disable TF-IDF blocking by default on the live web server?",
         "Render's free hosting limits memory to 512 MB RAM. Sparse TF-IDF matrices can spike memory on 5,000+ rows, whereas our exact + phonetic + token blockers still keep 99.93% of India matches (98.96% Febrl4) well inside RAM limits."),
        ("Q10: Why cap token block size at 1,000?",
         "Common words like <i>'kumar'</i> or <i>'road'</i> appear in thousands of rows and recreate a massive bottleneck. Capping at 1,000 automatically ignores overly generic words."),
        ("Q11: How do you stop one record in File A from matching two records in File B?",
         "<b>Greedy 1-to-1 Resolution</b> sorts candidate pairs from highest confidence down, locks in the strongest match, and marks both records taken so weaker conflicts are dropped."),
        ("Q12: What are the honest limitations & next steps for MatchIQ?",
         "Our postcode cleaner currently targets 6-digit Indian PINs (treating foreign codes as missing), long unstructured text needs embeddings instead of field rules, and active learning from human triage clicks + single-table deduplication are planned next.")
    ]

    for q, a in qas:
        story.append(KeepTogether([
            Paragraph(q, h2_style),
            Paragraph(a, body_style)
        ]))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated PDF: {output_filename}")


if __name__ == "__main__":
    create_pdf()
