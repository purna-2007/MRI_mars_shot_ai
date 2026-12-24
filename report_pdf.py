"""PDF export for generated medical education reports."""

from html import escape
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#0B1B2C")
CYAN = colors.HexColor("#087F99")
INK = colors.HexColor("#24364A")
MUTED = colors.HexColor("#5D6F82")
PALE = colors.HexColor("#EAF5F8")
LINE = colors.HexColor("#D7E1E9")


def build_report_pdf(report):
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=22 * mm,
        bottomMargin=19 * mm,
        title="NEUROVANTA AI Medical Education Report",
        author="NEUROVANTA AI",
    )
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=19,
            leading=23,
            textColor=NAVY,
            alignment=TA_LEFT,
            spaceAfter=4 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=CYAN,
            spaceBefore=5 * mm,
            spaceAfter=2 * mm,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportSubheading",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=NAVY,
            spaceBefore=2.5 * mm,
            spaceAfter=1 * mm,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportBody",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=INK,
            spaceAfter=2.2 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportSmall",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=10,
            textColor=MUTED,
            spaceAfter=1.5 * mm,
        )
    )

    story = [
        Paragraph("NEUROVANTA AI", styles["ReportSmall"]),
        Paragraph("Brain MRI classification review", styles["ReportTitle"]),
        Paragraph(
            "See Beyond the Scan. Understand the Brain.",
            styles["ReportSmall"],
        ),
    ]
    summary = report["scan_summary"]
    generated = report["report_generation"]
    story.append(
        Paragraph(
            "<b>Report source:</b> " + escape(generated["label"]),
            styles["ReportSmall"],
        )
    )
    story.append(
        Paragraph(
            "Experimental educational prototype. The classifier's category is "
            "not a diagnosis; a qualified radiologist must review the original scan.",
            styles["ReportBody"],
        )
    )
    summary_rows = [
        ["Body part", summary["body_part"], "Scan type", summary["scan_type"]],
        [
            "AI category",
            summary["predicted_category"],
            "Model score",
            f"{summary['model_confidence_percent']:.2f}% (not calibrated clinical confidence)",
        ],
        [
            "Analysis date",
            summary["analysis_timestamp"],
            "Image dimensions",
            summary["image_dimensions"],
        ],
    ]
    summary_table = Table(summary_rows, colWidths=[26 * mm, 55 * mm, 26 * mm, 67 * mm])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE),
                ("TEXTCOLOR", (0, 0), (0, -1), CYAN),
                ("TEXTCOLOR", (2, 0), (2, -1), CYAN),
                ("TEXTCOLOR", (1, 0), (1, -1), INK),
                ("TEXTCOLOR", (3, 0), (3, -1), INK),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("LEADING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend(
        [
            Paragraph("A. Scan summary", styles["ReportHeading"]),
            summary_table,
            Spacer(1, 2 * mm),
        ]
    )

    story.append(
        Paragraph(
            "<b>Safety note:</b> This educational model output is not a "
            "diagnosis or clinical certainty. Tumor size, exact location, "
            "grade, stage, tissue damage, and other abnormalities are not "
            "assessed; a qualified radiologist must review the original scan.",
            styles["ReportBody"],
        )
    )
    story.append(Paragraph("Education references", styles["ReportHeading"]))
    for source in report["sources"]:
        title = escape(source["title"])
        organization = escape(source["organization"])
        url = escape(source["url"], quote=True)
        story.append(
            Paragraph(
                f'<link href="{url}" color="#087F99"><u>{title}</u></link> '
                f"— {organization}",
                styles["ReportSmall"],
            )
        )
    def draw_page(canvas, _document):
        canvas.saveState()
        width, height = A4
        canvas.setStrokeColor(LINE)
        canvas.line(18 * mm, height - 14 * mm, width - 18 * mm, height - 14 * mm)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.setFillColor(CYAN)
        canvas.drawString(18 * mm, height - 11 * mm, "NEUROVANTA AI")
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(
            width - 18 * mm,
            11 * mm,
            f"Educational prototype only  |  Page {canvas.getPageNumber()}",
        )
        canvas.restoreState()

    document.build(story, onFirstPage=draw_page, onLaterPages=draw_page)
    buffer.seek(0)
    return buffer
