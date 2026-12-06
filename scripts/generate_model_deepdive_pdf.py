"""
Generate an in-depth, readable technical + intuitive PDF explaining the inner
workings of MatchIQ's ML model (lgbm_calibrated_v2) from raw records to 1-to-1 resolution.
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
            self.drawString(50, 758, "MatchIQ — In-Depth Model Architecture & Mechanics (lgbm_calibrated_v2)")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(50, 750, 562, 750)

        self.drawRightString(562, 34, f"Page {self._pageNumber} of {page_count}")
        self.drawString(50, 34, "Core ML Reference — pipeline.py · builder.py · train.py · calibration.py · resolution.py")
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


def styled_table(rows, col_widths, highlight_last=False):
    tbl = Table(rows, colWidths=col_widths, repeatRows=1)
    cmds = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('PADDING', (0, 0), (-1, -1), 5.5),
    ]
    if highlight_last:
        cmds.append(('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#EFF6FF")))
    tbl.setStyle(TableStyle(cmds))
    return tbl


def create_pdf(output_filename=None):
    if output_filename is None:
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        output_filename = os.path.join(repo_root, "MatchIQ_Model_Deep_Dive.pdf")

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
        spaceBefore=11, spaceAfter=5, keepWithNext=True
    )
    h2_style = ParagraphStyle(
        'H2', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=10.8, leading=14,
        textColor=colors.HexColor("#0369A1"),
        spaceBefore=7, spaceAfter=3, keepWithNext=True
    )
    body_style = ParagraphStyle(
        'Body', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9.3, leading=13.5,
        textColor=colors.HexColor("#334155"), spaceAfter=5
    )
    bullet_style = ParagraphStyle(
        'Bullet', parent=body_style,
        leftIndent=14, firstLineIndent=-9, spaceAfter=3
    )
    callout_style = ParagraphStyle(
        'Callout', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9.2, leading=13.3,
        textColor=colors.HexColor("#1E293B")
    )
    th_style = ParagraphStyle(
        'TH', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=8.3, leading=10.8,
        textColor=colors.white
    )
    td_style = ParagraphStyle(
        'TD', parent=styles['Normal'],
        fontName='Helvetica', fontSize=8.3, leading=11.3,
        textColor=colors.HexColor("#1E293B")
    )
    td_bold = ParagraphStyle(
        'TDBold', parent=td_style,
        fontName='Helvetica-Bold', textColor=colors.HexColor("#0F172A")
    )

    story = []

    # Cover Header
    story.append(Paragraph("Inside the MatchIQ Model (lgbm_calibrated_v2)", title_style))
    story.append(Paragraph("An In-Depth Walkthrough: How Raw Messy Rows Become Calibrated 1-to-1 Decisions", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2563EB"), spaceAfter=9))

    story.append(callout_box(
        "<b>Core Idea in One Sentence:</b> MatchIQ does not ask an AI to read two entire tables at once. "
        "Instead, it reframes Record Linkage as <b>Pairwise Binary Classification</b>: given a candidate pair <i>(Record A, Record B)</i>, "
        "we extract a <b>28-clue comparison vector</b>, pass it through <b>5 cross-validated Isotonic-Calibrated LightGBM tree ensembles</b>, "
        "and resolve scores above <b>0.29</b> and <b>0.80</b> into strict <b>1-to-1 MATCH / REVIEW / NON-MATCH</b> decisions.",
        bg="#EFF6FF", border="#93C5FD", style=callout_style
    ))
    story.append(Spacer(1, 6))

    # --- Stage 1 ---
    story.append(Paragraph("1. Step-by-Step Pipeline Architecture (From Two CSVs to Predictions)", h1_style))
    story.append(Paragraph(
        "In <i>core/matchiq/pipeline.py</i> (<code>run_pipeline</code>), a pair of records travels through 6 distinct transformations before reaching a human decision:",
        body_style
    ))

    pipe_rows = [
        [Paragraph("Stage", th_style), Paragraph("Plain-English Job", th_style), Paragraph("Exact Mechanism in Code", th_style)],
        [Paragraph("<b>1. Normalize</b>", td_bold),
         Paragraph("Make messy formatting consistent before any math runs.", td_style),
         Paragraph("<code>apply_mapping</code> creates <code>_norm_*</code> columns (10-digit phones, city aliases, stripped titles, true blanks).", td_style)],
        [Paragraph("<b>2. Block</b>", td_bold),
         Paragraph("Filter out ~98% of obvious strangers fast so RAM doesn't explode.", td_style),
         Paragraph("Union of <code>block_exact</code>, <code>block_name_key</code> (Metaphone), <code>block_token</code> (max 1,000), optional TF-IDF kNN.", td_style)],
        [Paragraph("<b>3. Feature Vector</b>", td_bold),
         Paragraph("Grade every surviving candidate pair on 28 similarity clues.", td_style),
         Paragraph("<code>build_features</code> outputs 28 float/flag features keeping missing values as <code>NaN</code>, never <code>0.0</code>.", td_style)],
        [Paragraph("<b>4. Tree Ensemble</b>", td_bold),
         Paragraph("100 decision trees vote sequentially on complex non-linear patterns.", td_style),
         Paragraph("<code>LGBMClassifier(n_estimators=100, class_weight='balanced')</code> routes <code>NaN</code> natively.", td_style)],
        [Paragraph("<b>5. Calibrate</b>", td_bold),
         Paragraph("Turn raw tree votes into honest, real-world probabilities.", td_style),
         Paragraph("5-fold <code>CalibratedClassifierCV(method='isotonic', cv=5)</code> (Brier score <b>0.00021</b>).", td_style)],
        [Paragraph("<b>6. 1-to-1 Resolve</b>", td_bold),
         Paragraph("Cut into MATCH / REVIEW / Discard and prevent double-linking.", td_style),
         Paragraph("<code>resolve_one_to_one</code> sorts <code>p &gt;= 0.29</code> descending, locking 1-to-1 links; <code>p &gt;= 0.80</code> = MATCH.", td_style)],
    ]
    story.append(styled_table(pipe_rows, [86, 200, 226]))
    story.append(Spacer(1, 6))

    # --- Worked Example ---
    story.append(Paragraph("2. Follow One Real Pair Through the Model (Concrete Example)", h1_style))
    story.append(Paragraph(
        "Suppose Dataset A has <code>Dr. R. Kumar | (missing phone) | Flat 42 MG Rd, Bangalore</code> and Dataset B has "
        "<code>Rahul Kumaar | 9876543210 | 42 Mahatma Gandhi Road, Bengaluru</code>. How does the model score it near ~96% without getting confused by the missing phone or city rename?",
        body_style
    ))
    story.append(Paragraph("• <b>Normalization:</b> Names become <code>r kumar</code> and <code>rahul kumaar</code>; cities unify to <code>bengaluru</code>; addresses normalize <code>rd -> road</code>. Missing phone becomes <code>None</code>.", bullet_style))
    story.append(Paragraph("• <b>Blocking Rescue:</b> Even though phones can't match (one is blank), <code>block_name_key</code> turns both into Metaphone key <code>KMR_r_bengaluru</code>—catching the pair!", bullet_style))
    story.append(Paragraph("• <b>Clue Vector:</b> <code>name_initial_comp = 1.0</code>, <code>name_phonetic = 1.0</code>, <code>address_house_num = 1.0</code> (both extract <code>42</code>), <code>city_exact = 1.0</code>, while <code>phone_exact = NaN</code> and <code>phone_missing = 1</code>.", bullet_style))
    story.append(Paragraph("• <b>Decision Tree Routing:</b> Because LightGBM sees <code>phone_missing = 1</code> and routes <code>NaN</code> gracefully down the 'phone absent' branch, it checks house number + initials + city instead—scoring well above <code>0.80</code> (<code>MATCH</code>).", bullet_style))
    story.append(Spacer(1, 4))

    # --- Stage 3: 28 Features ---
    story.append(PageBreak())
    story.append(Paragraph("3. Inside the 28-Clue Scorecard (features/builder.py &amp; similarity.py)", h1_style))
    story.append(Paragraph(
        "Because users upload CSVs with arbitrary column names, the model never inspects raw names or column headers. "
        "Instead, <code>model_card.json</code> defines an exact ordered list of <b>28 schema-agnostic features</b>:",
        body_style
    ))

    feat_rows = [
        [Paragraph("Field Group", th_style), Paragraph("Count", th_style), Paragraph("Exact Features &amp; What Each Signal Captures", th_style)],
        [Paragraph("<b>Name</b>", td_bold), Paragraph("10", td_style),
         Paragraph("<code>name_jaro</code> (prefix-weighted typo score), <code>name_levenshtein</code> (edit ratio), <code>name_token_sort</code> (handles word swaps like 'Kumar Rahul'), <code>name_token_set</code> (extra middle words), <code>name_token_jaccard</code>, <code>name_exact</code>, <code>name_initial_comp</code> ('r kumar' ~ 'rahul kumar'), <code>name_phonetic</code> (Metaphone code equality), <code>name_len_diff</code>, <code>name_missing</code>.", td_style)],
        [Paragraph("<b>Address</b>", td_bold), Paragraph("4", td_style),
         Paragraph("<code>address_token_set</code>, <code>address_token_jaccard</code>, <code>address_house_num</code> (regex <code>\\d+</code> equality on the first street/flat number—vital to separate neighbors at #42 vs #44), <code>address_missing</code>.", td_style)],
        [Paragraph("<b>Phone</b>", td_bold), Paragraph("4", td_style),
         Paragraph("<code>phone_exact</code>, <code>phone_edit_dist_le_1</code> (catches 1-digit keypad slip), <code>phone_last_7</code> (survives +91/STD prefix differences), <code>phone_missing</code>.", td_style)],
        [Paragraph("<b>Email</b>", td_bold), Paragraph("4", td_style),
         Paragraph("<code>email_exact</code>, <code>email_local_jaro</code> (Jaro-Winkler on the username before <code>@</code>), <code>email_domain</code> (exact domain match), <code>email_missing</code>.", td_style)],
        [Paragraph("<b>City</b>", td_bold), Paragraph("3", td_style),
         Paragraph("<code>city_exact</code>, <code>city_jaro</code> (survives minor city typos), <code>city_missing</code>.", td_style)],
        [Paragraph("<b>Postcode</b>", td_bold), Paragraph("3", td_style),
         Paragraph("<code>postcode_exact</code>, <code>postcode_first_3</code> (checks 3-digit regional PIN sorting zone), <code>postcode_missing</code>.", td_style)],
    ]
    story.append(styled_table(feat_rows, [72, 38, 402]))
    story.append(Spacer(1, 4))

    story.append(callout_box(
        "<b>Why NaN (Not Zero) Is the Secret Weapon:</b> Every function in <code>similarity.py</code> checks <code>_is_missing</code> and returns <code>np.nan</code> whenever either side is blank. "
        "If we had returned <code>0.0</code> for missing phones, a missing phone would look identical to two totally mismatched phone numbers! Leaving it as <code>NaN</code> + a binary <code>_missing</code> flag lets trees treat absence separately from contradiction.",
        bg="#FFFBEB", border="#FCD34D", style=callout_style
    ))

    story.append(Spacer(1, 6))
    story.append(Paragraph("<b>How Does Blocking Prevent Massive Pairs?</b> Look next to see how ~98% of pairs are pruned before the 28 clues are even calculated.", body_style))

    # --- Section 4: Blocking Mechanics ---
    story.append(Spacer(1, 8))
    story.append(Paragraph("4. Candidate Generation: How Blocking Prevents O(N × M) Explosions", h1_style))
    story.append(Paragraph(
        "Before LightGBM runs a single prediction, <code>combine_blocks</code> merges candidate sets from up to four blockers in <code>blocking/rules.py</code>:",
        body_style
    ))
    story.append(Paragraph("• <b><code>block_exact</code> (Phone &amp; Email):</b> Inner-merges non-null <code>_norm_phone</code> and <code>_norm_email</code> values in linear hash time.", bullet_style))
    story.append(Paragraph("• <b><code>block_name_key</code> (Phonetics + Initial + City):</b> Computes <code>metaphone(last_token) + '_' + first_initial + ('_' + city)</code>. Example: <i>'R. Kumar, Bengaluru'</i> and <i>'Rahul Kumaar, Bengaluru'</i> both land in bucket <code>KMR_r_bengaluru</code>.", bullet_style))
    story.append(Paragraph("• <b><code>block_token</code> (Inverted Word Index, cap = 1,000):</b> Indexes words &gt; 1 character across name + address, but skips any common token whose Cartesian block exceeds <code>max_block_size = 1000</code>—automatically dropping generic tokens like <code>'kumar'</code> or <code>'road'</code>.", bullet_style))
    story.append(Paragraph("• <b><code>block_tfidf_knn</code> (Optional Sparse Cosine Neighbors):</b> Uses character 3-grams (<code>char_wb</code>) and chunked 500-row sparse nearest neighbors. Enabled during offline benchmarks; disabled by default in web runtime (<code>enable_tfidf=False</code>) to stay well within Render's 512 MB RAM ceiling.", bullet_style))
    story.append(Spacer(1, 5))

    # --- Section 5: LightGBM Internals & Training ---
    story.append(Paragraph("5. Inside LightGBM &amp; How lgbm_calibrated_v2 Was Trained (E5)", h1_style))
    story.append(Paragraph(
        "<b>Why Gradient Boosted Trees Instead of a Linear Weighted Formula?</b> A linear formula like Logistic Regression tries to sum fixed weights across features (<code>w1*name + w2*phone + ...</code>). "
        "When phone is missing, a fixed linear rule weakens and drops to <b>0.9656</b> F1 on Hard Mode (and Simple Rule B2 collapses to <b>0.3377</b> F1). LightGBM builds <b>100 sequential decision trees</b> where each new tree fixes the residual errors of the previous trees:",
        body_style
    ))
    story.append(Paragraph("• <b>Non-Linear Interaction Rules:</b> Trees naturally learn conditional logic like: <i>'IF phone_missing == 1 AND address_house_num == 1 AND name_phonetic == 1 -&gt; boost match score; ELSE IF house_num == 0 -&gt; suspect neighbor/family member.'</i>", bullet_style))
    story.append(Paragraph("• <b>Native Missing-Value Split Routing:</b> Unlike <code>LogisticRegression</code> (which requires zero imputation in <code>train.py</code>) or <code>RandomForestClassifier</code> (which fills <code>-1.0</code>), <code>LGBMClassifier</code> learns the optimal left/right branch specifically for <code>NaN</code> at every tree node.", bullet_style))
    story.append(Paragraph("• <b>Imbalance Protection (<code>class_weight='balanced'</code>):</b> Candidate blocks typically hold ~98% non-matches and ~2% true matches. Balanced weighting scales loss penalties inversely to class frequency so positive matches aren't drowned out.", bullet_style))
    story.append(Spacer(1, 4))

    story.append(Paragraph("<b>Four Pillars of Training Rigor in <code>experiments/run_e05_calibration.py</code>:</b>", body_style))
    train_rows = [
        [Paragraph("Design Choice", th_style), Paragraph("What We Did in Code", th_style), Paragraph("Why It Matters", th_style)],
        [Paragraph("<b>1. Entity-Cluster Splits (60 / 20 / 20)</b>", td_bold),
         Paragraph("Shuffled unique <code>id_A</code> clusters with <code>seed=42</code> into Train (60%), Val (20%), Test (20%).", td_style),
         Paragraph("Zero person/entity overlap between train and test—eliminates pair memorization &amp; leakage.", td_style)],
        [Paragraph("<b>2. 25% Training Field Dropout</b>", td_bold),
         Paragraph("Applied <code>apply_field_dropout(..., 0.25)</code> to Synthetic-India training rows.", td_style),
         Paragraph("Forces trees to stay accurate when phones/emails vanish (Hard-Mode F1 jumped 0.6903 -&gt; 0.9823 in E3).", td_style)],
        [Paragraph("<b>3. Combined Multi-Domain Data</b>", td_bold),
         Paragraph("Concatenated Synthetic-India (dropped) + Febrl4 training splits (no phone/email, 4-digit postcodes -&gt; NaN).", td_style),
         Paragraph("Solved domain shift: Febrl4's CLI review queue plunged from <b>917 down to 46</b> at 100% auto precision.", td_style)],
        [Paragraph("<b>4. Schema Alignment at Inference</b>", td_bold),
         Paragraph("<code>pipeline.py</code> fills any unmapped feature from the 28-col schema with <code>np.nan</code> before scoring.", td_style),
         Paragraph("Model scores any CSV cleanly even if the user only mapped Name + Address + City.", td_style)],
    ]
    story.append(styled_table(train_rows, [120, 195, 197]))
    story.append(Spacer(1, 6))

    # --- Section 6: Calibration & Thresholding ---
    story.append(Paragraph("6. Probability Calibration, Threshold Tuning &amp; 1-to-1 Resolution", h1_style))
    story.append(Paragraph(
        "<b>Stage A — 5-Fold Isotonic Calibration (<code>CalibratedClassifierCV</code>):</b> Raw LightGBM outputs optimize log-odds/ranking, meaning scores tend to cluster artificially near 0 and 1. "
        "Wrapping LightGBM with <code>method='isotonic', cv=5</code> splits training data into 5 folds, gathers out-of-fold raw predictions, and fits a <b>non-decreasing step function (Isotonic Regression)</b> that maps raw scores to empirical match rates. Inference averages all 5 calibrated models.",
        body_style
    ))

    cal_rows = [
        [Paragraph("Confidence Bin", th_style), Paragraph("Low (~0.00)", th_style), Paragraph("Mid (~0.46)", th_style), Paragraph("Borderline (~0.75)", th_style), Paragraph("High (~0.87)", th_style), Paragraph("Top (~0.999)", th_style)],
        [Paragraph("<b>Mean Predicted Prob</b>", td_bold), Paragraph("0.0002", td_style), Paragraph("0.4573", td_style), Paragraph("0.7507", td_style), Paragraph("0.8663", td_style), Paragraph("0.9991", td_style)],
        [Paragraph("<b>Actual True Match Rate</b>", td_bold), Paragraph("0.0001", td_style), Paragraph("0.6667*", td_style), Paragraph("0.8000", td_style), Paragraph("0.8889", td_style), Paragraph("0.9984", td_style)],
    ]
    story.append(styled_table(cal_rows, [132, 76, 76, 76, 76, 76]))
    story.append(Paragraph("<i>*Mid-range bins contain very few samples (most test pairs fall cleanly at 0.00 or 0.999). Overall combined test metrics from model_card.json: Brier Score = 0.00021, PR-AUC = 0.999159, ROC-AUC = 0.999983.</i>", ParagraphStyle('Fn', parent=body_style, fontSize=7.9, textColor=colors.HexColor("#64748B"), spaceBefore=2, spaceAfter=5)))

    story.append(Paragraph(
        "<b>Stage B — Validation Threshold Selection (<code>select_thresholds</code>):</b> Sweeps <code>[0.05..0.99]</code> strictly on the validation set:",
        body_style
    ))
    story.append(Paragraph("• <b><code>T_match = 0.80</code>:</b> Lowest threshold &ge; 0.80 achieving &ge; 98.5% auto-accept precision. Above 0.80 -&gt; <b>MATCH</b> (test set: <b>99.76%</b> precision, <b>98.05%</b> recall, <b>98.90%</b> F1).", bullet_style))
    story.append(Paragraph("• <b><code>T_review = 0.29</code>:</b> Highest threshold &le; 0.45 keeping &ge; 99% retained recall. Between 0.29 and 0.80 -&gt; <b>REVIEW</b> (only <b>20</b> borderline pairs on combined test set; <b>4</b> India + <b>16</b> Febrl4). Below 0.29 -&gt; <b>NON-MATCH</b>.", bullet_style))
    story.append(Paragraph(
        "<b>Stage C — Greedy 1-to-1 Conflict Resolution (<code>resolve_one_to_one</code>):</b> Filters pairs with <code>probability &gt;= 0.29</code>, sorts descending by probability, and walks top-to-bottom tracking <code>seen_a</code> and <code>seen_b</code>. "
        "Each candidate <code>(id_A, id_B)</code> is accepted only if neither record has been claimed—preventing 1-to-many collisions in O(K log K) milliseconds.",
        body_style
    ))

    story.append(callout_box(
        "<b>Runtime Speed &amp; Verification Summary:</b> Inference scores candidates in <b>~0.101s</b> on Synthetic-India CV; full end-to-end <b>50k x 55k</b> pipeline runs in <b>13.356s</b> (<b>99.9957%</b> pair reduction); and all <b>157</b> pytest unit/pipeline checks verify normalization, blocking, features, calibration, and resolution.",
        bg="#F0FDF4", border="#86EFAC", style=callout_style
    ))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated PDF: {output_filename}")


if __name__ == "__main__":
    create_pdf()
