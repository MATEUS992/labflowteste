import os
import socket
import subprocess
import sys
from datetime import datetime
from PySide6.QtCore import QMarginsF, QRectF, QSizeF, Qt
from PySide6.QtGui import QFont, QPainter, QPageLayout, QPageSize
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo


def _sanitizar_ascii(texto: str) -> str:
    if not texto:
        return ""
    mapa = str.maketrans(
        "áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ",
        "aaaaaeeeeiiiiooooouuuucAAAAAEEEEIIIIOOOOOUUUUC",
    )
    return texto.translate(mapa)


def gerar_zpl_etiqueta(atendimento: dict, itens: list[dict]) -> str:
    pedido_id = atendimento.get("atendimento_id") or atendimento.get("id") or 0
    paciente = _sanitizar_ascii((atendimento.get("paciente_nome") or "PACIENTE")[:26]).upper()
    cpf = _sanitizar_ascii(atendimento.get("cpf") or "")
    data_str = str(
        atendimento.get("data_atendimento") or datetime.now().strftime("%d/%m/%Y %H:%M")
    )[:16]
    codigos = ", ".join(
        _sanitizar_ascii(i.get("codigo") or "") for i in itens if i.get("codigo")
    )[:36]

    # ~50mm x 30mm a 203 dpi (8 dots/mm => ~400 x 240 dots)
    return (
        "^XA\n"
        "^PW400\n"
        "^LL240\n"
        "^LH0,0\n"
        f"^FO14,12^A0N,20,20^FDPEDIDO #{pedido_id} - {data_str}^FS\n"
        f"^FO14,38^A0N,22,22^FD{paciente}^FS\n"
        f"^FO14,66^A0N,16,16^FDCPF: {cpf}^FS\n"
        f"^FO14,90^A0N,16,16^FDEXAMES: {codigos}^FS\n"
        f"^FO14,116^BCN,46,Y,N,N^FD{pedido_id:08d}^FS\n"
        "^XZ\n"
    )


def _configurar_pagina_etiqueta(printer: QPrinter):
    try:
        # 5 cm x 3 cm = 50.0 mm x 30.0 mm
        page_size = QPageSize(QSizeF(50.0, 30.0), QPageSize.Millimeter)
        if page_size.isValid():
            layout = QPageLayout(
                page_size,
                QPageLayout.Portrait,
                QMarginsF(1.5, 1.5, 1.5, 1.5),
                QPageLayout.Millimeter,
            )
            printer.setPageLayout(layout)
            return
    except Exception:
        pass

    try:
        printer.setPageSize(QPageSize(QSizeF(50.0, 30.0), QPageSize.Millimeter))
    except Exception:
        pass


def _enviar_para_impressora_qt(
    printer_name: str, atendimento: dict, itens: list[dict], output_pdf_path: str
) -> tuple[bool, str]:
    printer = QPrinter(QPrinter.HighResolution)
    if printer_name:
        info = QPrinterInfo.printerInfo(printer_name)
        if not info.isNull():
            printer = QPrinter(info, QPrinter.HighResolution)
        else:
            printer.setPrinterName(printer_name)

    _configurar_pagina_etiqueta(printer)

    if not printer_name:
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(output_pdf_path)

    painter = QPainter()
    if not painter.begin(printer):
        return False, "Falha ao iniciar o contexto de impressão (QPainter)."

    try:
        w = max(1, painter.device().width())
        h = max(1, painter.device().height())
        margem = max(6, int(w * 0.04))
        y = margem

        pedido_id = atendimento.get("atendimento_id") or atendimento.get("id") or 0
        paciente = atendimento.get("paciente_nome") or "Paciente"
        cpf = atendimento.get("cpf") or "-"
        data_str = str(
            atendimento.get("data_atendimento") or datetime.now().strftime("%d/%m/%Y %H:%M")
        )[:16]
        exames_txt = ", ".join(
            (i.get("codigo") or i.get("nome") or "")
            for i in itens
            if (i.get("codigo") or i.get("nome"))
        )

        fonte_titulo = QFont("Arial", max(7, int(h * 0.11)))
        fonte_titulo.setBold(True)
        painter.setFont(fonte_titulo)
        painter.drawText(
            QRectF(margem, y, max(40, w - 2 * margem), max(12, h * 0.20)),
            Qt.AlignLeft | Qt.AlignVCenter,
            f"LABFLOW  #{pedido_id} • {data_str}",
        )
        y += int(h * 0.21)

        fonte_pac = QFont("Arial", max(7, int(h * 0.12)))
        fonte_pac.setBold(True)
        painter.setFont(fonte_pac)
        painter.drawText(
            QRectF(margem, y, max(40, w - 2 * margem), max(12, h * 0.21)),
            Qt.AlignLeft | Qt.AlignVCenter,
            paciente[:28],
        )
        y += int(h * 0.21)

        fonte_info = QFont("Arial", max(6, int(h * 0.095)))
        painter.setFont(fonte_info)
        painter.drawText(
            QRectF(margem, y, max(40, w - 2 * margem), max(10, h * 0.17)),
            Qt.AlignLeft | Qt.AlignVCenter,
            f"CPF: {cpf}",
        )
        y += int(h * 0.17)

        painter.drawText(
            QRectF(margem, y, max(40, w - 2 * margem), max(14, h * 0.29)),
            Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
            f"Exames: {exames_txt or '-'}",
        )
    finally:
        painter.end()

    if printer_name:
        if printer.printerState() == QPrinter.Error:
            return False, f"Erro ao enviar para a impressora '{printer_name}'."
        return True, f"Enviado para '{printer_name}' (50x30 mm)."
    return True, f"Etiqueta PDF (50x30 mm) salva em '{output_pdf_path}'."


def _abrir_arquivo(caminho: str):
    if not caminho or not os.path.exists(caminho):
        return
    try:
        if sys.platform.startswith("win"):
            os.startfile(caminho)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", caminho])
        else:
            subprocess.Popen(["xdg-open", caminho])
    except Exception:
        pass


def imprimir_etiqueta_atendimento(
    atendimento: dict,
    itens: list[dict],
    output_dir: str,
    abrir_automaticamente: bool = True,
    impressora_nome: str = "",
    servidor_ws: str = "",
) -> tuple[str, str, str]:
    """
    Gera PDF e ZPL da etiqueta (5cm x 3cm) e dispara a impressão para a impressora configurada.
    Retorna (pdf_path, zpl_path, status_msg).
    """
    etiquetas_dir = os.path.join(output_dir, "etiquetas")
    os.makedirs(etiquetas_dir, exist_ok=True)

    pedido_id = atendimento.get("atendimento_id") or atendimento.get("id") or 0
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_nome = f"etiqueta_pedido_{pedido_id}_{stamp}"
    pdf_path = os.path.join(etiquetas_dir, f"{base_nome}.pdf")
    zpl_path = os.path.join(etiquetas_dir, f"{base_nome}.zpl")

    zpl_payload = gerar_zpl_etiqueta(atendimento, itens)
    with open(zpl_path, "w", encoding="utf-8") as f:
        f.write(zpl_payload)

    nome_limpo = (impressora_nome or "").strip()
    srv = (servidor_ws or "").strip()

    if srv.startswith("tcp://") and "ZPL" in nome_limpo.upper():
        try:
            host_port = srv.replace("tcp://", "", 1)
            host, porta_str = host_port.split(":", 1)
            with socket.create_connection((host, int(porta_str)), timeout=3) as sock:
                sock.sendall(zpl_payload.encode("ascii", errors="ignore"))
            return pdf_path, zpl_path, f"ZPL enviado via TCP para {host}:{porta_str}."
        except Exception:
            pass

    ok, msg = _enviar_para_impressora_qt(nome_limpo, atendimento, itens, pdf_path)

    if abrir_automaticamente and (not nome_limpo or not ok):
        _abrir_arquivo(pdf_path)

    return pdf_path, zpl_path, msg