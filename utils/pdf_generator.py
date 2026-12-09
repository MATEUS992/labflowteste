import os
import subprocess
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def gerar_laudo_pdf(
    atendimento: dict,
    itens: list[dict],
    responsavel: dict | None = None,
    output_dir: str | None = None,
    abrir_automaticamente: bool = True,
) -> str:
    base_dir = output_dir or os.getcwd()
    laudos_dir = os.path.join(base_dir, "laudos")
    os.makedirs(laudos_dir, exist_ok=True)

    atendimento_id = atendimento["atendimento_id"]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path = os.path.join(laudos_dir, f"Laudo_LabFlow_{atendimento_id}_{timestamp}.pdf")

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "LabTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=2,
    )
    sub_style = ParagraphStyle(
        "LabSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
    )
    section_style = ParagraphStyle(
        "SectionTitle",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#0369A1"),
        spaceBefore=10,
        spaceAfter=4,
    )
    cell_style = ParagraphStyle(
        "CellText",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=10.5,
        textColor=colors.HexColor("#1E293B"),
    )
    bold_cell = ParagraphStyle(
        "BoldCell",
        parent=cell_style,
        fontName="Helvetica-Bold",
    )

    elements = []

    header_data = [
        [
            Paragraph("<b>LABFLOW — ANÁLISES CLÍNICAS</b>", title_style),
            Paragraph(
                f"<b>ATENDIMENTO #{atendimento_id}</b><br/>"
                f"Emissão: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                sub_style,
            ),
        ],
        [
            Paragraph("Laudo Laboratorial Oficial • Diagnóstico & Bioquímica", sub_style),
            Paragraph(f"Coleta/Pedido: {atendimento.get('data_atendimento') or '-'}", sub_style),
        ],
    ]
    header_table = Table(header_data, colWidths=[115 * mm, 63 * mm])
    header_table.setStyle(
        TableStyle(
            [
                ("LINEBELOW", (0, 1), (-1, 1), 1.5, colors.HexColor("#0284C7")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
            ]
        )
    )
    elements.append(header_table)

    elements.append(Paragraph("DADOS DO PACIENTE", section_style))
    sexo_label = "Masculino" if atendimento.get("sexo") == "M" else "Feminino"
    patient_data = [
        [
            Paragraph(f"<b>Paciente:</b> {atendimento.get('paciente_nome', '')}", cell_style),
            Paragraph(f"<b>CPF:</b> {atendimento.get('cpf', '')}", cell_style),
        ],
        [
            Paragraph(f"<b>Nascimento:</b> {atendimento.get('data_nascimento', '')}", cell_style),
            Paragraph(f"<b>Sexo:</b> {sexo_label}", cell_style),
        ],
        [
            Paragraph(f"<b>Telefone:</b> {atendimento.get('telefone') or '-'}", cell_style),
            Paragraph(
                f"<b>Médico Solicitante:</b> {atendimento.get('medico_solicitante') or 'Não informado'}",
                cell_style,
            ),
        ],
    ]
    patient_table = Table(patient_data, colWidths=[104 * mm, 74 * mm])
    patient_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#E2E8F0")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(patient_table)

    elements.append(Paragraph("RESULTADOS DE EXAMES", section_style))
    table_rows = [
        [
            Paragraph("<b>Exame</b>", bold_cell),
            Paragraph("<b>Material</b>", bold_cell),
            Paragraph("<b>Resultado</b>", bold_cell),
            Paragraph("<b>Unidade</b>", bold_cell),
            Paragraph("<b>Valor de Referência</b>", bold_cell),
        ]
    ]

    for item in itens:
        valor_exibido = item["resultado"] if item.get("resultado") else "Pendente"
        table_rows.append(
            [
                Paragraph(f"{item['nome']} ({item['codigo']})", cell_style),
                Paragraph(item.get("material") or "-", cell_style),
                Paragraph(f"<b>{valor_exibido}</b>", bold_cell),
                Paragraph(item.get("unidade_medida") or "-", cell_style),
                Paragraph(item.get("valor_referencia") or "-", cell_style),
            ]
        )

    results_table = Table(
        table_rows, colWidths=[46 * mm, 24 * mm, 26 * mm, 20 * mm, 62 * mm], repeatRows=1
    )
    results_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(results_table)

    elements.append(Spacer(1, 22 * mm))
    nome_resp = (responsavel or {}).get("nome") or "Responsável Técnico LabFlow"
    reg_resp = (responsavel or {}).get("registro") or "CRBM / CRF Ativo"

    sig_data = [
        ["________________________________________"],
        [Paragraph(f"<b>{nome_resp}</b>", cell_style)],
        [Paragraph(reg_resp, sub_style)],
    ]
    sig_table = Table(sig_data, colWidths=[178 * mm])
    sig_table.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    elements.append(sig_table)

    doc.build(elements)

    if abrir_automaticamente:
        try:
            os.startfile(pdf_path)
        except AttributeError:
            subprocess.Popen(["xdg-open", pdf_path])

    return pdf_path