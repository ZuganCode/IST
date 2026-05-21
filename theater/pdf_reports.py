import io
from pathlib import Path

from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import Performance, RoleAssignment, Ticket
from .services import actor_workload_report, attendance_report, sales_report

FONT_NAME = 'Helvetica'
_font_registered = False


def _ensure_font():
    global FONT_NAME, _font_registered
    if _font_registered:
        return
    candidates = [
        settings.BASE_DIR / 'static' / 'fonts' / 'Arial.ttf',
        settings.BASE_DIR / 'static' / 'fonts' / 'DejaVuSans.ttf',
        Path(r'C:\Windows\Fonts\arial.ttf'),
        Path(r'C:\Windows\Fonts\Arial.ttf'),
        Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
        Path('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'),
    ]
    for path in candidates:
        if path.exists():
            pdfmetrics.registerFont(TTFont('ISTFont', str(path)))
            FONT_NAME = 'ISTFont'
            _font_registered = True
            return
    _font_registered = True


def _styles():
    _ensure_font()
    base = getSampleStyleSheet()
    return {
        'title': ParagraphStyle(
            'Title',
            parent=base['Heading1'],
            fontName=FONT_NAME,
            fontSize=18,
            alignment=TA_CENTER,
            spaceAfter=16,
            textColor=colors.HexColor('#7c2d12'),
        ),
        'cell': ParagraphStyle(
            'Cell',
            parent=base['Normal'],
            fontName=FONT_NAME,
            fontSize=11,
            leading=14,
        ),
        'label': ParagraphStyle(
            'Label',
            parent=base['Normal'],
            fontName=FONT_NAME,
            fontSize=11,
            leading=14,
            textColor=colors.HexColor('#374151'),
        ),
    }


def _cell(text, style_key='cell'):
    styles = _styles()
    safe = str(text).replace('&', '&amp;').replace('<', '&lt;')
    return Paragraph(safe, styles[style_key])


def _data_table(rows, col_widths=None):
    if col_widths is None:
        col_widths = [55 * mm, 115 * mm]
    table = Table(rows, colWidths=col_widths, repeatRows=0)
    table.setStyle(
        TableStyle(
            [
                ('FONTNAME', (0, 0), (-1, -1), FONT_NAME),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
                ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor('#d1d5db')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
                ('RIGHTPADDING', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def build_pdf(title, rows, headers):
    buffer = io.BytesIO()
    styles = _styles()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=15 * mm,
        topMargin=20 * mm,
    )
    header_row = [_cell(h, 'label') for h in headers]
    data_rows = []
    for row in rows:
        data_rows.append([_cell(row[0], 'label'), _cell(row[1], 'cell')])
    story = [
        Paragraph(title, styles['title']),
        Spacer(1, 6),
        _data_table([header_row] + data_rows),
    ]
    doc.build(story)
    buffer.seek(0)
    return buffer


def schedule_pdf(date_from=None, date_to=None):
    qs = Performance.objects.select_related('play', 'hall', 'event_type')
    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)
    rows = [
        [
            p.play.title,
            p.date.strftime('%d.%m.%Y'),
            p.time.strftime('%H:%M'),
            p.hall.name,
            str(p.ticket_price),
        ]
        for p in qs
    ]
    buffer = io.BytesIO()
    _ensure_font()
    styles = _styles()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm)
    hdr = [_cell(x, 'label') for x in ['Спектакль', 'Дата', 'Время', 'Зал', 'Цена']]
    body = [
        [_cell(r[0]), _cell(r[1]), _cell(r[2]), _cell(r[3]), _cell(r[4])] for r in rows
    ]
    t = Table([hdr] + body, colWidths=[55 * mm, 28 * mm, 22 * mm, 35 * mm, 25 * mm])
    t.setStyle(
        TableStyle(
            [
                ('FONTNAME', (0, 0), (-1, -1), FONT_NAME),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ]
        )
    )
    doc.build([Paragraph('Расписание спектаклей', styles['title']), Spacer(1, 8), t])
    buffer.seek(0)
    return buffer


def cast_pdf(play_id):
    assignments = RoleAssignment.objects.filter(role__play_id=play_id).select_related(
        'role', 'employee', 'employee__rank'
    )
    rows = [
        [
            a.role.play.title,
            a.role.name,
            a.employee.full_name,
            a.employee.rank.name,
        ]
        for a in assignments
    ]
    return build_pdf(
        'Список исполнителей',
        [[r[0], f"{r[1]} — {r[2]}, {r[3]}"] for r in rows],
        ['Спектакль', 'Исполнитель'],
    )


def workload_pdf():
    rows = [
        [
            f"{r['employee__last_name']} {r['employee__first_name']}",
            f"{r['employee__rank__name']}, ролей: {r['roles_count']}",
        ]
        for r in actor_workload_report()
    ]
    return build_pdf('Отчёт по загруженности актёров', rows, ['Сотрудник', 'Загруженность'])


def attendance_pdf(date_from=None, date_to=None):
    rows = [[r['performance__play__title'], str(r['tickets'])] for r in attendance_report(date_from, date_to)]
    return build_pdf('Отчёт по посещаемости', rows, ['Спектакль', 'Билетов'])


def sales_pdf(date_from=None, date_to=None):
    data = sales_report(date_from, date_to)
    rows = [[str(data['count'] or 0), f"{data['total'] or 0} руб."]]
    return build_pdf('Отчёт по доходам', rows, ['Количество билетов', 'Сумма'])


def ticket_pdf(ticket):
    _ensure_font()
    buffer = io.BytesIO()
    styles = _styles()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=25 * mm,
        rightMargin=25 * mm,
        topMargin=25 * mm,
        bottomMargin=20 * mm,
    )

    perf = ticket.performance
    rows = [
        [_cell('Спектакль', 'label'), _cell(perf.play.title, 'cell')],
        [_cell('Дата', 'label'), _cell(perf.date.strftime('%d.%m.%Y'), 'cell')],
        [_cell('Время', 'label'), _cell(perf.time.strftime('%H:%M'), 'cell')],
        [_cell('Зал', 'label'), _cell(perf.hall.name, 'cell')],
        [
            _cell('Место', 'label'),
            _cell(
                f"Ряд {ticket.hall_seat.row.number}, место {ticket.hall_seat.seat.number}",
                'cell',
            ),
        ],
        [_cell('Цена', 'label'), _cell(f'{ticket.price} руб.', 'cell')],
        [
            _cell('Дата продажи', 'label'),
            _cell(ticket.sold_at.strftime('%d.%m.%Y %H:%M'), 'cell'),
        ],
    ]

    story = [
        Paragraph(f'<b>Билет №{ticket.pk}</b>', styles['title']),
        Paragraph(
            f'<para align="center"><font name="{FONT_NAME}" size="10">'
            f'{perf.play.author}</font></para>',
            styles['cell'],
        ),
        Spacer(1, 12),
        _data_table(rows),
        Spacer(1, 20),
        Paragraph(
            f'<para align="center"><font name="{FONT_NAME}" size="9" color="#6b7280">'
            'Приятного просмотра!</font></para>',
            styles['cell'],
        ),
    ]
    doc.build(story)
    buffer.seek(0)
    return buffer
