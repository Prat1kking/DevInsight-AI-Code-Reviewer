import hashlib
import html
import io
from datetime import datetime

import plotly.graph_objects as go
import requests
import streamlit as st

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Preformatted,
    SimpleDocTemplate,
)


# ============================================================
# PAGE
# ============================================================

st.set_page_config(
    page_title="DevInsight AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


BACKEND_URL = "http://127.0.0.1:5000"


LANGUAGES = [
    "Python",
    "JavaScript",
    "Java",
    "C++",
    "SQL",
]


CODE_LANGUAGES = {
    "Python": "python",
    "JavaScript": "javascript",
    "Java": "java",
    "C++": "cpp",
    "SQL": "sql",
}


# ============================================================
# LANGUAGE-SPECIFIC SAMPLES
# ============================================================

SAMPLES = {

    "Python": {

        "bug": '''def calculate_total(prices):
    total = 0

    for price in prices:
        total += item_price

    print(discount)
    return total

print(calculate_total([100, 200, 300]))''',

        "security": '''import sqlite3

username = input("Enter username: ")

connection = sqlite3.connect("users.db")

query = "SELECT * FROM users WHERE username = '" + username + "'"

cursor = connection.cursor()
cursor.execute(query)

for row in cursor.fetchall():
    print(row)

connection.close()''',

        "clean": '''from typing import Iterable


def calculate_total(
    prices: Iterable[float],
) -> float:

    return sum(prices)


prices = [
    100.0,
    200.0,
    300.0,
]

total = calculate_total(
    prices
)

print(
    f"Total: {total:.2f}"
)''',
    },


    "JavaScript": {

        "bug": '''function calculateTotal(prices) {
    let total = 0;

    for (const price of prices) {
        total += price;
    }

    console.log(discountedTotal);

    return total;
}

console.log(
    calculateTotal([100, 200, 300])
);''',

        "security": '''const username = userInput;

const query =
    "SELECT * FROM users WHERE username = '" +
    username +
    "'";

db.query(
    query,
    function(error, rows) {
        if (error) {
            console.error(error);
            return;
        }

        console.log(rows);
    }
);''',

        "clean": '''function calculateTotal(prices) {
    if (!Array.isArray(prices)) {
        throw new TypeError(
            "prices must be an array"
        );
    }

    return prices.reduce(
        (total, price) =>
            total + Number(price),
        0
    );
}

const prices = [
    100,
    200,
    300
];

console.log(
    calculateTotal(prices)
);''',
    },


    "Java": {

        "bug": '''public class Main {

    public static void main(String[] args) {

        int amount = 100;
        int quantity = 0;

        int price = amount / quantity;

        System.out.println(price);
    }
}''',

        "security": '''import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.Statement;

public class Main {

    public static void findUser(
        Connection connection,
        String username
    ) throws Exception {

        Statement statement =
            connection.createStatement();

        String query =
            "SELECT * FROM users WHERE username = '"
            + username
            + "'";

        ResultSet result =
            statement.executeQuery(query);

        while (result.next()) {
            System.out.println(
                result.getString("username")
            );
        }
    }
}''',

        "clean": '''public class Main {

    public static double calculateTotal(
        double[] prices
    ) {

        double total = 0.0;

        for (double price : prices) {
            total += price;
        }

        return total;
    }

    public static void main(String[] args) {

        double[] prices = {
            100.0,
            200.0,
            300.0
        };

        System.out.printf(
            "Total: %.2f%n",
            calculateTotal(prices)
        );
    }
}''',
    },


    "C++": {

        "bug": '''#include <iostream>

int main() {

    int value = 10;

    std::cout << total << std::endl;

    return 0;
}''',

        "security": '''#include <iostream>
#include <string>

int main() {

    std::string username;

    std::cin >> username;

    std::string query =
        "SELECT * FROM users WHERE username = '"
        + username
        + "'";

    std::cout << query << std::endl;

    return 0;
}''',

        "clean": '''#include <iostream>
#include <vector>

double calculateTotal(
    const std::vector<double>& prices
) {

    double total = 0.0;

    for (double price : prices) {
        total += price;
    }

    return total;
}

int main() {

    std::vector<double> prices = {
        100.0,
        200.0,
        300.0
    };

    std::cout
        << "Total: "
        << calculateTotal(prices)
        << std::endl;

    return 0;
}''',
    },


    "SQL": {

        "bug": '''SELECT
    id,
    username,
    email
FROM users
WHERE
ORDER BY id;''',

        "security": '''SELECT
    id,
    username,
    email
FROM users
WHERE username = 'admin'
   OR '1' = '1';''',

        "clean": '''SELECT
    id,
    username,
    email
FROM users
WHERE active = TRUE
ORDER BY username ASC;''',
    },
}


# ============================================================
# SESSION
# ============================================================

if "language" not in st.session_state:
    st.session_state.language = "Python"

if "source_code" not in st.session_state:
    st.session_state.source_code = (
        SAMPLES["Python"]["bug"]
    )

if "editor_version" not in st.session_state:
    st.session_state.editor_version = 0

if "review_result" not in st.session_state:
    st.session_state.review_result = None

if "audit_id" not in st.session_state:
    st.session_state.audit_id = ""

if "audit_time" not in st.session_state:
    st.session_state.audit_time = ""


# ============================================================
# CSS
# ============================================================

st.markdown(
    """
<style>

.stApp {
    background: #F4F7FA;
}

.block-container {
    max-width: 1550px;
    padding-top: 1rem;
    padding-bottom: 1rem;
}

.app-header {
    background: linear-gradient(
        135deg,
        #102033,
        #17324F,
        #1D5263
    );

    border-radius: 17px;
    padding: 23px 28px;
    margin-bottom: 16px;
}

.app-header h1 {
    color: #FFFFFF !important;
    margin: 0;
    font-size: 32px;
    font-weight: 800;
}

.app-header p {
    color: #DCE7F1 !important;
    margin: 7px 0 0;
    font-size: 14px;
}

.card {
    background: #FFFFFF;
    border: 1px solid #D7DEE7;
    border-radius: 15px;
    padding: 15px;
    margin-bottom: 12px;
    box-shadow: 0 3px 12px rgba(16,32,51,0.04);
}

.card-title {
    color: #102033 !important;
    font-size: 16px;
    font-weight: 760;
    margin-bottom: 5px;
}

.card-subtitle {
    color: #64748B !important;
    font-size: 12px;
    margin-bottom: 10px;
}

.issue {
    background: #FFFFFF;
    border: 1px solid #D7DEE7;
    border-left-width: 5px;
    border-radius: 10px;
    padding: 11px 13px;
    margin-bottom: 8px;
}

.issue-critical {
    border-left-color: #C92A2A;
}

.issue-warning {
    border-left-color: #B76E00;
}

.issue-info {
    border-left-color: #155EEF;
}

.issue-title {
    color: #172433 !important;
    font-size: 13px;
    font-weight: 740;
}

.issue-description {
    color: #4B5C70 !important;
    font-size: 12px;
    line-height: 1.5;
    margin-top: 6px;
}

.badge {
    display: inline-block;
    border-radius: 999px;
    padding: 3px 7px;
    margin-left: 5px;
    font-size: 9px;
    font-weight: 800;
}

.badge-critical {
    color: #8B1E1E;
    background: #FDECEC;
}

.badge-warning {
    color: #7A4A00;
    background: #FFF4DB;
}

.badge-info {
    color: #123E92;
    background: #EAF1FF;
}

.badge-type {
    color: #344054;
    background: #EEF2F6;
}

.summary {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 12px;
    color: #253447 !important;
    font-size: 13px;
    line-height: 1.55;
}

.repair {
    background: #EAF8F2;
    border: 1px solid #B9E4CF;
    color: #075E42 !important;
    border-radius: 10px;
    padding: 10px;
    margin-bottom: 10px;
    font-size: 12px;
    font-weight: 700;
}

.stTextArea textarea {
    background: #0F172A !important;
    color: #F8FAFC !important;
    border: 1px solid #334155 !important;
    border-radius: 11px !important;
    font-family: Consolas, "Courier New", monospace !important;
    font-size: 12.5px !important;
    line-height: 1.55 !important;
}

.stTextArea textarea::placeholder {
    color: #A8B3C2 !important;
}

.stSelectbox label {
    color: #172433 !important;
    font-weight: 700 !important;
}

.stButton > button {
    border-radius: 9px !important;
    font-weight: 700 !important;
    min-height: 39px !important;
}

.audit-button button {
    background: #102033 !important;
    color: #FFFFFF !important;
}

.download-button button {
    background: #087F5B !important;
    color: #FFFFFF !important;
}

div[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #D7DEE7;
    border-radius: 11px;
    padding: 9px 11px;
}

div[data-testid="stMetricLabel"] {
    color: #64748B !important;
    font-size: 11px !important;
}

div[data-testid="stMetricValue"] {
    color: #102033 !important;
    font-size: 21px !important;
}

</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# HELPERS
# ============================================================

def change_language():

    language = st.session_state.language

    st.session_state.source_code = (
        SAMPLES[language]["bug"]
    )

    st.session_state.editor_version += 1

    st.session_state.review_result = None
    st.session_state.audit_id = ""


def load_sample(sample_type):

    language = st.session_state.language

    st.session_state.source_code = (
        SAMPLES[language][sample_type]
    )

    st.session_state.editor_version += 1

    st.session_state.review_result = None
    st.session_state.audit_id = ""

    st.session_state.audit_time = ""


def backend_health():

    try:

        response = requests.get(
            f"{BACKEND_URL}/health",
            timeout=2,
        )

        return response.ok

    except requests.RequestException:

        return False


def perform_review(
    language,
    code,
):

    response = requests.post(
        f"{BACKEND_URL}/review",
        json={
            "language": language,
            "code": code,
        },
        timeout=120,
    )

    if response.status_code != 200:

        try:
            payload = response.json()
        except ValueError:
            payload = {}

        raise RuntimeError(
            payload.get(
                "message",
                payload.get(
                    "error",
                    response.text,
                ),
            )
        )

    return (
        response.json(),
        response.headers.get(
            "X-DevInsight-Audit-ID",
            "",
        ),
    )


def severity_icon(
    severity
):

    return {
        "critical": "🔴",
        "warning": "🟠",
        "info": "🔵",
    }.get(
        severity,
        "🔵",
    )


# ============================================================
# PDF
# ============================================================

def build_pdf(
    result,
    language,
    audit_id,
    audit_time,
):

    output = io.BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="DevInsight AI Technical Code Audit",
        author="DevInsight AI",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "Title",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=21,
        textColor=colors.HexColor("#102033"),
        alignment=TA_CENTER,
        spaceAfter=5,
    )

    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=colors.HexColor("#64748B"),
        alignment=TA_CENTER,
        spaceAfter=12,
    )

    heading = ParagraphStyle(
        "Heading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11.5,
        textColor=colors.HexColor("#102033"),
        spaceBefore=7,
        spaceAfter=6,
    )

    body = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#344054"),
    )

    code_style = ParagraphStyle(
        "Code",
        parent=styles["Code"],
        fontName="Courier",
        fontSize=6.5,
        leading=8.5,
        textColor=colors.HexColor("#E2E8F0"),
    )

    story = []

    story.append(
        Paragraph(
            "DEVINSIGHT AI",
            subtitle_style,
        )
    )

    story.append(
        Paragraph(
            "Technical Code Audit",
            title_style,
        )
    )

    story.append(
        Paragraph(
            "AI-Powered Code Review & Security Assessment",
            subtitle_style,
        )
    )

    metadata = [
        [
            Paragraph(
                "<b>Audit ID</b>",
                body,
            ),
            Paragraph(
                html.escape(audit_id),
                body,
            ),
        ],
        [
            Paragraph(
                "<b>Timestamp</b>",
                body,
            ),
            Paragraph(
                html.escape(audit_time),
                body,
            ),
        ],
        [
            Paragraph(
                "<b>Language</b>",
                body,
            ),
            Paragraph(
                html.escape(language),
                body,
            ),
        ],
    ]

    table = Table(
        metadata,
        colWidths=[
            38 * mm,
            126 * mm,
        ],
    )

    table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, -1),
                    colors.HexColor("#F1F5F9"),
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.HexColor("#CBD5E1"),
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    6,
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    6,
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    6,
                ),
            ]
        )
    )

    story.append(table)

    story.append(
        Spacer(
            1,
            8,
        )
    )

    score_table = Table(
        [
            [
                Paragraph(
                    "<b>Score</b>",
                    body,
                ),
                Paragraph(
                    f"<b>{result['score']}/10</b>",
                    body,
                ),
            ],
            [
                Paragraph(
                    "<b>Label</b>",
                    body,
                ),
                Paragraph(
                    html.escape(
                        result["label"]
                    ),
                    body,
                ),
            ],
            [
                Paragraph(
                    "<b>Time Complexity</b>",
                    body,
                ),
                Paragraph(
                    html.escape(
                        result["time_complexity"]
                    ),
                    body,
                ),
            ],
            [
                Paragraph(
                    "<b>Space Complexity</b>",
                    body,
                ),
                Paragraph(
                    html.escape(
                        result["space_complexity"]
                    ),
                    body,
                ),
            ],
        ],
        colWidths=[
            45 * mm,
            119 * mm,
        ],
    )

    score_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, -1),
                    colors.HexColor("#102033"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (0, -1),
                    colors.white,
                ),
                (
                    "BACKGROUND",
                    (1, 0),
                    (-1, -1),
                    colors.HexColor("#F8FAFC"),
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.HexColor("#CBD5E1"),
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    6,
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    6,
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    6,
                ),
            ]
        )
    )

    story.append(
        Paragraph(
            "Audit Scorecard",
            heading,
        )
    )

    story.append(
        score_table
    )

    story.append(
        Paragraph(
            "Executive Summary",
            heading,
        )
    )

    story.append(
        Paragraph(
            html.escape(
                result["summary"]
            ),
            body,
        )
    )

    story.append(
        Paragraph(
            "Detected Findings",
            heading,
        )
    )

    issues = result.get(
        "issues",
        [],
    )

    if not issues:

        story.append(
            Paragraph(
                "No issues were detected.",
                body,
            )
        )

    else:

        rows = [
            [
                Paragraph(
                    "<b>Line</b>",
                    body,
                ),
                Paragraph(
                    "<b>Severity</b>",
                    body,
                ),
                Paragraph(
                    "<b>Type</b>",
                    body,
                ),
                Paragraph(
                    "<b>Description</b>",
                    body,
                ),
            ]
        ]

        for issue in issues:

            rows.append(
                [
                    Paragraph(
                        str(
                            issue["line"]
                        ),
                        body,
                    ),
                    Paragraph(
                        issue[
                            "severity"
                        ].upper(),
                        body,
                    ),
                    Paragraph(
                        html.escape(
                            issue["type"]
                        ),
                        body,
                    ),
                    Paragraph(
                        html.escape(
                            issue["description"]
                        ),
                        body,
                    ),
                ]
            )

        issue_table = Table(
            rows,
            repeatRows=1,
            colWidths=[
                12 * mm,
                23 * mm,
                31 * mm,
                98 * mm,
            ],
        )

        issue_table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#102033"),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white,
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.3,
                        colors.HexColor("#CBD5E1"),
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "TOP",
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        5,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        5,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        5,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        5,
                    ),
                ]
            )
        )

        story.append(
            issue_table
        )

    story.append(
        Paragraph(
            "Repair / Refactored Code",
            heading,
        )
    )

    repaired = result.get(
        "refactored_code",
        "",
    )

    repair_lines = repaired.splitlines()

    if len(repair_lines) > 120:

        repair_lines = repair_lines[:120]

        repair_lines.append(
            "# PDF preview truncated after 120 lines."
        )

    code_table = Table(
        [
            [
                Preformatted(
                    "\n".join(repair_lines),
                    code_style,
                )
            ]
        ],
        colWidths=[
            164 * mm
        ],
    )

    code_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, -1),
                    colors.HexColor("#0F172A"),
                ),
                (
                    "BOX",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.HexColor("#334155"),
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    8,
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    8,
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    8,
                ),
            ]
        )
    )

    story.append(
        code_table
    )

    story.append(
        Spacer(
            1,
            8,
        )
    )

    story.append(
        Paragraph(
            (
                "Verification: generated through static "
                "source-code analysis and AI-assisted review. "
                "Submitted code was not executed."
            ),
            body,
        )
    )

    def footer(
        canvas,
        doc,
    ):

        canvas.saveState()

        canvas.setFont(
            "Helvetica",
            7,
        )

        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawString(
            15 * mm,
            7 * mm,
            "DevInsight AI Technical Code Audit",
        )

        canvas.drawRightString(
            A4[0] - 15 * mm,
            7 * mm,
            f"Page {doc.page}",
        )

        canvas.restoreState()

    document.build(
        story,
        onFirstPage=footer,
        onLaterPages=footer,
    )

    return output.getvalue()


# ============================================================
# HEADER
# ============================================================

st.markdown(
    """
<div class="app-header">
    <h1>🛡️ DevInsight AI</h1>
    <p>
        AI-Powered Code Reviewer & Security Auditor
        • Syntax • Runtime • Security • Big-O
    </p>
</div>
""",
    unsafe_allow_html=True,
)


# ============================================================
# MAIN TWO-COLUMN DESIGN
# ============================================================

left, right = st.columns(
    [0.95, 1.05],
    gap="large",
)


# ============================================================
# LEFT — SOURCE
# ============================================================

with left:

    st.markdown(
        """
<div class="card">
<div class="card-title">
Source Code Workspace
</div>
<div class="card-subtitle">
Change the language to load that language's actual sample code.
</div>
</div>
""",
        unsafe_allow_html=True,
    )

    st.selectbox(
        "Programming Language",
        LANGUAGES,
        key="language",
        on_change=change_language,
    )

    current_language = (
        st.session_state.language
    )

    st.markdown(
        '<div class="card"><div class="card-title">Audit Presets</div></div>',
        unsafe_allow_html=True,
    )

    p1, p2, p3 = st.columns(3)

    with p1:

        if st.button(
            "🐞 Critical Bug",
            use_container_width=True,
        ):

            load_sample(
                "bug"
            )

            st.rerun()

    with p2:

        if st.button(
            "🔐 Security Bug",
            use_container_width=True,
        ):

            load_sample(
                "security"
            )

            st.rerun()

    with p3:

        if st.button(
            "✨ Clean Code",
            use_container_width=True,
        ):

            load_sample(
                "clean"
            )

            st.rerun()

    editor_key = (
        "editor_"
        + str(
            st.session_state.editor_version
        )
    )

    source_code = st.text_area(
        "Source Code",
        value=st.session_state.source_code,
        key=editor_key,
        height=590,
        placeholder=(
            "Paste source code here..."
        ),
    )

    st.session_state.source_code = (
        source_code
    )

    e1, e2 = st.columns(2)

    with e1:

        st.caption(
            f"Language: **{current_language}**"
        )

    with e2:

        st.caption(
            f"Lines: **{len(source_code.splitlines())}**"
        )

    st.markdown(
        '<div class="audit-button">',
        unsafe_allow_html=True,
    )

    run_audit = st.button(
        "🔎 Run Enterprise Code Audit",
        use_container_width=True,
    )

    st.markdown(
        "</div>",
        unsafe_allow_html=True,
    )


# ============================================================
# AUDIT ACTION
# ============================================================

if run_audit:

    if not source_code.strip():

        st.error(
            "Enter source code first.",
            icon="⚠️",
        )

    elif not backend_health():

        st.error(
            (
                "Backend is offline. Start "
                "python app.py in Terminal 1."
            ),
            icon="🔌",
        )

    else:

        with st.spinner(
            "DevInsight AI is auditing the code..."
        ):

            try:

                result, audit_id = perform_review(
                    current_language,
                    source_code,
                )

                st.session_state.review_result = (
                    result
                )

                st.session_state.audit_id = (
                    audit_id
                    or hashlib.sha256(
                        source_code.encode(
                            "utf-8"
                        )
                    ).hexdigest()[:16].upper()
                )

                st.session_state.audit_time = (
                    datetime.now().strftime(
                        "%d %b %Y • %I:%M:%S %p"
                    )
                )

            except requests.Timeout:

                st.error(
                    "Audit timed out.",
                    icon="⏱️",
                )

            except requests.RequestException as error:

                st.error(
                    f"Connection error: {error}",
                    icon="🔌",
                )

            except Exception as error:

                st.error(
                    f"Audit failed: {error}",
                    icon="❌",
                )


# ============================================================
# RIGHT — RESULTS
# ============================================================

with right:

    result = st.session_state.review_result

    if result is None:

        st.markdown(
            """
<div class="card">
<div class="card-title">
Audit Control Center
</div>
<div class="card-subtitle">
Run an audit from the left. Results stay on this side.
</div>
</div>
""",
            unsafe_allow_html=True,
        )

        st.info(
            "Select a language, choose a preset, then run the audit.",
            icon="🛡️",
        )

    else:

        score = int(
            result.get(
                "score",
                0,
            )
        )

        label = result.get(
            "label",
            "Poor",
        )

        issues = result.get(
            "issues",
            [],
        )

        critical_count = sum(
            1
            for issue in issues
            if issue.get(
                "severity"
            ) == "critical"
        )

        warning_count = sum(
            1
            for issue in issues
            if issue.get(
                "severity"
            ) == "warning"
        )

        info_count = sum(
            1
            for issue in issues
            if issue.get(
                "severity"
            ) == "info"
        )

        st.markdown(
            """
<div class="card">
<div class="card-title">
Audit Results
</div>
<div class="card-subtitle">
Complete analysis for the selected source language.
</div>
</div>
""",
            unsafe_allow_html=True,
        )

        # ----------------------------------------------------
        # Top Metrics
        # ----------------------------------------------------

        m1, m2, m3, m4 = st.columns(4)

        with m1:

            st.metric(
                "Health",
                f"{score}/10",
                label,
            )

        with m2:

            st.metric(
                "Critical",
                critical_count,
            )

        with m3:

            st.metric(
                "Warning",
                warning_count,
            )

        with m4:

            st.metric(
                "Total",
                len(issues),
            )

        # ----------------------------------------------------
        # Gauge
        # ----------------------------------------------------

        gauge_color = (
            "#C92A2A"
            if score <= 2
            else (
                "#B76E00"
                if score <= 7
                else "#087F5B"
            )
        )

        gauge = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=score,
                number={
                    "suffix": "/10",
                    "font": {
                        "size": 30,
                        "color": "#102033",
                    },
                },
                title={
                    "text": label,
                    "font": {
                        "size": 18,
                        "color": "#102033",
                    },
                },
                gauge={
                    "axis": {
                        "range": [
                            0,
                            10,
                        ],
                    },
                    "bar": {
                        "color": gauge_color,
                        "thickness": 0.25,
                    },
                    "bgcolor": "#EEF2F6",
                    "bordercolor": "#CBD5E1",
                    "borderwidth": 1,
                    "steps": [
                        {
                            "range": [
                                0,
                                2,
                            ],
                            "color": "#FDECEC",
                        },
                        {
                            "range": [
                                2,
                                5,
                            ],
                            "color": "#FFF4DB",
                        },
                        {
                            "range": [
                                5,
                                8,
                            ],
                            "color": "#F3F6FB",
                        },
                        {
                            "range": [
                                8,
                                10,
                            ],
                            "color": "#EAF8F2",
                        },
                    ],
                },
            )
        )

        gauge.update_layout(
            height=220,
            margin={
                "l": 5,
                "r": 5,
                "t": 45,
                "b": 5,
            },
            paper_bgcolor="rgba(0,0,0,0)",
        )

        st.plotly_chart(
            gauge,
            use_container_width=True,
        )

        # ----------------------------------------------------
        # Tabs keep everything on right side.
        # ----------------------------------------------------

        overview_tab, findings_tab, repair_tab, pdf_tab = st.tabs(
            [
                "📊 Overview",
                "🔎 Findings",
                "🔧 Repair Code",
                "📄 PDF Report",
            ]
        )

        # ----------------------------------------------------
        # OVERVIEW
        # ----------------------------------------------------

        with overview_tab:

            st.markdown(
                '<div class="card">',
                unsafe_allow_html=True,
            )

            st.markdown(
                '<div class="card-title">Executive Summary</div>',
                unsafe_allow_html=True,
            )

            st.markdown(
                f"""
<div class="summary">
{html.escape(
    result.get(
        "summary",
        "",
    )
)}
</div>
""",
                unsafe_allow_html=True,
            )

            st.write("")

            c1, c2 = st.columns(2)

            with c1:

                st.metric(
                    "Time Complexity",
                    result.get(
                        "time_complexity",
                        "Unknown",
                    ),
                )

            with c2:

                st.metric(
                    "Space Complexity",
                    result.get(
                        "space_complexity",
                        "Unknown",
                    ),
                )

            st.markdown(
                "</div>",
                unsafe_allow_html=True,
            )

            # Finding type matrix.
            type_names = [
                "Runtime Crash",
                "Syntax Error",
                "Security Flaw",
                "Optimization",
            ]

            type_counts = {
                name: sum(
                    1
                    for issue in issues
                    if issue.get(
                        "type"
                    ) == name
                )
                for name in type_names
            }

            st.markdown(
                '<div class="card">',
                unsafe_allow_html=True,
            )

            st.markdown(
                '<div class="card-title">Finding Types</div>',
                unsafe_allow_html=True,
            )

            for name in type_names:

                st.markdown(
                    f"""
<div style="
display:flex;
justify-content:space-between;
padding:7px 0;
border-bottom:1px solid #E2E8F0;
color:#344054;
font-size:12px;
">
<span>{html.escape(name)}</span>
<b>{type_counts[name]}</b>
</div>
""",
                    unsafe_allow_html=True,
                )

            st.markdown(
                "</div>",
                unsafe_allow_html=True,
            )

        # ----------------------------------------------------
        # FINDINGS
        # ----------------------------------------------------

        with findings_tab:

            if not issues:

                st.success(
                    "No issues detected.",
                    icon="✅",
                )

            else:

                for issue in issues:

                    severity = str(
                        issue.get(
                            "severity",
                            "info",
                        )
                    ).lower()

                    line = html.escape(
                        str(
                            issue.get(
                                "line",
                                0,
                            )
                        )
                    )

                    issue_type = html.escape(
                        str(
                            issue.get(
                                "type",
                                "Optimization",
                            )
                        )
                    )

                    description = html.escape(
                        str(
                            issue.get(
                                "description",
                                "",
                            )
                        )
                    )

                    st.markdown(
                        f"""
<div class="issue issue-{severity}">
<div class="issue-title">
{severity_icon(severity)}
Line {line}

<span class="badge badge-{severity}">
{severity.upper()}
</span>

<span class="badge badge-type">
{issue_type}
</span>
</div>

<div class="issue-description">
{description}
</div>
</div>
""",
                        unsafe_allow_html=True,
                    )

        # ----------------------------------------------------
        # REPAIR
        # ----------------------------------------------------

        with repair_tab:

            repaired_code = result.get(
                "refactored_code",
                "",
            )

            st.markdown(
                """
<div class="repair">
✅ Complete corrected runnable implementation
</div>
""",
                unsafe_allow_html=True,
            )

            st.code(
                repaired_code,
                language=CODE_LANGUAGES.get(
                    current_language,
                    "text",
                ),
                line_numbers=True,
            )

            extension = {
                "Python": "py",
                "JavaScript": "js",
                "Java": "java",
                "C++": "cpp",
                "SQL": "sql",
            }.get(
                current_language,
                "txt",
            )

            st.download_button(
                "⬇️ Download Repaired Code",
                data=repaired_code,
                file_name=(
                    "DevInsight_Repaired."
                    + extension
                ),
                mime="text/plain",
                use_container_width=True,
            )

        # ----------------------------------------------------
        # PDF
        # ----------------------------------------------------

        with pdf_tab:

            audit_id = (
                st.session_state.audit_id
            )

            audit_time = (
                st.session_state.audit_time
                or datetime.now().strftime(
                    "%d %b %Y • %I:%M:%S %p"
                )
            )

            st.markdown(
                f"""
<div class="summary">
<b>Audit ID:</b> {html.escape(audit_id)}
<br>
<b>Generated:</b> {html.escape(audit_time)}
<br>
<b>Language:</b> {html.escape(current_language)}
</div>
""",
                unsafe_allow_html=True,
            )

            st.write("")

            try:

                pdf_bytes = build_pdf(
                    result,
                    current_language,
                    audit_id,
                    audit_time,
                )

                st.markdown(
                    '<div class="download-button">',
                    unsafe_allow_html=True,
                )

                st.download_button(
                    "📄 Download Audit Report (PDF)",
                    data=pdf_bytes,
                    file_name=(
                        "DevInsight_AI_Audit_"
                        f"{audit_id}.pdf"
                    ),
                    mime="application/pdf",
                    use_container_width=True,
                )

                st.markdown(
                    "</div>",
                    unsafe_allow_html=True,
                )

            except Exception as error:

                st.error(
                    f"PDF generation failed: {error}"
                )