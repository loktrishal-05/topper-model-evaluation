import io
import json
import os
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak
from backend.report_content import sections


def render(report):
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    candidates = [Path(os.getenv('PDF_FONT_PATH', '')), Path('C:/Windows/Fonts/arial.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]
    font = next((path for path in candidates if path.is_file()), None)
    if font is None:
        raise ValueError('Install a Unicode TrueType font or set PDF_FONT_PATH before exporting PDF.')
    if font:
        if 'TopperUnicode' not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont('TopperUnicode', str(font)))
        for style in styles.byName.values():
            style.fontName = 'TopperUnicode'
    styles['Normal'].fontSize = 9
    styles['Normal'].leading = 14
    document = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=45, title=report.snapshot['name'], author='TOPPER', pageCompression=1)
    s = report.snapshot
    story = []
    def text(value, style='Normal'):
        # Break long evidence blocks into paragraphs so they paginate instead of clipping.
        for line in str(value).splitlines() or ['']:
            story.append(Paragraph(escape(line), styles[style]))
        story.append(Spacer(1, 7))
    text(f'TOPPER / {s["name"]}', 'Title')
    if s['manifest']['dataset'].get('synthetic'):
        text('SYNTHETIC DEMONSTRATION — not a real model benchmark.')
    text(f'Published: {s["published_at"]}')
    text(f'Release decision: {s["decision"]["verdict"]}', 'Heading1')
    for check in s['decision']['checks']:
        text(f'{check["status"]} / {check["name"]}: {check["detail"]}')
    text('Measured comparison', 'Heading1')
    rows = [[Paragraph(label, styles['Normal']) for label in ['Metric / units', 'Baseline', 'Candidate', 'Delta', '95% paired CI']]]
    for metric in s['results']['metrics'].values():
        values = [f'{metric["name"]} / {metric.get("scale", "unavailable")}', metric.get('baseline', 'Unavailable'), metric.get('candidate', 'Unavailable'), metric.get('delta', 'Unavailable'), metric.get('ci', 'Unavailable')]
        rows.append([Paragraph(escape(f'{value:.4f}' if isinstance(value, float) else str(value)), styles['Normal']) for value in values])
    table = Table(rows, colWidths=[130, 70, 70, 70, 110], repeatRows=1)
    table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#eaf3ee')), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LINEBELOW', (0, 0), (-1, -1), .4, colors.HexColor('#dce4e4')), ('TOPPADDING', (0, 0), (-1, -1), 7), ('BOTTOMPADDING', (0, 0), (-1, -1), 7)]))
    story.append(table)
    text('Limitations', 'Heading1')
    for limitation in s['decision']['limitations']:
        text(limitation)
    text('Human evidence', 'Heading1')
    text(json.dumps(s['human'], indent=2))
    text('Failure ledger', 'Heading1')
    for failure in s['failures']:
        text(f'{failure["case_id"]} / {failure["severity"]} / {failure["category"]}: {failure["evidence"]}')
    text('Frozen provenance', 'Heading1')
    text(f'Snapshot SHA-256: {report.checksum}')
    text(f'Manifest SHA-256: {s["manifest"]["checksum"]}')
    text(json.dumps(s['results'].get('environment', {}), indent=2))
    story.append(PageBreak())
    text('Case evidence', 'Heading1')
    for case in s.get('case_evidence', s['manifest']['cases']):
        text(case['id'], 'Heading2')
        for field in ['input', 'reference', 'baseline', 'candidate']:
            text(f'{field.title()}: {case.get(field) or case.get(field + "_artifact", "")}')
    for title, value in sections(s):
        text(title, 'Heading1')
        text(json.dumps(value, ensure_ascii=False, indent=2))
    def footer(canvas, document):
        canvas.setFont('Helvetica', 8)
        canvas.drawString(40, 25, 'TOPPER / immutable evaluation snapshot')
        canvas.drawRightString(A4[0] - 40, 25, str(document.page))
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
