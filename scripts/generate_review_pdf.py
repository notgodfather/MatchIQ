"""
Script to generate a comprehensive, professional PDF study guide for the MatchIQ project review.
"""
import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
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
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#64748B"))
        
        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, 755, "MatchIQ — Project Viva & Review Complete Master Guide")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(54, 747, 558, 747)
            
        # Footer
        text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 36, text)
        self.drawString(54, 36, "Confidential — Viva & Oral Examination Prep")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(54, 48, 558, 48)
        self.restoreState()


def create_pdf(output_filename="MatchIQ_Viva_Review_Guide.pdf"):
    doc = SimpleDocTemplate(
        output_filename,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6
    )

    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#2563EB"),
        spaceAfter=15
    )

    h1_style = ParagraphStyle(
        'Header1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        textColor=colors.HexColor("#1E293B"),
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'Header2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#0284C7"),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#334155"),
        spaceAfter=6
    )

    bullet_style = ParagraphStyle(
        'Bullet',
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-10,
        spaceAfter=4
    )

    callout_style = ParagraphStyle(
        'Callout',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#0F172A")
    )

    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.white
    )

    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#1E293B")
    )

    table_cell_bold = ParagraphStyle(
        'TableCellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#0F172A")
    )

    story = []

    # Title & Header
    story.append(Paragraph("MatchIQ: Entity Resolution & Record Linkage", title_style))
    story.append(Paragraph("Complete Project Review & Viva Master Guide — Architecture, ML & Step-by-Step Execution", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2563EB"), spaceAfter=12))

    # --- Section 1: The Pitch ---
    story.append(Paragraph("1. The 30-Second Elevator Pitch & Motivation", h1_style))
    pitch_text = (
        "<b>MatchIQ</b> is an end-to-end Machine Learning web platform for <b>Entity Resolution (Record Linkage)</b>. "
        "Given two messy, unstandardized tabular datasets (Dataset A and Dataset B), it identifies records that refer to the "
        "same real-world entity despite typos, spelling mistakes, phonetic corruptions, missing attributes, and differing column schemas. "
        "Every pair is classified as <b>MATCH</b>, <b>REVIEW</b>, or <b>NON-MATCH</b> with a statistically calibrated confidence score."
    )
    story.append(Paragraph(pitch_text, body_style))

    # Why not SQL / LLM Box
    callout_data = [
        [Paragraph("<b>Why not simple SQL JOIN?</b> SQL requires exact key matches. Real customer data contains missing phone numbers, name spelling errors (e.g. 'Rahul' vs 'Rahuul'), city variations ('Bangalore' vs 'Bengaluru'), and differing address tokens that fail strict joins.<br/><br/>"
                   "<b>Why not an LLM (e.g. GPT-4)?</b> Comparing two 5,000-row datasets requires <b>25 million pairwise comparisons</b>. Sending 25M prompts to an external API costs thousands of dollars, introduces severe network latency, and violates enterprise data privacy (PII regulations). MatchIQ runs locally in seconds at zero API cost.", callout_style)]
    ]
    callout_table = Table(callout_data, colWidths=[504])
    callout_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F1F5F9")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E1")),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(callout_table)
    story.append(Spacer(1, 10))

    # --- Section 2: Are We Developing Our Own Model? ---
    story.append(Paragraph("2. Are We Developing Our Own Model? (Key Viva Question)", h1_style))
    model_ans = (
        "<b>The exact answer to give:</b> <i>'We did NOT use an off-the-shelf pre-trained model or third-party black-box API. "
        "We trained our own custom Machine Learning model from scratch using the LightGBM (Gradient Boosted Decision Trees) "
        "architecture, trained on our custom-engineered 28-dimensional similarity feature space, with our own entity-split pipeline, "
        "and calibrated using Isotonic Regression.'</i>"
    )
    story.append(Paragraph(model_ans, body_style))

    story.append(Paragraph("<b>What we engineered ourselves:</b>", body_style))
    story.append(Paragraph("• <b>28 Domain Similarity Features:</b> Built custom extractors for Jaro-Winkler, Levenshtein, Double Metaphone, Token Sort/Set Jaccard, house number regexes, and missing flags.", bullet_style))
    story.append(Paragraph("• <b>Entity-Cluster Split:</b> Designed split logic that isolates clusters of entities so records never leak across train/val/test.", bullet_style))
    story.append(Paragraph("• <b>Probability Calibration Layer:</b> Fitted Isotonic Regression over validation predictions so predicted scores represent true empirical match likelihoods.", bullet_style))
    story.append(Paragraph("• <b>Decision Thresholds:</b> Swept validation thresholds to establish high-confidence auto-matches while redirecting borderline cases to a human review queue.", bullet_style))
    story.append(Spacer(1, 10))

    # --- Section 3: Step-by-Step Walkthrough ---
    story.append(Paragraph("3. End-to-End Walkthrough: Step-by-Step (Upload to Export)", h1_style))

    steps = [
        ("Step 1: Upload & Profiling (POST /datasets)",
         "User uploads two CSV files. The backend uses Python's <code>csv.Sniffer</code> to auto-detect delimiters and encodings (UTF-8/Latin-1). It computes profile statistics (row/col counts, null percentage, data types, top 5 preview rows), generates a UUID, saves the file to disk in <code>core/data/uploads/</code>, and creates a dataset record in SQLite."),

        ("Step 2: Canonical Column Mapping & Normalization (POST /jobs)",
         "Users map disparate columns (e.g., 'Cust_Phone' and 'mob_no') to canonical fields: <code>name</code>, <code>phone</code>, <code>email</code>, <code>address</code>, <code>city</code>, <code>postcode</code>. Normalizers clean the data: phone strips country code (+91/0) to 10 digits; city normalizes Indian aliases ('Bangalore' → 'bengaluru'); name removes honorifics and converts to lowercase. Generates <code>_norm_*</code> columns."),

        ("Step 3: Blocking: Candidate Pair Generation (rules.py)",
         "Comparing 10k × 10k records requires 100M comparisons (O(N×M)). Blocking avoids this by creating high-probability candidate pairs using a union of rules: (1) <b>Exact match</b> on normalized phone/email; (2) <b>Phonetic Name-Key</b> (Metaphone of last name + first initial + city); (3) <b>Token match</b> with a 1,000-pair safety cap (plus optional chunked TF-IDF kNN). On Synthetic India, union blocking cuts comparisons by <b>97.39%</b> with <b>100%</b> pairs completeness (<b>98.85%</b> reduction on Febrl4)."),

        ("Step 4: Feature Engineering (28 Features, builder.py)",
         "Computes a 28-dimensional similarity vector for each candidate pair: Name (Jaro-Winkler, Levenshtein, Token Sort, Token Set, Jaccard, Initial compatibility, Double Metaphone, length diff); Address (Token Set, Jaccard, strict House Number regex match); Phone (exact, last 7 digits, edit dist ≤ 1); Email (exact, domain match, local-part Jaro); City & Postcode (exact, first-3 digits); plus 6 explicit <code>_missing</code> boolean flags."),

        ("Step 5: ML Inference & Isotonic Calibration (models/)",
         "LightGBM scores the feature matrix. Because tree margins do not represent true statistical probabilities, the raw scores are transformed by an Isotonic Regression calibrator trained on validation data. A score of 0.95 guarantees that 95% of such pairs are true real-world matches."),

        ("Step 6: Three-Way Decision & Thresholding (pipeline.py)",
         "Pairs are categorized into three operational buckets: (1) <b>MATCH</b> if P ≥ T_match (auto-accepted, zero manual effort); (2) <b>REVIEW</b> if T_review ≤ P < T_match (flagged for human verification); (3) <b>NON-MATCH</b> if P < T_review (automatically discarded)."),

        ("Step 7: One-to-One Conflict Resolution (resolution.py)",
         "In record linkage, one entity in A can only match at most one entity in B. If A1 matches B1 (prob 0.95) and B2 (prob 0.82), a <b>Greedy Bipartite Resolution</b> algorithm sorts pairs descending by probability, selects the top pair (A1 ↔ B1), marks both records as seen, and discards conflicting duplicates."),

        ("Step 8: Results Dashboard, Review Loop, & Joined CSV Export",
         "The React frontend polls <code>GET /jobs/{id}</code> for completion. Users inspect pairs with per-field similarity explanations, approve/reject borderline pairs in the Review Queue (saving labels to DB), and export a consolidated CSV (<code>GET /jobs/{id}/export</code>) that joins original Dataset A and B columns side-by-side.")
    ]

    for title, desc in steps:
        story.append(Paragraph(f"<b>{title}</b>", h2_style))
        story.append(Paragraph(desc, body_style))

    story.append(Spacer(1, 10))

    # --- Section 4: Experimental Benchmarks ---
    story.append(Paragraph("4. Experimental Benchmarks & Evaluation Numbers", h1_style))
    story.append(Paragraph("All metrics were strictly measured via 5-fold entity-level CV on the Synthetic India benchmark and cached in <code>experiments/results/e01_ml_baselines_synthetic_india.csv</code>. Always quote these exact numbers in your viva:", body_style))

    metrics_data = [
        [Paragraph("<b>Model / Method</b>", table_header_style), 
         Paragraph("<b>Precision</b>", table_header_style), 
         Paragraph("<b>Recall</b>", table_header_style), 
         Paragraph("<b>F1-Score</b>", table_header_style), 
         Paragraph("<b>Training Time</b>", table_header_style),
         Paragraph("<b>Inference Time</b>", table_header_style)],
        
        [Paragraph("B1: Name Fuzzy ≥ 0.92", table_cell_style), Paragraph("96.66%", table_cell_style), Paragraph("87.41%", table_cell_style), Paragraph("91.80%", table_cell_style), Paragraph("—", table_cell_style), Paragraph("1.00 s", table_cell_style)],
        [Paragraph("B2: Weighted Field Average", table_cell_style), Paragraph("20.32%", table_cell_style), Paragraph("100.0%", table_cell_style), Paragraph("33.77%", table_cell_style), Paragraph("—", table_cell_style), Paragraph("2.15 s", table_cell_style)],
        [Paragraph("Logistic Regression", table_cell_style), Paragraph("95.23%", table_cell_style), Paragraph("99.71%", table_cell_style), Paragraph("97.42%", table_cell_style), Paragraph("0.73 s", table_cell_style), Paragraph("0.02 s", table_cell_style)],
        [Paragraph("Random Forest", table_cell_style), Paragraph("99.78%", table_cell_style), Paragraph("99.64%", table_cell_style), Paragraph("99.71%", table_cell_style), Paragraph("5.02 s", table_cell_style), Paragraph("0.18 s", table_cell_style)],
        [Paragraph("XGBoost", table_cell_style), Paragraph("99.64%", table_cell_style), Paragraph("99.93%", table_cell_style), Paragraph("99.78%", table_cell_style), Paragraph("2.13 s", table_cell_style), Paragraph("0.06 s", table_cell_style)],
        [Paragraph("<b>LightGBM (Calibrated) ★</b>", table_cell_bold), Paragraph("<b>99.78%</b>", table_cell_bold), Paragraph("<b>99.42%</b>", table_cell_bold), Paragraph("<b>99.60%</b>", table_cell_bold), Paragraph("<b>3.81 s</b>", table_cell_bold), Paragraph("<b>0.10 s</b>", table_cell_bold)]
    ]
    t_metrics = Table(metrics_data, colWidths=[154, 70, 70, 70, 70, 70])
    t_metrics.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1E293B")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, colors.HexColor("#F8FAFC")]),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor("#EFF6FF")),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_metrics)
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Blocker Efficiency (Union):</b> Reduction Ratio: <b>97.39%</b> (Synthetic India) / <b>98.85%</b> (Febrl4) | Pairs Completeness: <b>100%</b>. Combined Calibration (E5): <b>T_review = 0.29</b>, <b>T_match = 0.80</b> (Brier score <b>0.00021</b>, PR-AUC <b>0.9992</b>).", body_style))
    story.append(Spacer(1, 10))

    # --- Section 5: Tech Stack ---
    story.append(Paragraph("5. Tech Stack & Architecture Overview", h1_style))
    tech_data = [
        [Paragraph("<b>Layer</b>", table_header_style), Paragraph("<b>Technology</b>", table_header_style), Paragraph("<b>Purpose & Justification</b>", table_header_style)],
        [Paragraph("Backend", table_cell_bold), Paragraph("FastAPI, Python 3.13", table_cell_style), Paragraph("High performance, asynchronous endpoints, auto-generated OpenAPI documentation.", table_cell_style)],
        [Paragraph("ML & Math", table_cell_bold), Paragraph("LightGBM, Scikit-learn, RapidFuzz, Jellyfish", table_cell_style), Paragraph("C-accelerated string metrics (RapidFuzz), Double Metaphone phonetic encoding, and fast tree gradient boosting.", table_cell_style)],
        [Paragraph("Database", table_cell_bold), Paragraph("SQLAlchemy 2.x, SQLite (matchiq.db)", table_cell_style), Paragraph("Relational schema tracking datasets, asynchronous jobs, match pairs, and human review decisions.", table_cell_style)],
        [Paragraph("Frontend", table_cell_bold), Paragraph("React 19, Vite, Tailwind CSS v4, Lucide", table_cell_style), Paragraph("Responsive web UI with interactive mapping, progress polling, and pair review queue.", table_cell_style)],
        [Paragraph("Deployment", table_cell_bold), Paragraph("Render (Backend), Vercel (Frontend)", table_cell_style), Paragraph("Dockerized cloud backend deployment paired with CDN-hosted client dashboard.", table_cell_style)]
    ]
    t_tech = Table(tech_data, colWidths=[80, 150, 274])
    t_tech.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1E293B")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_tech)
    story.append(Spacer(1, 10))

    # --- Section 6: Top 10 Examiner Questions ---
    story.append(Paragraph("6. Top 8 Examiner Viva Questions & Bulletproof Answers", h1_style))

    qa_list = [
        ("Q1: How did you prevent data leakage during model evaluation?",
         "We split the data strictly at the <b>entity/cluster level</b>, never at the pair level. If records belonging to the same entity were allowed in both train and test sets, the model would simply memorize specific person tokens rather than generalizing to unseen string differences."),

        ("Q2: Why is blocking necessary? Why not evaluate every pair?",
         "Evaluating 10,000 × 10,000 records requires 100,000,000 pairwise comparisons. Computing 28 string similarity features for 100M pairs would take hours and exhaust RAM. Blocking filters candidate pairs down to a few thousand (~98% reduction ratio) in milliseconds with 100% pairs completeness."),

        ("Q3: Why calibrate probabilities using Isotonic Regression?",
         "Tree-based models like LightGBM output raw margin scores or pseudo-probabilities that do not match empirical event frequencies. Isotonic Regression fits a non-parametric monotonic step function, ensuring that a 0.95 output strictly corresponds to a true positive rate of 95%."),

        ("Q4: How do you handle missing fields (e.g. absent phone number or email)?",
         "In record linkage, missing data is not evidence of a non-match; it is simply absence of information. We do not impute fake values. LightGBM natively routes NaNs down the optimal split path, and we include 6 binary <code>_missing</code> indicator features so the model explicitly learns to rely on alternative fields."),

        ("Q5: What is the difference between Deduplication and Record Linkage?",
         "Record Linkage links two distinct datasets (A ↔ B) using bipartite matching. Deduplication identifies duplicate entities within a single dataset (A ↔ A) and requires graph clustering algorithms (e.g., connected components) to group multi-record clusters."),

        ("Q6: Why is the backend designed with an asynchronous job queue?",
         "Processing large datasets (parsing, blocking, feature extraction, inference) exceeds standard 10–30 second HTTP request timeouts. The <code>POST /jobs</code> endpoint returns a job UUID immediately, executes the workload via FastAPI <code>BackgroundTasks</code>, and lets the frontend poll progress."),

        ("Q7: Why was the TF-IDF blocker disabled by default in production on Render?",
         "Render's free cloud tier enforces a strict 512MB RAM ceiling. Computing a sparse cosine-distance matrix across 5,000+ records temporarily spiked memory past 512MB, triggering the Linux OOM killer. Our exact, phonetic, and token blockers retain 99.93% pairs completeness on Synthetic India (and 98.36% on Febrl4) within 512MB, and chunked TF-IDF can be re-enabled via MATCHIQ_ENABLE_TFIDF=true on larger instances."),

        ("Q8: How does your 1-to-1 conflict resolution algorithm work?",
         "If Record A1 matches both B1 (95%) and B2 (82%), we use a <b>Greedy 1-to-1 Resolution</b>: all candidate pairs are sorted by calibrated probability descending; the algorithm assigns A1 to B1, marks both records as seen, and prevents A1 from matching B2, guaranteeing a strict 1-to-1 linkage.")
    ]

    for q, a in qa_list:
        qa_block = []
        qa_block.append(Paragraph(f"<b>{q}</b>", h2_style))
        qa_block.append(Paragraph(a, body_style))
        qa_block.append(Spacer(1, 4))
        story.append(KeepTogether(qa_block))

    # Build the document
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated PDF: {output_filename}")

if __name__ == "__main__":
    create_pdf()
