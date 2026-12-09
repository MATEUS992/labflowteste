from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtPrintSupport import QPrinterInfo
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from database.connection import _get_base_dir
from interfaceamento.analyzer_bridge import BiochemistryBridge
from models.lab_models import LabRepository
from utils.label_printer import imprimir_etiqueta_atendimento
from utils.pdf_generator import gerar_laudo_pdf


class MainWindow(QMainWindow):
    PERFIS_GESTAO_TECNICA = {"ADMIN", "BIOMEDICO"}

    NAV_META = {
        "inicio": ("⌂", "Início", "Visão Geral & Indicadores"),
        "pacientes": ("👥", "Pacientes", "Cadastro e Busca de Pacientes"),
        "pedidos": ("📋", "Pedidos de Exames", "Ordens de Serviço e Coleta"),
        "resultados": ("🧪", "Resultados & Laudos", "Digitação, Liberação e PDF"),
        "planos": ("💳", "Planos & Preços", "Convênios, Tabelas e Vínculos"),
        "exames": ("🔬", "Catálogo de Exames", "Parâmetros e Valores de Referência"),
        "usuarios": ("🛡", "Usuários", "Equipe Técnica e Permissões"),
        "bioquimica": ("⚡", "Bioquímica (LIS)", "Interfaceamento TCP / CSV"),
        "impressao": ("🖨", "Impressão", "Etiquetas Térmicas e Comprovantes"),
    }

    def __init__(self, usuario: dict):
        super().__init__()
        self.usuario = usuario
        self.pode_gerir_tecnico = (usuario.get("perfil") or "").upper() in self.PERFIS_GESTAO_TECNICA
        self.logout_solicitado = False
        self._sidebar_collapsed = False
        self._nav_buttons = {}
        self._nav_section_labels = []
        self._kpi_cards = {}
        self._bottom_cards = {}
        self._exame_checks = {}
        self._periodo_filtro = "Tudo"

        self._selected_paciente_id = None
        self._selected_pedido_id = None
        self._selected_tipo_plano_id = None
        self._selected_plano_id = None
        self._selected_preco_id = None
        self._selected_exame_id = None
        self._selected_usuario_id = None

        self.setWindowTitle(f"LabFlow LIS — {usuario['nome']} ({usuario['perfil']})")
        self.resize(1400, 850)
        self.setMinimumSize(1140, 700)

        self.bridge = BiochemistryBridge(
            host="0.0.0.0", port=5000, on_log=self._append_log_threadsafe
        )

        self._apply_styles()
        self._build_ui()
        self._carregar_config_impressao_ui()
        self._refresh_all()

    def _apply_styles(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #070B14;
                color: #E2E8F0;
                font-family: 'Segoe UI', 'Inter', Arial, sans-serif;
                font-size: 13px;
            }

            /* Barra Superior */
            QFrame#TopBar {
                background-color: #0B1120;
                border-bottom: 1px solid #1E293B;
            }
            QLabel#BrandBadge {
                background-color: rgba(37, 99, 235, 0.16);
                color: #60A5FA;
                border: 1px solid rgba(59, 130, 246, 0.35);
                border-radius: 5px;
                padding: 2px 7px;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 0.6px;
            }

            /* Barra Lateral */
            QFrame#SideBar {
                background-color: #090E1A;
                border-right: 1px solid #1E293B;
            }
            QLabel#NavSection {
                color: #475569;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 0.9px;
                padding: 8px 10px 3px 10px;
                background: transparent;
            }

            /* Cards e Containers */
            QFrame#Card {
                background-color: #0F172A;
                border: 1px solid #1E293B;
                border-radius: 12px;
            }
            QFrame#MiniCard {
                background-color: #0B1120;
                border: 1px solid #1E293B;
                border-radius: 10px;
            }
            QFrame#PrintBox {
                background-color: #0F172A;
                border: 1px solid #1E293B;
                border-radius: 12px;
            }
            QFrame#StatusBannerOk {
                background-color: rgba(16, 185, 129, 0.14);
                border-bottom: 1px solid rgba(16, 185, 129, 0.35);
                border-top-left-radius: 11px;
                border-top-right-radius: 11px;
            }
            QFrame#FilterGroup {
                background-color: #0B1120;
                border: 1px solid #1E293B;
                border-radius: 8px;
            }

            /* Navegação Lateral */
            QPushButton#NavBtn {
                background-color: transparent;
                color: #94A3B8;
                border: 1px solid transparent;
                border-radius: 8px;
                padding: 9px 12px;
                text-align: left;
                font-size: 13px;
                font-weight: 500;
            }
            QPushButton#NavBtn:hover {
                background-color: #131C31;
                color: #F8FAFC;
            }
            QPushButton#NavBtnActive {
                background-color: rgba(37, 99, 235, 0.16);
                color: #60A5FA;
                border: 1px solid rgba(59, 130, 246, 0.38);
                border-radius: 8px;
                padding: 9px 12px;
                text-align: left;
                font-weight: bold;
                font-size: 13px;
            }

            /* Botões de Ação */
            QPushButton#ActionBtn {
                background-color: #2563EB;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 9px 15px;
                font-weight: bold;
            }
            QPushButton#ActionBtn:hover {
                background-color: #1D4ED8;
            }
            QPushButton#ActionBtn:pressed {
                background-color: #1E40AF;
            }

            QPushButton#SuccessBtn {
                background-color: #059669;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 9px 15px;
                font-weight: bold;
            }
            QPushButton#SuccessBtn:hover {
                background-color: #047857;
            }

            QPushButton#SecondaryBtn {
                background-color: #162033;
                color: #E2E8F0;
                border: 1px solid #273549;
                border-radius: 8px;
                padding: 8px 13px;
                font-weight: 500;
            }
            QPushButton#SecondaryBtn:hover {
                background-color: #1E2B44;
                border-color: #3B4E6B;
                color: #FFFFFF;
            }

            QPushButton#ChipBtn {
                background-color: #131C31;
                color: #93C5FD;
                border: 1px solid #263652;
                border-radius: 6px;
                padding: 4px 10px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton#ChipBtn:hover {
                background-color: #1D2C4A;
                color: #FFFFFF;
            }

            QPushButton#FilterBtnActive {
                background-color: #2563EB;
                color: #FFFFFF;
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton#FilterBtn {
                background-color: transparent;
                color: #94A3B8;
                border: none;
                border-radius: 6px;
                padding: 5px 12px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton#FilterBtn:hover {
                color: #F8FAFC;
                background-color: #162033;
            }

            QPushButton#DangerBtn {
                background-color: rgba(239, 68, 68, 0.12);
                color: #FCA5A5;
                border: 1px solid rgba(239, 68, 68, 0.35);
                border-radius: 8px;
                padding: 8px 12px;
                font-weight: bold;
            }
            QPushButton#DangerBtn:hover {
                background-color: #DC2626;
                border-color: #EF4444;
                color: #FFFFFF;
            }

            /* Inputs e Combos */
            QLineEdit, QComboBox {
                background-color: #090E1A;
                border: 1px solid #273549;
                border-radius: 8px;
                padding: 8px 11px;
                color: #F8FAFC;
                selection-background-color: #2563EB;
            }
            QLineEdit:hover, QComboBox:hover {
                border: 1px solid #3B4E6B;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #3B82F6;
                background-color: #0B1120;
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QComboBox QAbstractItemView {
                background-color: #0F172A;
                border: 1px solid #273549;
                color: #F8FAFC;
                selection-background-color: #2563EB;
                outline: 0;
            }

            /* Checkboxes */
            QCheckBox {
                spacing: 8px;
                color: #CBD5E1;
                background: transparent;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 4px;
                border: 1px solid #334155;
                background-color: #090E1A;
            }
            QCheckBox::indicator:hover {
                border-color: #3B82F6;
            }
            QCheckBox::indicator:checked {
                background-color: #2563EB;
                border-color: #2563EB;
            }

            /* Tabelas Modernas */
            QTableWidget {
                background-color: #0B1120;
                alternate-background-color: #0E1629;
                gridline-color: #192338;
                border: 1px solid #1E293B;
                border-radius: 9px;
                selection-background-color: rgba(37, 99, 235, 0.28);
                selection-color: #FFFFFF;
                outline: 0;
            }
            QTableWidget::item {
                padding: 6px 10px;
                border-bottom: 1px solid #131D31;
            }
            QTableWidget::item:hover {
                background-color: rgba(59, 130, 246, 0.10);
            }
            QHeaderView::section {
                background-color: #11192E;
                color: #94A3B8;
                padding: 9px 10px;
                border: none;
                border-bottom: 1px solid #1E293B;
                font-weight: bold;
                font-size: 11px;
                letter-spacing: 0.4px;
            }

            /* Console de Log */
            QTextEdit {
                background-color: #070B14;
                border: 1px solid #1E293B;
                border-radius: 9px;
                padding: 10px;
                color: #38BDF8;
                font-family: 'Consolas', 'Cascadia Code', monospace;
                font-size: 12px;
            }

            /* Abas */
            QTabWidget::pane {
                background-color: #0F172A;
                border: 1px solid #1E293B;
                border-radius: 10px;
                margin-top: -1px;
            }
            QTabBar::tab {
                background-color: #0B1120;
                color: #94A3B8;
                border: 1px solid #1E293B;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 9px 16px;
                margin-right: 4px;
                font-weight: 600;
                font-size: 12px;
            }
            QTabBar::tab:hover {
                color: #F8FAFC;
                background-color: #131C31;
            }
            QTabBar::tab:selected {
                background-color: #172554;
                color: #60A5FA;
                border-color: #1E40AF;
            }

            /* Scrollbars Dark Customizadas */
            QScrollBar:vertical {
                background: #090E1A;
                width: 9px;
                margin: 2px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #273549;
                min-height: 28px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: #3B4E6B;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar:horizontal {
                background: #090E1A;
                height: 9px;
                margin: 2px;
                border-radius: 4px;
            }
            QScrollBar::handle:horizontal {
                background: #273549;
                min-width: 28px;
                border-radius: 4px;
            }
            QScrollBar::handle:horizontal:hover {
                background: #3B4E6B;
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0px;
            }
        """)

    def _style_table(self, table: QTableWidget):
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setShowGrid(False)
        table.setFocusPolicy(Qt.NoFocus)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(34)
        table.horizontalHeader().setHighlightSections(False)

    def _make_section_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet("color: #CBD5E1; font-size: 12px; font-weight: 600; background: transparent;")
        return lbl

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_vbox = QVBoxLayout(central)
        main_vbox.setContentsMargins(0, 0, 0, 0)
        main_vbox.setSpacing(0)

        # ================= TOP BAR =================
        top_bar = QFrame()
        top_bar.setObjectName("TopBar")
        top_bar.setFixedHeight(54)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(16, 0, 18, 0)
        top_layout.setSpacing(12)

        lbl_icon = QLabel("⚕")
        lbl_icon.setFixedSize(30, 30)
        lbl_icon.setAlignment(Qt.AlignCenter)
        lbl_icon.setStyleSheet(
            "background-color: #2563EB; color: #FFFFFF; font-size: 15px; font-weight: bold; border-radius: 7px;"
        )
        top_layout.addWidget(lbl_icon)

        lbl_brand = QLabel("LabFlow")
        lbl_brand.setStyleSheet("font-size: 17px; font-weight: bold; color: #F8FAFC; background: transparent;")
        top_layout.addWidget(lbl_brand)

        lbl_lis = QLabel("LIS")
        lbl_lis.setObjectName("BrandBadge")
        top_layout.addWidget(lbl_lis)

        sep = QFrame()
        sep.setFixedSize(1, 22)
        sep.setStyleSheet("background-color: #1E293B;")
        top_layout.addWidget(sep)

        self.lbl_current_module = QLabel("Início • Visão Geral & Indicadores")
        self.lbl_current_module.setStyleSheet("color: #94A3B8; font-size: 12px; background: transparent;")
        top_layout.addWidget(self.lbl_current_module)

        top_layout.addStretch()

        self.global_search = QLineEdit()
        self.global_search.setPlaceholderText("🔍  Buscar paciente por nome ou CPF...")
        self.global_search.setFixedWidth(270)
        self.global_search.returnPressed.connect(self._buscar_global)
        top_layout.addWidget(self.global_search)

        # Indicador de Status do Receptor LIS
        self.lbl_lis_status_pill = QLabel("● LIS TCP: Standby")
        self.lbl_lis_status_pill.setStyleSheet("""
            background-color: #0F172A;
            color: #94A3B8;
            border: 1px solid #1E293B;
            padding: 5px 10px;
            border-radius: 7px;
            font-size: 11px;
            font-weight: 600;
        """)
        top_layout.addWidget(self.lbl_lis_status_pill)

        # Pill de Usuário Logado
        user_pill = QFrame()
        user_pill.setStyleSheet("""
            QFrame {
                background-color: #111C33;
                border: 1px solid #1E3A8A;
                border-radius: 8px;
            }
        """)
        u_pill_layout = QHBoxLayout(user_pill)
        u_pill_layout.setContentsMargins(8, 4, 10, 4)
        u_pill_layout.setSpacing(7)

        inicial = (self.usuario.get("nome") or "U")[0].upper()
        lbl_avatar = QLabel(inicial)
        lbl_avatar.setFixedSize(22, 22)
        lbl_avatar.setAlignment(Qt.AlignCenter)
        lbl_avatar.setStyleSheet(
            "background-color: #2563EB; color: #FFFFFF; border-radius: 11px; font-size: 11px; font-weight: bold; border: none;"
        )
        lbl_user_badge = QLabel(f"{self.usuario['nome']} • {self.usuario['perfil']}")
        lbl_user_badge.setStyleSheet("color: #BFDBFE; font-size: 11px; font-weight: bold; border: none; background: transparent;")

        u_pill_layout.addWidget(lbl_avatar)
        u_pill_layout.addWidget(lbl_user_badge)
        top_layout.addWidget(user_pill)

        main_vbox.addWidget(top_bar)

        # ================= CORPO PRINCIPAL =================
        body_hbox = QHBoxLayout()
        body_hbox.setContentsMargins(0, 0, 0, 0)
        body_hbox.setSpacing(0)

        self.sidebar = QFrame()
        self.sidebar.setObjectName("SideBar")
        self.sidebar.setFixedWidth(235)
        side_layout = QVBoxLayout(self.sidebar)
        side_layout.setContentsMargins(10, 12, 10, 12)
        side_layout.setSpacing(4)

        pages_spec = [
            ("OPERAÇÃO", [
                ("inicio", self._build_inicio_page, False),
                ("pacientes", self._build_pacientes_page, False),
                ("pedidos", self._build_pedidos_page, False),
                ("resultados", self._build_resultados_page, False),
            ]),
            ("GESTÃO & CATÁLOGO", [
                ("planos", self._build_planos_page, True),
                ("exames", self._build_exames_page, True),
                ("usuarios", self._build_usuarios_page, True),
            ]),
            ("INFRAESTRUTURA", [
                ("bioquimica", self._build_bioquimica_page, False),
                ("impressao", self._build_impressao_page, False),
            ]),
        ]

        self.stack = QStackedWidget()
        self._page_indexes = {}

        for section_name, items in pages_spec:
            visible_items = [it for it in items if not (it[2] and not self.pode_gerir_tecnico)]
            if not visible_items:
                continue

            lbl_sec = QLabel(section_name)
            lbl_sec.setObjectName("NavSection")
            side_layout.addWidget(lbl_sec)
            self._nav_section_labels.append(lbl_sec)

            for key, builder, _restrito in visible_items:
                icon, title, subtitle = self.NAV_META[key]
                page_widget = builder()
                idx = self.stack.addWidget(page_widget)
                self._page_indexes[key] = idx

                btn = QPushButton(f"  {icon}   {title}")
                btn.setObjectName("NavBtn")
                btn.setToolTip(f"{title} — {subtitle}")
                btn.setCursor(Qt.PointingHandCursor)
                btn.clicked.connect(lambda _checked=False, k=key: self._switch_page(k))
                side_layout.addWidget(btn)
                self._nav_buttons[key] = btn

        side_layout.addStretch()

        unit_box = QFrame()
        unit_box.setObjectName("MiniCard")
        unit_layout = QVBoxLayout(unit_box)
        unit_layout.setContentsMargins(10, 8, 10, 8)
        unit_layout.setSpacing(2)
        lbl_u_title = QLabel("UNIDADE ATIVA")
        lbl_u_title.setStyleSheet("color: #64748B; font-size: 9px; font-weight: bold; letter-spacing: 0.6px; background: transparent;")
        self.lbl_u_val = QLabel("● Matriz • SQLite")
        self.lbl_u_val.setStyleSheet("color: #34D399; font-weight: bold; font-size: 11px; background: transparent;")
        unit_layout.addWidget(lbl_u_title)
        unit_layout.addWidget(self.lbl_u_val)
        side_layout.addWidget(unit_box)

        side_layout.addSpacing(4)

        btn_sair = QPushButton("  ⏻   Encerrar Sessão")
        btn_sair.setObjectName("DangerBtn")
        btn_sair.setCursor(Qt.PointingHandCursor)
        btn_sair.clicked.connect(self._sair_usuario)
        self.btn_sair_nav = btn_sair
        side_layout.addWidget(btn_sair)

        self.btn_recolher = QPushButton("  ◀   Recolher Menu")
        self.btn_recolher.setObjectName("NavBtn")
        self.btn_recolher.setCursor(Qt.PointingHandCursor)
        self.btn_recolher.clicked.connect(self._toggle_sidebar)
        side_layout.addWidget(self.btn_recolher)

        body_hbox.addWidget(self.sidebar)
        body_hbox.addWidget(self.stack, 1)
        main_vbox.addLayout(body_hbox, 1)

        self._switch_page("inicio")

    def _toggle_sidebar(self):
        self._sidebar_collapsed = not self._sidebar_collapsed
        if self._sidebar_collapsed:
            self.sidebar.setFixedWidth(64)
            for lbl_sec in self._nav_section_labels:
                lbl_sec.setVisible(False)
            for k, btn in self._nav_buttons.items():
                icon, _, _ = self.NAV_META[k]
                btn.setText(icon)
                btn.setStyleSheet("text-align: center; font-size: 16px; padding: 9px 0px;")
            self.lbl_u_val.setText("●")
            self.lbl_u_val.setAlignment(Qt.AlignCenter)
            self.btn_sair_nav.setText("⏻")
            self.btn_sair_nav.setToolTip("Encerrar Sessão")
            self.btn_recolher.setText("▶")
            self.btn_recolher.setToolTip("Expandir Menu")
            self.btn_recolher.setStyleSheet("text-align: center; font-size: 13px; padding: 9px 0px;")
        else:
            self.sidebar.setFixedWidth(235)
            for lbl_sec in self._nav_section_labels:
                lbl_sec.setVisible(True)
            for k, btn in self._nav_buttons.items():
                icon, title, _ = self.NAV_META[k]
                btn.setText(f"  {icon}   {title}")
                btn.setStyleSheet("")
            self.lbl_u_val.setText("● Matriz • SQLite")
            self.lbl_u_val.setAlignment(Qt.AlignLeft)
            self.btn_sair_nav.setText("  ⏻   Encerrar Sessão")
            self.btn_recolher.setText("  ◀   Recolher Menu")
            self.btn_recolher.setStyleSheet("")

    def _switch_page(self, key: str):
        if key not in self._page_indexes:
            return
        self.stack.setCurrentIndex(self._page_indexes[key])
        _, title, subtitle = self.NAV_META[key]
        self.lbl_current_module.setText(f"{title}  •  {subtitle}")

        for k, btn in self._nav_buttons.items():
            btn.setObjectName("NavBtnActive" if k == key else "NavBtn")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self._refresh_all()

    def _buscar_global(self):
        termo = self.global_search.text().strip()
        self._switch_page("pacientes")
        self.pac_busca.setText(termo)
        self._preencher_tabela_pacientes()

    # --- PÁGINA 1: INÍCIO ---
    def _build_inicio_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        header_hbox = QHBoxLayout()
        greeting_vbox = QVBoxLayout()
        greeting_vbox.setSpacing(3)

        primeiro_nome = (self.usuario.get("nome") or "Usuário").split()[0].capitalize()
        lbl_hello = QLabel(f"Olá, {primeiro_nome}")
        lbl_hello.setStyleSheet("font-size: 22px; font-weight: bold; color: #F8FAFC; background: transparent;")
        greeting_vbox.addWidget(lbl_hello)

        data_hoje = datetime.now().strftime("%d/%m/%Y às %H:%M")
        lbl_date = QLabel(f"Resumo operacional do laboratório • Atualizado em {data_hoje}")
        lbl_date.setStyleSheet("font-size: 12px; color: #64748B; background: transparent;")
        greeting_vbox.addWidget(lbl_date)

        header_hbox.addLayout(greeting_vbox)
        header_hbox.addStretch()

        filter_box = QFrame()
        filter_box.setObjectName("FilterGroup")
        f_layout = QHBoxLayout(filter_box)
        f_layout.setContentsMargins(4, 4, 4, 4)
        f_layout.setSpacing(4)

        self._filter_btns = {}
        for periodo in ["24h", "7 dias", "30 dias", "Tudo"]:
            b = QPushButton(periodo)
            b.setObjectName("FilterBtnActive" if periodo == self._periodo_filtro else "FilterBtn")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False, p=periodo: self._set_periodo(p))
            f_layout.addWidget(b)
            self._filter_btns[periodo] = b

        header_hbox.addWidget(filter_box)
        layout.addLayout(header_hbox)

        top_kpis_hbox = QHBoxLayout()
        top_kpis_hbox.setSpacing(12)
        kpi_defs = [
            ("pacientes", "PACIENTES CADASTRADOS", "Base ativa", "#60A5FA"),
            ("atendimentos", "ATENDIMENTOS / GUIAS", "Ordens geradas", "#38BDF8"),
            ("pendentes", "PEND. RESULTADO", "Aguardando coleta/digitação", "#F59E0B"),
            ("conferencia", "PEND. CONFERÊNCIA (LIS)", "Recebidos do analisador", "#FBBF24"),
            ("liberados", "EXAMES LIBERADOS", "Prontos para laudo PDF", "#34D399"),
        ]
        for key, titulo, sub, cor in kpi_defs:
            card, val_lbl = self._create_metric_card(titulo, "0", cor, subtitle=sub)
            top_kpis_hbox.addWidget(card, 1)
            self._kpi_cards[key] = val_lbl

        layout.addLayout(top_kpis_hbox)

        mid_hbox = QHBoxLayout()
        mid_hbox.setSpacing(14)

        left_panel = QFrame()
        left_panel.setObjectName("Card")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 14, 16, 14)
        left_layout.setSpacing(10)

        lbl_ultimos = QLabel("📋  ÚLTIMOS ATENDIMENTOS")
        lbl_ultimos.setStyleSheet("font-size: 11px; font-weight: bold; color: #60A5FA; letter-spacing: 0.5px; background: transparent;")
        left_layout.addWidget(lbl_ultimos)

        self.dash_ultimos_table = QTableWidget(0, 4)
        self.dash_ultimos_table.setHorizontalHeaderLabels(["GUIA", "PACIENTE", "MÉDICO", "STATUS"])
        self.dash_ultimos_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._style_table(self.dash_ultimos_table)
        left_layout.addWidget(self.dash_ultimos_table)

        right_panel = QFrame()
        right_panel.setObjectName("Card")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(16, 14, 16, 14)
        right_layout.setSpacing(10)

        lbl_pend = QLabel("🧪  ITENS AGUARDANDO CONFERÊNCIA / LIBERAÇÃO")
        lbl_pend.setStyleSheet("font-size: 11px; font-weight: bold; color: #34D399; letter-spacing: 0.5px; background: transparent;")
        right_layout.addWidget(lbl_pend)

        self.dash_pendencias_table = QTableWidget(0, 4)
        self.dash_pendencias_table.setHorizontalHeaderLabels(["GUIA", "EXAME", "RESULTADO", "STATUS"])
        self.dash_pendencias_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._style_table(self.dash_pendencias_table)
        right_layout.addWidget(self.dash_pendencias_table)

        mid_hbox.addWidget(left_panel, 3)
        mid_hbox.addWidget(right_panel, 2)
        layout.addLayout(mid_hbox, 1)

        bot_hbox = QHBoxLayout()
        bot_hbox.setSpacing(12)
        for key, titulo, cor in [
            ("exames_cat", "EXAMES NO CATÁLOGO", "#93C5FD"),
            ("usuarios_cat", "USUÁRIOS ATIVOS NA EQUIPE", "#A5B4FC"),
            ("laudos_prontos", "GUIAS COM ITENS LIBERADOS", "#6EE7B7"),
        ]:
            card, val_lbl = self._create_metric_card(titulo, "0", cor, compact=True)
            bot_hbox.addWidget(card, 1)
            self._bottom_cards[key] = val_lbl

        layout.addLayout(bot_hbox)
        return page

    def _create_metric_card(self, titulo: str, valor: str, cor: str, compact: bool = False, subtitle: str = ""):
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: #0F172A;
                border: 1px solid #1E293B;
                border-top: 3px solid {cor};
                border-radius: 11px;
            }}
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 11 if compact else 14, 16, 11 if compact else 14)
        layout.setSpacing(4)

        lbl_t = QLabel(titulo)
        lbl_t.setStyleSheet("font-size: 10px; font-weight: bold; color: #94A3B8; letter-spacing: 0.4px; border: none; background: transparent;")
        layout.addWidget(lbl_t)

        lbl_v = QLabel(valor)
        lbl_v.setStyleSheet(
            f"font-size: {'22px' if compact else '26px'}; font-weight: bold; color: {cor}; border: none; background: transparent;"
        )
        layout.addWidget(lbl_v)

        if subtitle:
            lbl_s = QLabel(subtitle)
            lbl_s.setStyleSheet("font-size: 11px; color: #64748B; border: none; background: transparent;")
            layout.addWidget(lbl_s)

        return card, lbl_v

    def _set_periodo(self, periodo: str):
        self._periodo_filtro = periodo
        for p, b in self._filter_btns.items():
            b.setObjectName("FilterBtnActive" if p == periodo else "FilterBtn")
            b.style().unpolish(b)
            b.style().polish(b)
        self._refresh_dashboard()

    # --- PÁGINA 2: PACIENTES (CRUD COMPLETO) ---
    def _build_pacientes_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        top = QHBoxLayout()
        lbl = QLabel("Cadastro de Pacientes")
        lbl.setStyleSheet("font-size: 19px; font-weight: bold; color: #F8FAFC; background: transparent;")
        top.addWidget(lbl)
        top.addStretch()

        self.pac_busca = QLineEdit()
        self.pac_busca.setPlaceholderText("🔍  Filtrar por nome ou CPF...")
        self.pac_busca.setFixedWidth(290)
        self.pac_busca.textChanged.connect(self._preencher_tabela_pacientes)
        top.addWidget(self.pac_busca)
        layout.addLayout(top)

        content = QHBoxLayout()
        content.setSpacing(16)

        form_card = QFrame()
        form_card.setObjectName("Card")
        form_card.setFixedWidth(360)
        form = QVBoxLayout(form_card)
        form.setContentsMargins(18, 18, 18, 18)
        form.setSpacing(8)

        self.lbl_pac_form_title = QLabel("Novo Paciente")
        self.lbl_pac_form_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #60A5FA; background: transparent;")
        form.addWidget(self.lbl_pac_form_title)
        form.addSpacing(4)

        form.addWidget(self._make_section_label("Nome completo *"))
        self.pac_nome = QLineEdit()
        self.pac_nome.setPlaceholderText("Nome completo do paciente")
        form.addWidget(self.pac_nome)

        form.addWidget(self._make_section_label("CPF *"))
        self.pac_cpf = QLineEdit()
        self.pac_cpf.setPlaceholderText("000.000.000-00")
        form.addWidget(self.pac_cpf)

        row_nasc_sexo = QHBoxLayout()
        row_nasc_sexo.setSpacing(10)

        col_nasc = QVBoxLayout()
        col_nasc.setSpacing(4)
        col_nasc.addWidget(self._make_section_label("Nascimento *"))
        self.pac_nasc = QLineEdit()
        self.pac_nasc.setPlaceholderText("DD/MM/AAAA")
        col_nasc.addWidget(self.pac_nasc)

        col_sexo = QVBoxLayout()
        col_sexo.setSpacing(4)
        col_sexo.addWidget(self._make_section_label("Sexo"))
        self.pac_sexo = QComboBox()
        self.pac_sexo.addItems(["M", "F"])
        self.pac_sexo.setFixedWidth(85)
        col_sexo.addWidget(self.pac_sexo)

        row_nasc_sexo.addLayout(col_nasc, 1)
        row_nasc_sexo.addLayout(col_sexo)
        form.addLayout(row_nasc_sexo)

        form.addWidget(self._make_section_label("Telefone / WhatsApp"))
        self.pac_tel = QLineEdit()
        self.pac_tel.setPlaceholderText("(00) 00000-0000")
        form.addWidget(self.pac_tel)

        form.addSpacing(10)
        btn_save = QPushButton("✓  Salvar / Atualizar Paciente")
        btn_save.setObjectName("ActionBtn")
        btn_save.setCursor(Qt.PointingHandCursor)
        btn_save.clicked.connect(self._salvar_ou_atualizar_paciente)
        form.addWidget(btn_save)

        row_actions = QHBoxLayout()
        row_actions.setSpacing(8)
        btn_del = QPushButton("Excluir")
        btn_del.setObjectName("DangerBtn")
        btn_del.setCursor(Qt.PointingHandCursor)
        btn_del.clicked.connect(self._excluir_paciente_selecionado)

        btn_clear = QPushButton("Limpar Campos")
        btn_clear.setObjectName("SecondaryBtn")
        btn_clear.setCursor(Qt.PointingHandCursor)
        btn_clear.clicked.connect(self._limpar_form_paciente)

        row_actions.addWidget(btn_del, 1)
        row_actions.addWidget(btn_clear, 1)
        form.addLayout(row_actions)
        form.addStretch()

        table_card = QFrame()
        table_card.setObjectName("Card")
        t_layout = QVBoxLayout(table_card)
        t_layout.setContentsMargins(14, 14, 14, 14)

        self.tree_pacientes = QTableWidget(0, 6)
        self.tree_pacientes.setHorizontalHeaderLabels(
            ["ID", "NOME DO PACIENTE", "CPF", "NASCIMENTO", "SEXO", "TELEFONE"]
        )
        self.tree_pacientes.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._style_table(self.tree_pacientes)
        self.tree_pacientes.itemSelectionChanged.connect(self._on_paciente_selecionado)
        t_layout.addWidget(self.tree_pacientes)

        content.addWidget(form_card)
        content.addWidget(table_card, 1)
        layout.addLayout(content, 1)
        return page

    def _limpar_form_paciente(self):
        self._selected_paciente_id = None
        self.lbl_pac_form_title.setText("Novo Paciente")
        for w in (self.pac_nome, self.pac_cpf, self.pac_nasc, self.pac_tel):
            w.clear()
        self.pac_sexo.setCurrentIndex(0)
        self.tree_pacientes.clearSelection()

    def _on_paciente_selecionado(self):
        row = self.tree_pacientes.currentRow()
        if row < 0:
            return
        self._selected_paciente_id = int(self.tree_pacientes.item(row, 0).text())
        self.lbl_pac_form_title.setText(f"Editando Paciente #{self._selected_paciente_id}")
        self.pac_nome.setText(self.tree_pacientes.item(row, 1).text())
        self.pac_cpf.setText(self.tree_pacientes.item(row, 2).text())
        self.pac_nasc.setText(self.tree_pacientes.item(row, 3).text())
        sexo = self.tree_pacientes.item(row, 4).text()
        idx = self.pac_sexo.findText(sexo)
        if idx >= 0:
            self.pac_sexo.setCurrentIndex(idx)
        tel = self.tree_pacientes.item(row, 5).text()
        self.pac_tel.setText("" if tel == "-" else tel)

    def _salvar_ou_atualizar_paciente(self):
        nome = self.pac_nome.text().strip()
        cpf = self.pac_cpf.text().strip()
        nasc = self.pac_nasc.text().strip()
        sexo = self.pac_sexo.currentText()
        tel = self.pac_tel.text().strip()
        if not all([nome, cpf, nasc]):
            QMessageBox.warning(self, "Atenção", "Preencha nome, CPF e data de nascimento.")
            return
        try:
            if self._selected_paciente_id is None:
                LabRepository.cadastrar_paciente(nome, cpf, nasc, sexo, tel)
                QMessageBox.information(self, "Sucesso", "Paciente cadastrado.")
            else:
                LabRepository.atualizar_paciente(
                    self._selected_paciente_id, nome, cpf, nasc, sexo, tel
                )
                QMessageBox.information(self, "Sucesso", "Paciente atualizado.")
            self._limpar_form_paciente()
            self._refresh_all()
        except Exception as exc:
            QMessageBox.critical(self, "Erro", f"Não foi possível salvar paciente.\n{exc}")

    def _excluir_paciente_selecionado(self):
        if self._selected_paciente_id is None:
            QMessageBox.warning(self, "Atenção", "Selecione um paciente na tabela.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar exclusão",
            f"Deseja excluir o paciente #{self._selected_paciente_id}?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            LabRepository.excluir_paciente(self._selected_paciente_id)
            QMessageBox.information(self, "Excluído", "Paciente removido.")
            self._limpar_form_paciente()
            self._refresh_all()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Não foi possível excluir",
                f"O paciente pode possuir atendimentos vinculados.\n{exc}",
            )

    # --- PÁGINA 3: PEDIDOS DE EXAMES (CRUD COMPLETO) ---
    def _build_pedidos_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        top = QHBoxLayout()
        lbl = QLabel("Pedidos de Exames & Ordens de Serviço")
        lbl.setStyleSheet("font-size: 19px; font-weight: bold; color: #F8FAFC; background: transparent;")
        top.addWidget(lbl)
        top.addStretch()

        btn_etiq_pedido = QPushButton("🖨  Imprimir Etiqueta do Pedido")
        btn_etiq_pedido.setObjectName("SecondaryBtn")
        btn_etiq_pedido.setCursor(Qt.PointingHandCursor)
        btn_etiq_pedido.clicked.connect(self._imprimir_etiqueta_pedido_selecionado)
        top.addWidget(btn_etiq_pedido)
        layout.addLayout(top)

        content = QHBoxLayout()
        content.setSpacing(16)

        left_card = QFrame()
        left_card.setObjectName("Card")
        left_card.setFixedWidth(380)
        left = QVBoxLayout(left_card)
        left.setContentsMargins(18, 18, 18, 18)
        left.setSpacing(8)

        self.lbl_ped_form_title = QLabel("Novo Atendimento")
        self.lbl_ped_form_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #60A5FA; background: transparent;")
        left.addWidget(self.lbl_ped_form_title)

        left.addWidget(self._make_section_label("Paciente *"))
        self.combo_paciente = QComboBox()
        left.addWidget(self.combo_paciente)

        left.addWidget(self._make_section_label("Médico solicitante"))
        self.entry_medico = QLineEdit()
        self.entry_medico.setPlaceholderText("Ex.: Dr. João Silva - CRM 1234")
        left.addWidget(self.entry_medico)

        left.addWidget(self._make_section_label("Status do atendimento"))
        self.combo_status_pedido = QComboBox()
        self.combo_status_pedido.addItems(["AGUARDANDO_COLETA", "EM_ANALISE", "CONCLUIDO"])
        left.addWidget(self.combo_status_pedido)

        left.addWidget(self._make_section_label("Selecione os exames (novo pedido)"))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedHeight(195)
        scroll.setStyleSheet(
            "QScrollArea { background-color: #090E1A; border: 1px solid #273549; border-radius: 8px; }"
        )
        self.exames_container = QWidget()
        self.exames_container.setStyleSheet("background-color: #090E1A;")
        self.exames_layout = QVBoxLayout(self.exames_container)
        self.exames_layout.setContentsMargins(10, 8, 10, 8)
        self.exames_layout.setSpacing(6)
        scroll.setWidget(self.exames_container)
        left.addWidget(scroll)

        left.addSpacing(6)
        btn_criar = QPushButton("+  Criar Novo Atendimento")
        btn_criar.setObjectName("ActionBtn")
        btn_criar.setCursor(Qt.PointingHandCursor)
        btn_criar.clicked.connect(self._criar_pedido)
        left.addWidget(btn_criar)

        btn_upd_ped = QPushButton("✓  Atualizar Pedido Selecionado")
        btn_upd_ped.setObjectName("SuccessBtn")
        btn_upd_ped.setCursor(Qt.PointingHandCursor)
        btn_upd_ped.clicked.connect(self._atualizar_pedido_selecionado)
        left.addWidget(btn_upd_ped)

        ped_row_btns = QHBoxLayout()
        ped_row_btns.setSpacing(8)
        btn_del_ped = QPushButton("Excluir Pedido")
        btn_del_ped.setObjectName("DangerBtn")
        btn_del_ped.setCursor(Qt.PointingHandCursor)
        btn_del_ped.clicked.connect(self._excluir_pedido_selecionado)

        btn_limp_ped = QPushButton("Limpar Seleção")
        btn_limp_ped.setObjectName("SecondaryBtn")
        btn_limp_ped.setCursor(Qt.PointingHandCursor)
        btn_limp_ped.clicked.connect(self._limpar_form_pedido)

        ped_row_btns.addWidget(btn_del_ped, 1)
        ped_row_btns.addWidget(btn_limp_ped, 1)
        left.addLayout(ped_row_btns)
        left.addStretch()

        right_card = QFrame()
        right_card.setObjectName("Card")
        r_layout = QVBoxLayout(right_card)
        r_layout.setContentsMargins(14, 14, 14, 14)

        self.tree_pedidos = QTableWidget(0, 5)
        self.tree_pedidos.setHorizontalHeaderLabels(
            ["PEDIDO #", "PACIENTE", "MÉDICO SOLICITANTE", "STATUS", "DATA / HORA"]
        )
        self.tree_pedidos.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._style_table(self.tree_pedidos)
        self.tree_pedidos.itemSelectionChanged.connect(self._on_pedido_selecionado)
        r_layout.addWidget(self.tree_pedidos)

        content.addWidget(left_card)
        content.addWidget(right_card, 1)
        layout.addLayout(content, 1)
        return page

    def _limpar_form_pedido(self):
        self._selected_pedido_id = None
        self.lbl_ped_form_title.setText("Novo Atendimento")
        self.entry_medico.clear()
        self.combo_status_pedido.setCurrentText("AGUARDANDO_COLETA")
        self.tree_pedidos.clearSelection()

    def _on_pedido_selecionado(self):
        row = self.tree_pedidos.currentRow()
        if row < 0:
            return
        self._selected_pedido_id = int(self.tree_pedidos.item(row, 0).text())
        self.lbl_ped_form_title.setText(f"Editando Pedido #{self._selected_pedido_id}")
        pac_nome = self.tree_pedidos.item(row, 1).text()
        for i in range(self.combo_paciente.count()):
            txt = self.combo_paciente.itemText(i)
            if txt.endswith(f" - {pac_nome}"):
                self.combo_paciente.setCurrentIndex(i)
                break
        med = self.tree_pedidos.item(row, 2).text()
        self.entry_medico.setText("" if med == "-" else med)
        st = self.tree_pedidos.item(row, 3).text()
        idx = self.combo_status_pedido.findText(st)
        if idx >= 0:
            self.combo_status_pedido.setCurrentIndex(idx)

    def _criar_pedido(self):
        sel = self.combo_paciente.currentText()
        if not sel or " - " not in sel:
            QMessageBox.warning(self, "Atenção", "Selecione um paciente.")
            return
        paciente_id = int(sel.split(" - ", 1)[0])
        exames_ids = [eid for eid, chk in self._exame_checks.items() if chk.isChecked()]
        if not exames_ids:
            QMessageBox.warning(self, "Atenção", "Selecione ao menos um exame.")
            return

        pedido_id = LabRepository.criar_atendimento(
            paciente_id, self.entry_medico.text(), exames_ids
        )
        self.entry_medico.clear()
        self._refresh_all()

        cfg = LabRepository.obter_config_impressao()
        if cfg.get("etiqueta_auto"):
            self._imprimir_etiqueta_por_id(pedido_id, silencioso=True)

        reply = QMessageBox.question(
            self,
            "Atendimento Criado",
            f"Pedido #{pedido_id} gerado com sucesso.\nDeseja imprimir a etiqueta agora?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self._imprimir_etiqueta_por_id(pedido_id, silencioso=False)

    def _atualizar_pedido_selecionado(self):
        if self._selected_pedido_id is None:
            QMessageBox.warning(self, "Atenção", "Selecione um pedido na tabela.")
            return
        sel = self.combo_paciente.currentText()
        if not sel or " - " not in sel:
            QMessageBox.warning(self, "Atenção", "Selecione um paciente.")
            return
        paciente_id = int(sel.split(" - ", 1)[0])
        LabRepository.atualizar_atendimento(
            self._selected_pedido_id,
            paciente_id,
            self.entry_medico.text(),
            self.combo_status_pedido.currentText(),
        )
        QMessageBox.information(self, "Sucesso", f"Pedido #{self._selected_pedido_id} atualizado.")
        self._refresh_all()

    def _excluir_pedido_selecionado(self):
        if self._selected_pedido_id is None:
            QMessageBox.warning(self, "Atenção", "Selecione um pedido na tabela.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar exclusão",
            f"Deseja excluir o pedido #{self._selected_pedido_id} e seus exames?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        LabRepository.excluir_atendimento(self._selected_pedido_id)
        QMessageBox.information(self, "Excluído", "Pedido excluído.")
        self._limpar_form_pedido()
        self._refresh_all()

    def _imprimir_etiqueta_pedido_selecionado(self):
        row = self.tree_pedidos.currentRow()
        if row < 0 and self.tree_pedidos.selectedItems():
            row = self.tree_pedidos.selectedItems()[0].row()
        if row is not None and row >= 0 and self.tree_pedidos.item(row, 0):
            pedido_id = int(self.tree_pedidos.item(row, 0).text())
            self._imprimir_etiqueta_por_id(pedido_id, silencioso=False)
            return
        if self._selected_pedido_id is not None:
            self._imprimir_etiqueta_por_id(self._selected_pedido_id, silencioso=False)
            return
        QMessageBox.warning(self, "Atenção", "Selecione um pedido na tabela.")

    def _imprimir_etiqueta_por_id(self, atendimento_id: int, silencioso: bool = False):
        try:
            atendimento, itens, _ = LabRepository.buscar_dados_laudo(atendimento_id)
            if not atendimento:
                if not silencioso:
                    QMessageBox.critical(self, "Erro", f"Atendimento #{atendimento_id} não encontrado.")
                return

            cfg = LabRepository.obter_config_impressao()
            copias = max(1, int(cfg.get("etiqueta_copias") or 1))
            imp_nome = (cfg.get("etiqueta_impressora") or "").strip()
            srv_ws = (cfg.get("servidor") or "").strip()

            ultimo_pdf, ultimo_zpl, ultimo_status = "", "", ""
            for _ in range(copias):
                ultimo_pdf, ultimo_zpl, ultimo_status = imprimir_etiqueta_atendimento(
                    atendimento=atendimento,
                    itens=itens,
                    output_dir=_get_base_dir(),
                    abrir_automaticamente=not silencioso,
                    impressora_nome=imp_nome,
                    servidor_ws=srv_ws,
                )

            if not silencioso:
                destino = imp_nome if imp_nome else "Visualizador PDF (nenhuma impressora selecionada na aba Impressão)"
                QMessageBox.information(
                    self,
                    "Etiqueta",
                    f"Status: {ultimo_status}\n"
                    f"Impressora: {destino}\n"
                    f"Cópias: {copias}\n\n"
                    f"PDF: {ultimo_pdf}\n"
                    f"ZPL: {ultimo_zpl}",
                )
        except Exception as exc:
            if not silencioso:
                QMessageBox.critical(
                    self,
                    "Erro ao imprimir etiqueta",
                    f"Não foi possível imprimir a etiqueta do pedido #{atendimento_id}.\n\nDetalhes: {exc}",
                )

    # --- PÁGINA 4: RESULTADOS & LAUDOS ---
    def _build_resultados_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        lbl = QLabel("Resultados & Emissão de Laudos")
        lbl.setStyleSheet("font-size: 19px; font-weight: bold; color: #F8FAFC; background: transparent;")
        layout.addWidget(lbl)

        bar = QFrame()
        bar.setObjectName("Card")
        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(16, 12, 16, 12)
        bar_layout.setSpacing(10)

        bar_layout.addWidget(self._make_section_label("Atendimento:"))
        self.combo_atendimento_res = QComboBox()
        self.combo_atendimento_res.setMinimumWidth(260)
        self.combo_atendimento_res.currentTextChanged.connect(
            lambda _t: self._carregar_itens_resultado()
        )
        bar_layout.addWidget(self.combo_atendimento_res)

        self.entry_valor_res = QLineEdit()
        self.entry_valor_res.setPlaceholderText("Valor do resultado...")
        self.entry_valor_res.setFixedWidth(155)
        self.entry_valor_res.returnPressed.connect(self._salvar_item_resultado)
        bar_layout.addWidget(self.entry_valor_res)

        btn_salvar = QPushButton("✓  Salvar / Liberar")
        btn_salvar.setObjectName("SuccessBtn")
        btn_salvar.setCursor(Qt.PointingHandCursor)
        btn_salvar.clicked.connect(self._salvar_item_resultado)
        bar_layout.addWidget(btn_salvar)

        btn_limpar_res = QPushButton("Limpar")
        btn_limpar_res.setObjectName("SecondaryBtn")
        btn_limpar_res.setCursor(Qt.PointingHandCursor)
        btn_limpar_res.clicked.connect(self._limpar_item_resultado)
        bar_layout.addWidget(btn_limpar_res)

        btn_del_item = QPushButton("Remover Item")
        btn_del_item.setObjectName("DangerBtn")
        btn_del_item.setCursor(Qt.PointingHandCursor)
        btn_del_item.clicked.connect(self._excluir_item_resultado)
        bar_layout.addWidget(btn_del_item)

        bar_layout.addStretch()

        btn_etiq = QPushButton("🖨  Etiqueta")
        btn_etiq.setObjectName("SecondaryBtn")
        btn_etiq.setCursor(Qt.PointingHandCursor)
        btn_etiq.clicked.connect(self._imprimir_etiqueta_atual)
        bar_layout.addWidget(btn_etiq)

        btn_pdf = QPushButton("📄  Gerar Laudo PDF")
        btn_pdf.setObjectName("ActionBtn")
        btn_pdf.setCursor(Qt.PointingHandCursor)
        btn_pdf.clicked.connect(self._gerar_laudo_atual)
        bar_layout.addWidget(btn_pdf)

        layout.addWidget(bar)

        table_card = QFrame()
        table_card.setObjectName("Card")
        t_layout = QVBoxLayout(table_card)
        t_layout.setContentsMargins(14, 14, 14, 14)

        self.tree_resultados = QTableWidget(0, 7)
        self.tree_resultados.setHorizontalHeaderLabels(
            ["ID", "CÓD.", "EXAME", "RESULTADO", "UNID.", "VALOR DE REFERÊNCIA", "STATUS"]
        )
        self.tree_resultados.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self._style_table(self.tree_resultados)
        self.tree_resultados.itemSelectionChanged.connect(self._on_item_resultado_selecionado)
        t_layout.addWidget(self.tree_resultados)

        layout.addWidget(table_card, 1)
        return page

    def _on_item_resultado_selecionado(self):
        row = self.tree_resultados.currentRow()
        if row < 0:
            return
        val = self.tree_resultados.item(row, 3).text()
        self.entry_valor_res.setText("" if val == "-" else val)
        self.entry_valor_res.setFocus()

    def _carregar_itens_resultado(self):
        self.tree_resultados.setRowCount(0)
        sel = self.combo_atendimento_res.currentText()
        if not sel or not sel.startswith("#"):
            return
        atendimento_id = int(sel.split("#", 1)[1].split(" ", 1)[0])
        itens = LabRepository.buscar_itens_atendimento(atendimento_id)
        for row_idx, item in enumerate(itens):
            self.tree_resultados.insertRow(row_idx)
            status_val = (item["status_item"] or "PENDENTE").upper()
            vals = [
                str(item["item_id"]),
                item["codigo"],
                item["nome"],
                item["resultado"] or "-",
                item["unidade_medida"],
                item["valor_referencia"],
                status_val,
            ]
            cor_status = (
                "#34D399"
                if status_val == "LIBERADO"
                else ("#FBBF24" if status_val == "CONFERENCIA" else "#94A3B8")
            )
            for col_idx, v in enumerate(vals):
                cell = QTableWidgetItem(v)
                if col_idx == 6:
                    cell.setForeground(QColor(cor_status))
                self.tree_resultados.setItem(row_idx, col_idx, cell)

    def _salvar_item_resultado(self):
        selected = self.tree_resultados.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Atenção", "Selecione um exame na tabela.")
            return
        valor = self.entry_valor_res.text().strip()
        if not valor:
            QMessageBox.warning(self, "Atenção", "Informe o valor do resultado.")
            return
        row = self.tree_resultados.currentRow()
        item_id = int(self.tree_resultados.item(row, 0).text())
        LabRepository.salvar_resultado(item_id, valor, self.usuario["id"])
        self.entry_valor_res.clear()
        self._carregar_itens_resultado()
        self._refresh_dashboard()

    def _limpar_item_resultado(self):
        selected = self.tree_resultados.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Atenção", "Selecione um exame na tabela.")
            return
        row = self.tree_resultados.currentRow()
        item_id = int(self.tree_resultados.item(row, 0).text())
        LabRepository.limpar_resultado_item(item_id)
        self.entry_valor_res.clear()
        self._carregar_itens_resultado()
        self._refresh_dashboard()

    def _excluir_item_resultado(self):
        selected = self.tree_resultados.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Atenção", "Selecione um exame na tabela.")
            return
        row = self.tree_resultados.currentRow()
        item_id = int(self.tree_resultados.item(row, 0).text())
        reply = QMessageBox.question(
            self,
            "Confirmar remoção",
            "Remover este exame do atendimento?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            LabRepository.excluir_item_atendimento(item_id)
            self._carregar_itens_resultado()
            self._refresh_dashboard()

    def _imprimir_etiqueta_atual(self):
        sel = self.combo_atendimento_res.currentText()
        if not sel or not sel.startswith("#"):
            QMessageBox.warning(self, "Atenção", "Selecione um atendimento.")
            return
        atendimento_id = int(sel.split("#", 1)[1].split(" ", 1)[0])
        self._imprimir_etiqueta_por_id(atendimento_id, silencioso=False)

    def _gerar_laudo_atual(self):
        sel = self.combo_atendimento_res.currentText()
        if not sel or not sel.startswith("#"):
            QMessageBox.warning(self, "Atenção", "Selecione um atendimento.")
            return
        atendimento_id = int(sel.split("#", 1)[1].split(" ", 1)[0])
        atendimento, itens, responsavel = LabRepository.buscar_dados_laudo(atendimento_id)
        if not atendimento:
            QMessageBox.critical(self, "Erro", "Atendimento não encontrado.")
            return
        if not responsavel:
            responsavel = {
                "nome": self.usuario["nome"],
                "registro": self.usuario.get("registro_profissional") or self.usuario["perfil"],
            }
        pdf_path = gerar_laudo_pdf(
            atendimento=atendimento,
            itens=itens,
            responsavel=responsavel,
            output_dir=_get_base_dir(),
            abrir_automaticamente=True,
        )
        QMessageBox.information(self, "Laudo Gerado", f"PDF salvo em:\n{pdf_path}")

    # --- PÁGINA 5: PLANOS & PREÇOS ---
    def _build_planos_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        lbl = QLabel("Gestão de Planos, Convênios, Preços e Vínculos")
        lbl.setStyleSheet("font-size: 19px; font-weight: bold; color: #F8FAFC; background: transparent;")
        layout.addWidget(lbl)

        tabs = QTabWidget()
        tabs.addTab(self._build_subtab_tipos_planos(), "1. Tipos de Planos")
        tabs.addTab(self._build_subtab_planos_empresa(), "2. Planos (Empresa)")
        tabs.addTab(self._build_subtab_tabela_precos(), "3. Tabela de Preços")
        tabs.addTab(self._build_subtab_vinculo_usuario_tipo(), "4. Usuário × Tipo de Plano")
        layout.addWidget(tabs, 1)
        return page

    def _build_subtab_tipos_planos(self) -> QWidget:
        tab = QWidget()
        hbox = QHBoxLayout(tab)
        hbox.setContentsMargins(16, 16, 16, 16)
        hbox.setSpacing(16)

        form_card = QFrame()
        form_card.setObjectName("MiniCard")
        form_card.setFixedWidth(355)
        form = QVBoxLayout(form_card)
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(8)

        self.lbl_tp_title = QLabel("Novo Tipo de Plano")
        self.lbl_tp_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #60A5FA; background: transparent;")
        form.addWidget(self.lbl_tp_title)

        form.addWidget(self._make_section_label("Código (ex.: UNIM, PART, CORP) *"))
        self.tp_codigo = QLineEdit()
        self.tp_codigo.setPlaceholderText("EX.: CONV_EMP")
        form.addWidget(self.tp_codigo)

        form.addWidget(self._make_section_label("Nome do Tipo de Plano *"))
        self.tp_nome = QLineEdit()
        self.tp_nome.setPlaceholderText("Ex.: Convênio Empresarial")
        form.addWidget(self.tp_nome)

        form.addWidget(self._make_section_label("Descrição"))
        self.tp_desc = QLineEdit()
        self.tp_desc.setPlaceholderText("Detalhes do tipo de plano")
        form.addWidget(self.tp_desc)

        self.tp_ativo = QCheckBox("Tipo de plano ativo")
        self.tp_ativo.setChecked(True)
        form.addWidget(self.tp_ativo)

        form.addSpacing(8)
        btn_add = QPushButton("✓  Salvar / Atualizar Tipo")
        btn_add.setObjectName("ActionBtn")
        btn_add.setCursor(Qt.PointingHandCursor)
        btn_add.clicked.connect(self._salvar_ou_atualizar_tipo_plano)
        form.addWidget(btn_add)

        tp_row = QHBoxLayout()
        tp_row.setSpacing(8)
        btn_del = QPushButton("Excluir")
        btn_del.setObjectName("DangerBtn")
        btn_del.setCursor(Qt.PointingHandCursor)
        btn_del.clicked.connect(self._excluir_tipo_plano)

        btn_clr = QPushButton("Limpar")
        btn_clr.setObjectName("SecondaryBtn")
        btn_clr.setCursor(Qt.PointingHandCursor)
        btn_clr.clicked.connect(self._limpar_tipo_plano)

        tp_row.addWidget(btn_del, 1)
        tp_row.addWidget(btn_clr, 1)
        form.addLayout(tp_row)
        form.addStretch()

        self.table_tipos_planos = QTableWidget(0, 4)
        self.table_tipos_planos.setHorizontalHeaderLabels(["ID", "CÓDIGO", "NOME", "DESCRIÇÃO / STATUS"])
        self.table_tipos_planos.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self._style_table(self.table_tipos_planos)
        self.table_tipos_planos.itemSelectionChanged.connect(self._on_tipo_plano_selecionado)

        hbox.addWidget(form_card)
        hbox.addWidget(self.table_tipos_planos, 1)
        return tab

    def _limpar_tipo_plano(self):
        self._selected_tipo_plano_id = None
        self.lbl_tp_title.setText("Novo Tipo de Plano")
        self.tp_codigo.clear()
        self.tp_nome.clear()
        self.tp_desc.clear()
        self.tp_ativo.setChecked(True)
        self.table_tipos_planos.clearSelection()

    def _on_tipo_plano_selecionado(self):
        row = self.table_tipos_planos.currentRow()
        if row < 0:
            return
        self._selected_tipo_plano_id = int(self.table_tipos_planos.item(row, 0).text())
        self.lbl_tp_title.setText(f"Editando Tipo #{self._selected_tipo_plano_id}")
        self.tp_codigo.setText(self.table_tipos_planos.item(row, 1).text())
        self.tp_nome.setText(self.table_tipos_planos.item(row, 2).text())
        desc_status = self.table_tipos_planos.item(row, 3).text()
        self.tp_ativo.setChecked("(Inativo)" not in desc_status)
        if desc_status.endswith(" (Ativo)"):
            desc_status = desc_status[:-8]
        elif desc_status.endswith(" (Inativo)"):
            desc_status = desc_status[:-10]
        self.tp_desc.setText("" if desc_status == "-" else desc_status)

    def _salvar_ou_atualizar_tipo_plano(self):
        codigo = self.tp_codigo.text().strip()
        nome = self.tp_nome.text().strip()
        if not codigo or not nome:
            QMessageBox.warning(self, "Atenção", "Informe código e nome do tipo de plano.")
            return
        try:
            if self._selected_tipo_plano_id is None:
                LabRepository.cadastrar_tipo_plano(
                    codigo=codigo,
                    nome=nome,
                    descricao=self.tp_desc.text().strip(),
                    ativo=self.tp_ativo.isChecked(),
                )
                QMessageBox.information(self, "Sucesso", "Tipo de plano cadastrado.")
            else:
                LabRepository.atualizar_tipo_plano(
                    tipo_id=self._selected_tipo_plano_id,
                    codigo=codigo,
                    nome=nome,
                    descricao=self.tp_desc.text().strip(),
                    ativo=self.tp_ativo.isChecked(),
                )
                QMessageBox.information(self, "Sucesso", "Tipo de plano atualizado.")
            self._limpar_tipo_plano()
            self._refresh_planos_module()
        except Exception as exc:
            QMessageBox.critical(self, "Erro", f"Não foi possível salvar tipo de plano.\n{exc}")

    def _excluir_tipo_plano(self):
        if self._selected_tipo_plano_id is None:
            QMessageBox.warning(self, "Atenção", "Selecione um tipo de plano na tabela.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar exclusão",
            f"Deseja excluir o tipo de plano #{self._selected_tipo_plano_id}?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            LabRepository.excluir_tipo_plano(self._selected_tipo_plano_id)
            QMessageBox.information(self, "Excluído", "Tipo de plano removido.")
            self._limpar_tipo_plano()
            self._refresh_planos_module()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Não foi possível excluir",
                f"Existem planos ou vínculos usando este tipo.\n{exc}",
            )

    def _build_subtab_planos_empresa(self) -> QWidget:
        tab = QWidget()
        hbox = QHBoxLayout(tab)
        hbox.setContentsMargins(16, 16, 16, 16)
        hbox.setSpacing(16)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedWidth(465)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        form_card = QFrame()
        form_card.setObjectName("MiniCard")
        grid = QGridLayout(form_card)
        grid.setContentsMargins(16, 16, 16, 16)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(7)

        row = 0
        self.lbl_pl_title = QLabel("Novo Plano (Empresa)")
        self.lbl_pl_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #60A5FA; background: transparent;")
        grid.addWidget(self.lbl_pl_title, row, 0, 1, 2)

        row += 1
        grid.addWidget(self._make_section_label("Tipo de Plano *"), row, 0)
        self.pl_tipo_combo = QComboBox()
        grid.addWidget(self.pl_tipo_combo, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("CNPJ *"), row, 0)
        self.pl_cnpj = QLineEdit()
        self.pl_cnpj.setPlaceholderText("00.000.000/0001-00")
        grid.addWidget(self.pl_cnpj, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Razão Social *"), row, 0)
        self.pl_razao = QLineEdit()
        self.pl_razao.setPlaceholderText("Razão social da empresa/plano")
        grid.addWidget(self.pl_razao, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Nome Fantasia *"), row, 0)
        self.pl_fantasia = QLineEdit()
        self.pl_fantasia.setPlaceholderText("Nome fantasia")
        grid.addWidget(self.pl_fantasia, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Insc. Estadual"), row, 0)
        self.pl_ie = QLineEdit()
        grid.addWidget(self.pl_ie, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Insc. Municipal"), row, 0)
        self.pl_im = QLineEdit()
        grid.addWidget(self.pl_im, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Registro ANS"), row, 0)
        self.pl_ans = QLineEdit()
        self.pl_ans.setPlaceholderText("Se aplicável")
        grid.addWidget(self.pl_ans, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("E-mail"), row, 0)
        self.pl_email = QLineEdit()
        self.pl_email.setPlaceholderText("financeiro@empresa.com.br")
        grid.addWidget(self.pl_email, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Telefone"), row, 0)
        self.pl_tel = QLineEdit()
        self.pl_tel.setPlaceholderText("(00) 0000-0000")
        grid.addWidget(self.pl_tel, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("CEP"), row, 0)
        self.pl_cep = QLineEdit()
        self.pl_cep.setPlaceholderText("00000-000")
        grid.addWidget(self.pl_cep, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Logradouro"), row, 0)
        self.pl_logradouro = QLineEdit()
        self.pl_logradouro.setPlaceholderText("Rua / Av.")
        grid.addWidget(self.pl_logradouro, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Número / Compl."), row, 0)
        num_box = QHBoxLayout()
        num_box.setSpacing(6)
        self.pl_numero = QLineEdit()
        self.pl_numero.setPlaceholderText("Nº")
        self.pl_numero.setFixedWidth(75)
        self.pl_compl = QLineEdit()
        self.pl_compl.setPlaceholderText("Sala / Bloco")
        num_box.addWidget(self.pl_numero)
        num_box.addWidget(self.pl_compl)
        grid.addLayout(num_box, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Bairro"), row, 0)
        self.pl_bairro = QLineEdit()
        grid.addWidget(self.pl_bairro, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Cidade / UF"), row, 0)
        cid_box = QHBoxLayout()
        cid_box.setSpacing(6)
        self.pl_cidade = QLineEdit()
        self.pl_cidade.setPlaceholderText("Cidade")
        self.pl_uf = QLineEdit()
        self.pl_uf.setPlaceholderText("UF")
        self.pl_uf.setFixedWidth(55)
        cid_box.addWidget(self.pl_cidade)
        cid_box.addWidget(self.pl_uf)
        grid.addLayout(cid_box, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Contato Resp."), row, 0)
        self.pl_contato = QLineEdit()
        self.pl_contato.setPlaceholderText("Nome do responsável")
        grid.addWidget(self.pl_contato, row, 1)

        row += 1
        grid.addWidget(self._make_section_label("Observações"), row, 0)
        self.pl_obs = QLineEdit()
        grid.addWidget(self.pl_obs, row, 1)

        row += 1
        self.pl_ativo = QCheckBox("Plano ativo")
        self.pl_ativo.setChecked(True)
        grid.addWidget(self.pl_ativo, row, 1)

        row += 1
        btn_save_plano = QPushButton("✓  Salvar / Atualizar Plano")
        btn_save_plano.setObjectName("ActionBtn")
        btn_save_plano.setCursor(Qt.PointingHandCursor)
        btn_save_plano.clicked.connect(self._salvar_ou_atualizar_plano)
        grid.addWidget(btn_save_plano, row, 0, 1, 2)

        row += 1
        pl_row = QHBoxLayout()
        pl_row.setSpacing(8)
        btn_del_plano = QPushButton("Excluir Plano")
        btn_del_plano.setObjectName("DangerBtn")
        btn_del_plano.setCursor(Qt.PointingHandCursor)
        btn_del_plano.clicked.connect(self._excluir_plano)

        btn_clr_plano = QPushButton("Limpar Campos")
        btn_clr_plano.setObjectName("SecondaryBtn")
        btn_clr_plano.setCursor(Qt.PointingHandCursor)
        btn_clr_plano.clicked.connect(self._limpar_form_plano)

        pl_row.addWidget(btn_del_plano, 1)
        pl_row.addWidget(btn_clr_plano, 1)
        grid.addLayout(pl_row, row, 0, 1, 2)

        scroll.setWidget(form_card)

        self.table_planos = QTableWidget(0, 6)
        self.table_planos.setHorizontalHeaderLabels(
            ["ID", "TIPO", "NOME FANTASIA / RAZÃO", "CNPJ", "CIDADE/UF", "CONTATO / TEL"]
        )
        self.table_planos.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self._style_table(self.table_planos)
        self.table_planos.itemSelectionChanged.connect(self._on_plano_selecionado)

        hbox.addWidget(scroll)
        hbox.addWidget(self.table_planos, 1)
        return tab

    def _limpar_form_plano(self):
        self._selected_plano_id = None
        self.lbl_pl_title.setText("Novo Plano (Empresa)")
        for w in (
            self.pl_cnpj,
            self.pl_razao,
            self.pl_fantasia,
            self.pl_ie,
            self.pl_im,
            self.pl_ans,
            self.pl_email,
            self.pl_tel,
            self.pl_cep,
            self.pl_logradouro,
            self.pl_numero,
            self.pl_compl,
            self.pl_bairro,
            self.pl_cidade,
            self.pl_uf,
            self.pl_contato,
            self.pl_obs,
        ):
            w.clear()
        self.pl_ativo.setChecked(True)
        self.table_planos.clearSelection()

    def _on_plano_selecionado(self):
        row = self.table_planos.currentRow()
        if row < 0:
            return
        plano_id = int(self.table_planos.item(row, 0).text())
        plano = LabRepository.buscar_plano_por_id(plano_id)
        if not plano:
            return
        self._selected_plano_id = plano_id
        self.lbl_pl_title.setText(f"Editando Plano #{plano_id}")
        for i in range(self.pl_tipo_combo.count()):
            if self.pl_tipo_combo.itemText(i).startswith(f"{plano['tipo_plano_id']} - "):
                self.pl_tipo_combo.setCurrentIndex(i)
                break
        self.pl_cnpj.setText(plano.get("cnpj") or "")
        self.pl_razao.setText(plano.get("razao_social") or "")
        self.pl_fantasia.setText(plano.get("nome_fantasia") or "")
        self.pl_ie.setText(plano.get("inscricao_estadual") or "")
        self.pl_im.setText(plano.get("inscricao_municipal") or "")
        self.pl_ans.setText(plano.get("registro_ans") or "")
        self.pl_email.setText(plano.get("email") or "")
        self.pl_tel.setText(plano.get("telefone") or "")
        self.pl_cep.setText(plano.get("cep") or "")
        self.pl_logradouro.setText(plano.get("logradouro") or "")
        self.pl_numero.setText(plano.get("numero") or "")
        self.pl_compl.setText(plano.get("complemento") or "")
        self.pl_bairro.setText(plano.get("bairro") or "")
        self.pl_cidade.setText(plano.get("cidade") or "")
        self.pl_uf.setText(plano.get("uf") or "")
        self.pl_contato.setText(plano.get("responsavel_contato") or "")
        self.pl_obs.setText(plano.get("observacoes") or "")
        self.pl_ativo.setChecked(bool(plano.get("ativo", 1)))

    def _salvar_ou_atualizar_plano(self):
        tipo_txt = self.pl_tipo_combo.currentText()
        if not tipo_txt or " - " not in tipo_txt:
            QMessageBox.warning(self, "Atenção", "Cadastre e selecione um tipo de plano.")
            return
        razao = self.pl_razao.text().strip()
        fantasia = self.pl_fantasia.text().strip()
        cnpj = self.pl_cnpj.text().strip()
        if not all([razao, fantasia, cnpj]):
            QMessageBox.warning(self, "Atenção", "Preencha CNPJ, Razão Social e Nome Fantasia.")
            return

        tipo_id = int(tipo_txt.split(" - ", 1)[0])
        dados = {
            "tipo_plano_id": tipo_id,
            "razao_social": razao,
            "nome_fantasia": fantasia,
            "cnpj": cnpj,
            "inscricao_estadual": self.pl_ie.text(),
            "inscricao_municipal": self.pl_im.text(),
            "registro_ans": self.pl_ans.text(),
            "email": self.pl_email.text(),
            "telefone": self.pl_tel.text(),
            "cep": self.pl_cep.text(),
            "logradouro": self.pl_logradouro.text(),
            "numero": self.pl_numero.text(),
            "complemento": self.pl_compl.text(),
            "bairro": self.pl_bairro.text(),
            "cidade": self.pl_cidade.text(),
            "uf": self.pl_uf.text(),
            "responsavel_contato": self.pl_contato.text(),
            "observacoes": self.pl_obs.text(),
            "ativo": self.pl_ativo.isChecked(),
        }
        try:
            if self._selected_plano_id is None:
                LabRepository.cadastrar_plano(dados)
                QMessageBox.information(self, "Sucesso", "Plano cadastrado com sucesso.")
            else:
                LabRepository.atualizar_plano(self._selected_plano_id, dados)
                QMessageBox.information(self, "Sucesso", "Plano atualizado com sucesso.")
            self._limpar_form_plano()
            self._refresh_planos_module()
        except Exception as exc:
            QMessageBox.critical(self, "Erro", f"Não foi possível salvar plano.\n{exc}")

    def _excluir_plano(self):
        if self._selected_plano_id is None:
            QMessageBox.warning(self, "Atenção", "Selecione um plano na tabela.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar exclusão",
            f"Deseja excluir o plano #{self._selected_plano_id}?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            LabRepository.excluir_plano(self._selected_plano_id)
            QMessageBox.information(self, "Excluído", "Plano excluído.")
            self._limpar_form_plano()
            self._refresh_planos_module()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Não foi possível excluir",
                f"O plano pode possuir tabela de preços vinculada.\n{exc}",
            )

    def _build_subtab_tabela_precos(self) -> QWidget:
        tab = QWidget()
        vbox = QVBoxLayout(tab)
        vbox.setContentsMargins(16, 16, 16, 16)
        vbox.setSpacing(12)

        top_bar = QFrame()
        top_bar.setObjectName("MiniCard")
        tb_layout = QHBoxLayout(top_bar)
        tb_layout.setContentsMargins(14, 10, 14, 10)
        tb_layout.setSpacing(8)

        tb_layout.addWidget(self._make_section_label("Plano:"))
        self.preco_plano_combo = QComboBox()
        self.preco_plano_combo.setMinimumWidth(230)
        self.preco_plano_combo.currentTextChanged.connect(lambda _t: self._carregar_tabela_precos())
        tb_layout.addWidget(self.preco_plano_combo)

        tb_layout.addWidget(self._make_section_label("Exame:"))
        self.preco_exame_combo = QComboBox()
        self.preco_exame_combo.setMinimumWidth(210)
        tb_layout.addWidget(self.preco_exame_combo)

        self.preco_cod_tab = QLineEdit()
        self.preco_cod_tab.setPlaceholderText("Cód. tabela")
        self.preco_cod_tab.setFixedWidth(100)
        tb_layout.addWidget(self.preco_cod_tab)

        self.preco_valor = QLineEdit()
        self.preco_valor.setPlaceholderText("Preço (25.00)")
        self.preco_valor.setFixedWidth(115)
        tb_layout.addWidget(self.preco_valor)

        self.preco_vigencia = QLineEdit()
        self.preco_vigencia.setPlaceholderText("Vigência")
        self.preco_vigencia.setFixedWidth(105)
        tb_layout.addWidget(self.preco_vigencia)

        btn_save_preco = QPushButton("✓  Salvar")
        btn_save_preco.setObjectName("SuccessBtn")
        btn_save_preco.setCursor(Qt.PointingHandCursor)
        btn_save_preco.clicked.connect(self._salvar_preco_plano)
        tb_layout.addWidget(btn_save_preco)

        btn_del_preco = QPushButton("Excluir")
        btn_del_preco.setObjectName("DangerBtn")
        btn_del_preco.setCursor(Qt.PointingHandCursor)
        btn_del_preco.clicked.connect(self._excluir_preco_plano)
        tb_layout.addWidget(btn_del_preco)

        vbox.addWidget(top_bar)

        self.table_precos = QTableWidget(0, 6)
        self.table_precos.setHorizontalHeaderLabels(
            ["ID", "EXAME", "CÓD. TABELA", "PREÇO (R$)", "VIGÊNCIA", "OBSERVAÇÃO"]
        )
        self.table_precos.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._style_table(self.table_precos)
        self.table_precos.itemSelectionChanged.connect(self._on_preco_selecionado)
        vbox.addWidget(self.table_precos, 1)
        return tab

    def _on_preco_selecionado(self):
        row = self.table_precos.currentRow()
        if row < 0:
            return
        self._selected_preco_id = int(self.table_precos.item(row, 0).text())
        exame_txt = self.table_precos.item(row, 1).text()
        cod_exame = exame_txt.split(" — ", 1)[0].strip()
        for i in range(self.preco_exame_combo.count()):
            if f" - {cod_exame} (" in self.preco_exame_combo.itemText(i):
                self.preco_exame_combo.setCurrentIndex(i)
                break
        cod_tab = self.table_precos.item(row, 2).text()
        self.preco_cod_tab.setText("" if cod_tab == "-" else cod_tab)
        preco_txt = self.table_precos.item(row, 3).text().replace("R$", "").strip().replace(",", ".")
        self.preco_valor.setText(preco_txt)
        vig_txt = self.table_precos.item(row, 4).text()
        self.preco_vigencia.setText("" if vig_txt == "-" else vig_txt)

    def _salvar_preco_plano(self):
        plano_txt = self.preco_plano_combo.currentText()
        exame_txt = self.preco_exame_combo.currentText()
        if not plano_txt or " - " not in plano_txt:
            QMessageBox.warning(self, "Atenção", "Selecione um plano.")
            return
        if not exame_txt or " - " not in exame_txt:
            QMessageBox.warning(self, "Atenção", "Selecione um exame.")
            return

        preco_raw = self.preco_valor.text().strip().replace(",", ".")
        try:
            preco_val = float(preco_raw)
            if preco_val < 0:
                raise ValueError()
        except ValueError:
            QMessageBox.warning(self, "Preço inválido", "Informe um valor numérico válido.")
            return

        plano_id = int(plano_txt.split(" - ", 1)[0])
        exame_id = int(exame_txt.split(" - ", 1)[0])

        LabRepository.salvar_preco_plano(
            plano_id=plano_id,
            exame_id=exame_id,
            preco=preco_val,
            codigo_tabela=self.preco_cod_tab.text(),
            vigencia_inicio=self.preco_vigencia.text(),
        )
        QMessageBox.information(self, "Sucesso", "Preço salvo na tabela do plano.")
        self._selected_preco_id = None
        self.preco_cod_tab.clear()
        self.preco_valor.clear()
        self.preco_vigencia.clear()
        self._carregar_tabela_precos()

    def _excluir_preco_plano(self):
        if self._selected_preco_id is None:
            QMessageBox.warning(self, "Atenção", "Selecione um preço na tabela.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar exclusão",
            "Deseja excluir este preço da tabela do plano?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        LabRepository.excluir_preco_plano(self._selected_preco_id)
        self._selected_preco_id = None
        QMessageBox.information(self, "Excluído", "Preço removido.")
        self._carregar_tabela_precos()

    def _carregar_tabela_precos(self):
        self.table_precos.setRowCount(0)
        self._selected_preco_id = None
        plano_txt = self.preco_plano_combo.currentText()
        if not plano_txt or " - " not in plano_txt:
            return
        plano_id = int(plano_txt.split(" - ", 1)[0])
        for row_idx, item in enumerate(LabRepository.listar_precos_por_plano(plano_id)):
            self.table_precos.insertRow(row_idx)
            preco_fmt = f"R$ {float(item['preco']):.2f}".replace(".", ",")
            vals = [
                str(item["id"]),
                f"{item['exame_codigo']} — {item['exame_nome']}",
                item.get("codigo_tabela") or "-",
                preco_fmt,
                item.get("vigencia_inicio") or "-",
                item.get("observacao") or "-",
            ]
            for c, v in enumerate(vals):
                cell = QTableWidgetItem(v)
                if c == 3:
                    cell.setForeground(QColor("#34D399"))
                self.table_precos.setItem(row_idx, c, cell)

    def _build_subtab_vinculo_usuario_tipo(self) -> QWidget:
        tab = QWidget()
        vbox = QVBoxLayout(tab)
        vbox.setContentsMargins(16, 16, 16, 16)
        vbox.setSpacing(12)

        bar = QFrame()
        bar.setObjectName("MiniCard")
        b_layout = QHBoxLayout(bar)
        b_layout.setContentsMargins(14, 10, 14, 10)
        b_layout.setSpacing(10)

        b_layout.addWidget(self._make_section_label("Usuário:"))
        self.vinc_usuario_combo = QComboBox()
        self.vinc_usuario_combo.setMinimumWidth(260)
        b_layout.addWidget(self.vinc_usuario_combo)

        b_layout.addWidget(self._make_section_label("Tipo de Plano:"))
        self.vinc_tipo_combo = QComboBox()
        self.vinc_tipo_combo.setMinimumWidth(260)
        b_layout.addWidget(self.vinc_tipo_combo)

        btn_vinc = QPushButton("+  Vincular Usuário")
        btn_vinc.setObjectName("ActionBtn")
        btn_vinc.setCursor(Qt.PointingHandCursor)
        btn_vinc.clicked.connect(self._vincular_usuario_tipo)
        b_layout.addWidget(btn_vinc)

        btn_desvinc = QPushButton("Remover Vínculo")
        btn_desvinc.setObjectName("DangerBtn")
        btn_desvinc.setCursor(Qt.PointingHandCursor)
        btn_desvinc.clicked.connect(self._remover_vinculo_usuario_tipo)
        b_layout.addWidget(btn_desvinc)
        b_layout.addStretch()

        vbox.addWidget(bar)

        self.table_vinculos_utp = QTableWidget(0, 5)
        self.table_vinculos_utp.setHorizontalHeaderLabels(
            ["ID", "USUÁRIO", "LOGIN", "PERFIL", "TIPO DE PLANO"]
        )
        self.table_vinculos_utp.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._style_table(self.table_vinculos_utp)
        vbox.addWidget(self.table_vinculos_utp, 1)
        return tab

    def _vincular_usuario_tipo(self):
        u_txt = self.vinc_usuario_combo.currentText()
        t_txt = self.vinc_tipo_combo.currentText()
        if not u_txt or " - " not in u_txt or not t_txt or " - " not in t_txt:
            QMessageBox.warning(self, "Atenção", "Selecione um usuário e um tipo de plano.")
            return
        usuario_id = int(u_txt.split(" - ", 1)[0])
        tipo_id = int(t_txt.split(" - ", 1)[0])
        LabRepository.vincular_usuario_tipo_plano(usuario_id, tipo_id)
        QMessageBox.information(self, "Sucesso", "Vínculo salvo.")
        self._carregar_vinculos_utp()

    def _remover_vinculo_usuario_tipo(self):
        selected = self.table_vinculos_utp.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Atenção", "Selecione um vínculo na tabela.")
            return
        row = self.table_vinculos_utp.currentRow()
        vinculo_id = int(self.table_vinculos_utp.item(row, 0).text())
        LabRepository.desvincular_usuario_tipo_plano(vinculo_id)
        self._carregar_vinculos_utp()

    def _carregar_vinculos_utp(self):
        if not hasattr(self, "table_vinculos_utp"):
            return
        self.table_vinculos_utp.setRowCount(0)
        for row_idx, v in enumerate(LabRepository.listar_vinculos_usuario_tipo_plano()):
            self.table_vinculos_utp.insertRow(row_idx)
            vals = [
                str(v["id"]),
                v["usuario_nome"],
                v["usuario_login"],
                v["usuario_perfil"],
                f"{v['tipo_codigo']} — {v['tipo_nome']}",
            ]
            for c, val in enumerate(vals):
                self.table_vinculos_utp.setItem(row_idx, c, QTableWidgetItem(val))

    def _refresh_planos_module(self):
        if not hasattr(self, "table_tipos_planos"):
            return

        tipos = LabRepository.listar_tipos_planos()
        self.table_tipos_planos.setRowCount(0)
        for r, tp in enumerate(tipos):
            self.table_tipos_planos.insertRow(r)
            status_str = "Ativo" if tp["ativo"] else "Inativo"
            desc_str = f"{tp.get('descricao') or '-'} ({status_str})"
            for c, val in enumerate([str(tp["id"]), tp["codigo"], tp["nome"], desc_str]):
                self.table_tipos_planos.setItem(r, c, QTableWidgetItem(val))

        tipo_atual = self.pl_tipo_combo.currentText()
        self.pl_tipo_combo.clear()
        tipo_vals = [f"{tp['id']} - {tp['nome']}" for tp in tipos if tp["ativo"]]
        self.pl_tipo_combo.addItems(tipo_vals)
        if tipo_atual in tipo_vals:
            self.pl_tipo_combo.setCurrentText(tipo_atual)

        vinc_tipo_atual = self.vinc_tipo_combo.currentText()
        self.vinc_tipo_combo.clear()
        self.vinc_tipo_combo.addItems(tipo_vals)
        if vinc_tipo_atual in tipo_vals:
            self.vinc_tipo_combo.setCurrentText(vinc_tipo_atual)

        planos = LabRepository.listar_planos()
        self.table_planos.setRowCount(0)
        for r, pl in enumerate(planos):
            self.table_planos.insertRow(r)
            cid_uf = f"{pl.get('cidade') or '-'}/{pl.get('uf') or '-'}"
            contato_tel = f"{pl.get('responsavel_contato') or '-'} • {pl.get('telefone') or '-'}"
            vals = [
                str(pl["id"]),
                pl["tipo_plano_nome"],
                f"{pl['nome_fantasia']} ({pl['razao_social']})",
                pl["cnpj"],
                cid_uf,
                contato_tel,
            ]
            for c, val in enumerate(vals):
                self.table_planos.setItem(r, c, QTableWidgetItem(val))

        preco_plano_atual = self.preco_plano_combo.currentText()
        self.preco_plano_combo.blockSignals(True)
        self.preco_plano_combo.clear()
        plano_vals = [f"{pl['id']} - {pl['nome_fantasia']} ({pl['cnpj']})" for pl in planos]
        self.preco_plano_combo.addItems(plano_vals)
        if preco_plano_atual in plano_vals:
            self.preco_plano_combo.setCurrentText(preco_plano_atual)
        self.preco_plano_combo.blockSignals(False)

        preco_exame_atual = self.preco_exame_combo.currentText()
        self.preco_exame_combo.clear()
        exame_vals = [
            f"{ex['id']} - {ex['codigo']} ({ex['nome']})" for ex in LabRepository.listar_exames()
        ]
        self.preco_exame_combo.addItems(exame_vals)
        if preco_exame_atual in exame_vals:
            self.preco_exame_combo.setCurrentText(preco_exame_atual)

        vinc_usr_atual = self.vinc_usuario_combo.currentText()
        self.vinc_usuario_combo.clear()
        usr_vals = [f"{u['id']} - {u['nome']} ({u['login']})" for u in LabRepository.listar_usuarios()]
        self.vinc_usuario_combo.addItems(usr_vals)
        if vinc_usr_atual in usr_vals:
            self.vinc_usuario_combo.setCurrentText(vinc_usr_atual)

        self._carregar_tabela_precos()
        self._carregar_vinculos_utp()

    # --- PÁGINA 6: CATÁLOGO DE EXAMES ---
    def _build_exames_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        lbl = QLabel("Catálogo de Exames & Parâmetros")
        lbl.setStyleSheet("font-size: 19px; font-weight: bold; color: #F8FAFC; background: transparent;")
        layout.addWidget(lbl)

        content = QHBoxLayout()
        content.setSpacing(16)

        form_card = QFrame()
        form_card.setObjectName("Card")
        form_card.setFixedWidth(365)
        form = QVBoxLayout(form_card)
        form.setContentsMargins(18, 18, 18, 18)
        form.setSpacing(8)

        self.lbl_ex_title = QLabel("Novo Exame")
        self.lbl_ex_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #60A5FA; background: transparent;")
        form.addWidget(self.lbl_ex_title)

        self.ex_codigo = QLineEdit()
        self.ex_codigo.setPlaceholderText("Código (ex.: HDL, ALT, T4L)")
        form.addWidget(self._make_section_label("Código *"))
        form.addWidget(self.ex_codigo)

        self.ex_nome = QLineEdit()
        self.ex_nome.setPlaceholderText("Nome completo do exame")
        form.addWidget(self._make_section_label("Nome do exame *"))
        form.addWidget(self.ex_nome)

        self.ex_material = QLineEdit()
        self.ex_material.setPlaceholderText("Ex.: Soro, Sangue Total, Urina")
        form.addWidget(self._make_section_label("Material biológico *"))
        form.addWidget(self.ex_material)

        self.ex_unidade = QLineEdit()
        self.ex_unidade.setPlaceholderText("Ex.: mg/dL, U/L, ng/dL")
        form.addWidget(self._make_section_label("Unidade de medida *"))
        form.addWidget(self.ex_unidade)

        self.ex_ref = QLineEdit()
        self.ex_ref.setPlaceholderText("Ex.: 70 a 99 mg/dL")
        form.addWidget(self._make_section_label("Valor de referência *"))
        form.addWidget(self.ex_ref)

        form.addSpacing(8)
        btn_save = QPushButton("✓  Salvar / Atualizar Exame")
        btn_save.setObjectName("ActionBtn")
        btn_save.setCursor(Qt.PointingHandCursor)
        btn_save.clicked.connect(self._salvar_ou_atualizar_exame)
        form.addWidget(btn_save)

        ex_row = QHBoxLayout()
        ex_row.setSpacing(8)
        btn_del = QPushButton("Excluir Exame")
        btn_del.setObjectName("DangerBtn")
        btn_del.setCursor(Qt.PointingHandCursor)
        btn_del.clicked.connect(self._excluir_exame)

        btn_clr = QPushButton("Limpar Campos")
        btn_clr.setObjectName("SecondaryBtn")
        btn_clr.setCursor(Qt.PointingHandCursor)
        btn_clr.clicked.connect(self._limpar_form_exame)

        ex_row.addWidget(btn_del, 1)
        ex_row.addWidget(btn_clr, 1)
        form.addLayout(ex_row)
        form.addStretch()

        table_card = QFrame()
        table_card.setObjectName("Card")
        t_layout = QVBoxLayout(table_card)
        t_layout.setContentsMargins(14, 14, 14, 14)

        self.tree_exames = QTableWidget(0, 6)
        self.tree_exames.setHorizontalHeaderLabels(
            ["ID", "CÓD.", "EXAME", "MATERIAL", "UNID.", "VALOR DE REFERÊNCIA"]
        )
        self.tree_exames.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self._style_table(self.tree_exames)
        self.tree_exames.itemSelectionChanged.connect(self._on_exame_selecionado)
        t_layout.addWidget(self.tree_exames)

        content.addWidget(form_card)
        content.addWidget(table_card, 1)
        layout.addLayout(content, 1)
        return page

    def _limpar_form_exame(self):
        self._selected_exame_id = None
        self.lbl_ex_title.setText("Novo Exame")
        for w in (self.ex_codigo, self.ex_nome, self.ex_material, self.ex_unidade, self.ex_ref):
            w.clear()
        self.tree_exames.clearSelection()

    def _on_exame_selecionado(self):
        row = self.tree_exames.currentRow()
        if row < 0:
            return
        self._selected_exame_id = int(self.tree_exames.item(row, 0).text())
        self.lbl_ex_title.setText(f"Editando Exame #{self._selected_exame_id}")
        self.ex_codigo.setText(self.tree_exames.item(row, 1).text())
        self.ex_nome.setText(self.tree_exames.item(row, 2).text())
        self.ex_material.setText(self.tree_exames.item(row, 3).text())
        self.ex_unidade.setText(self.tree_exames.item(row, 4).text())
        self.ex_ref.setText(self.tree_exames.item(row, 5).text())

    def _salvar_ou_atualizar_exame(self):
        if not self.pode_gerir_tecnico:
            QMessageBox.warning(self, "Acesso negado", "Seu perfil não pode gerenciar exames.")
            return
        codigo = self.ex_codigo.text().strip()
        nome = self.ex_nome.text().strip()
        material = self.ex_material.text().strip()
        unidade = self.ex_unidade.text().strip()
        ref = self.ex_ref.text().strip()
        if not all([codigo, nome, material, unidade, ref]):
            QMessageBox.warning(self, "Atenção", "Preencha todos os campos.")
            return
        try:
            if self._selected_exame_id is None:
                LabRepository.cadastrar_exame(codigo, nome, material, unidade, ref)
                QMessageBox.information(self, "Sucesso", "Exame cadastrado.")
            else:
                LabRepository.atualizar_exame(
                    self._selected_exame_id, codigo, nome, material, unidade, ref
                )
                QMessageBox.information(self, "Sucesso", "Exame atualizado.")
            self._limpar_form_exame()
            self._refresh_all()
        except Exception as exc:
            QMessageBox.critical(self, "Erro", f"Erro ao salvar exame.\n{exc}")

    def _excluir_exame(self):
        if self._selected_exame_id is None:
            QMessageBox.warning(self, "Atenção", "Selecione um exame na tabela.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar exclusão",
            f"Deseja excluir o exame #{self._selected_exame_id}?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            LabRepository.excluir_exame(self._selected_exame_id)
            QMessageBox.information(self, "Excluído", "Exame removido.")
            self._limpar_form_exame()
            self._refresh_all()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Não foi possível excluir",
                f"O exame pode estar em atendimentos ou tabelas de preços.\n{exc}",
            )

    # --- PÁGINA 7: USUÁRIOS ---
    def _build_usuarios_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        lbl = QLabel("Usuários da Equipe & Controle de Acesso")
        lbl.setStyleSheet("font-size: 19px; font-weight: bold; color: #F8FAFC; background: transparent;")
        layout.addWidget(lbl)

        content = QHBoxLayout()
        content.setSpacing(16)

        form_card = QFrame()
        form_card.setObjectName("Card")
        form_card.setFixedWidth(365)
        form = QVBoxLayout(form_card)
        form.setContentsMargins(18, 18, 18, 18)
        form.setSpacing(8)

        self.lbl_usr_title = QLabel("Novo Usuário")
        self.lbl_usr_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #60A5FA; background: transparent;")
        form.addWidget(self.lbl_usr_title)

        self.usr_nome = QLineEdit()
        self.usr_nome.setPlaceholderText("Nome completo")
        form.addWidget(self._make_section_label("Nome completo *"))
        form.addWidget(self.usr_nome)

        self.usr_login = QLineEdit()
        self.usr_login.setPlaceholderText("Ex.: ana.bio")
        form.addWidget(self._make_section_label("Login de acesso *"))
        form.addWidget(self.usr_login)

        self.usr_senha = QLineEdit()
        self.usr_senha.setPlaceholderText("Obrigatória ao criar; opcional ao editar")
        self.usr_senha.setEchoMode(QLineEdit.Password)
        form.addWidget(self._make_section_label("Senha"))
        form.addWidget(self.usr_senha)

        self.usr_perfil = QComboBox()
        self.usr_perfil.addItems(["BIOMEDICO", "RECEPCAO", "ADMIN"])
        form.addWidget(self._make_section_label("Perfil de permissão"))
        form.addWidget(self.usr_perfil)

        self.usr_registro = QLineEdit()
        self.usr_registro.setPlaceholderText("Ex.: CRBM 12345")
        form.addWidget(self._make_section_label("Registro profissional"))
        form.addWidget(self.usr_registro)

        form.addSpacing(8)
        btn_save = QPushButton("✓  Salvar / Atualizar Usuário")
        btn_save.setObjectName("ActionBtn")
        btn_save.setCursor(Qt.PointingHandCursor)
        btn_save.clicked.connect(self._salvar_ou_atualizar_usuario)
        form.addWidget(btn_save)

        usr_row = QHBoxLayout()
        usr_row.setSpacing(8)
        btn_del = QPushButton("Excluir Usuário")
        btn_del.setObjectName("DangerBtn")
        btn_del.setCursor(Qt.PointingHandCursor)
        btn_del.clicked.connect(self._excluir_usuario)

        btn_clr = QPushButton("Limpar Campos")
        btn_clr.setObjectName("SecondaryBtn")
        btn_clr.setCursor(Qt.PointingHandCursor)
        btn_clr.clicked.connect(self._limpar_form_usuario)

        usr_row.addWidget(btn_del, 1)
        usr_row.addWidget(btn_clr, 1)
        form.addLayout(usr_row)
        form.addStretch()

        table_card = QFrame()
        table_card.setObjectName("Card")
        t_layout = QVBoxLayout(table_card)
        t_layout.setContentsMargins(14, 14, 14, 14)

        self.tree_usuarios = QTableWidget(0, 5)
        self.tree_usuarios.setHorizontalHeaderLabels(
            ["ID", "NOME", "LOGIN", "PERFIL", "REGISTRO PROFISSIONAL"]
        )
        self.tree_usuarios.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._style_table(self.tree_usuarios)
        self.tree_usuarios.itemSelectionChanged.connect(self._on_usuario_selecionado)
        t_layout.addWidget(self.tree_usuarios)

        content.addWidget(form_card)
        content.addWidget(table_card, 1)
        layout.addLayout(content, 1)
        return page

    def _limpar_form_usuario(self):
        self._selected_usuario_id = None
        self.lbl_usr_title.setText("Novo Usuário")
        for w in (self.usr_nome, self.usr_login, self.usr_senha, self.usr_registro):
            w.clear()
        self.usr_perfil.setCurrentIndex(0)
        self.tree_usuarios.clearSelection()

    def _on_usuario_selecionado(self):
        row = self.tree_usuarios.currentRow()
        if row < 0:
            return
        self._selected_usuario_id = int(self.tree_usuarios.item(row, 0).text())
        self.lbl_usr_title.setText(f"Editando Usuário #{self._selected_usuario_id}")
        self.usr_nome.setText(self.tree_usuarios.item(row, 1).text())
        self.usr_login.setText(self.tree_usuarios.item(row, 2).text())
        self.usr_senha.clear()
        perfil = self.tree_usuarios.item(row, 3).text()
        idx = self.usr_perfil.findText(perfil)
        if idx >= 0:
            self.usr_perfil.setCurrentIndex(idx)
        reg = self.tree_usuarios.item(row, 4).text()
        self.usr_registro.setText("" if reg == "-" else reg)

    def _salvar_ou_atualizar_usuario(self):
        if not self.pode_gerir_tecnico:
            QMessageBox.warning(self, "Acesso negado", "Seu perfil não pode gerenciar usuários.")
            return
        nome = self.usr_nome.text().strip()
        login = self.usr_login.text().strip()
        senha = self.usr_senha.text()
        perfil = self.usr_perfil.currentText()
        registro = self.usr_registro.text().strip()

        if not nome or not login:
            QMessageBox.warning(self, "Atenção", "Preencha nome e login.")
            return
        if self._selected_usuario_id is None and not senha:
            QMessageBox.warning(self, "Atenção", "Informe a senha inicial do novo usuário.")
            return

        try:
            if self._selected_usuario_id is None:
                LabRepository.cadastrar_usuario(nome, login, senha, perfil, registro)
                QMessageBox.information(self, "Sucesso", "Usuário cadastrado.")
            else:
                LabRepository.atualizar_usuario(
                    self._selected_usuario_id,
                    nome,
                    login,
                    perfil,
                    registro,
                    nova_senha=senha if senha else None,
                )
                QMessageBox.information(self, "Sucesso", "Usuário atualizado.")
            self._limpar_form_usuario()
            self._refresh_all()
        except Exception as exc:
            QMessageBox.critical(self, "Erro", f"Erro ao salvar usuário.\n{exc}")

    def _excluir_usuario(self):
        if self._selected_usuario_id is None:
            QMessageBox.warning(self, "Atenção", "Selecione um usuário na tabela.")
            return
        if self._selected_usuario_id == self.usuario.get("id"):
            QMessageBox.warning(self, "Ação bloqueada", "Você não pode excluir o usuário logado.")
            return
        reply = QMessageBox.question(
            self,
            "Confirmar exclusão",
            f"Deseja excluir o usuário #{self._selected_usuario_id}?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            LabRepository.excluir_usuario(self._selected_usuario_id)
            QMessageBox.information(self, "Excluído", "Usuário removido.")
            self._limpar_form_usuario()
            self._refresh_all()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Não foi possível excluir",
                f"O usuário pode ter laudos liberados ou vínculos ativos.\n{exc}",
            )

    # --- PÁGINA 8: BIOQUÍMICA (LIS) ---
    def _build_bioquimica_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        lbl = QLabel("Interfaceamento de Bioquímica (LIS / ASTM / HL7)")
        lbl.setStyleSheet("font-size: 19px; font-weight: bold; color: #F8FAFC; background: transparent;")
        layout.addWidget(lbl)

        ctrl = QFrame()
        ctrl.setObjectName("Card")
        c_layout = QHBoxLayout(ctrl)
        c_layout.setContentsMargins(16, 12, 16, 12)
        c_layout.setSpacing(10)

        c_layout.addWidget(self._make_section_label("Porta TCP:"))
        self.entry_porta = QLineEdit("5000")
        self.entry_porta.setFixedWidth(90)
        c_layout.addWidget(self.entry_porta)

        btn_start = QPushButton("▶  Iniciar Receptor")
        btn_start.setObjectName("ActionBtn")
        btn_start.setCursor(Qt.PointingHandCursor)
        btn_start.clicked.connect(self._iniciar_receptor)
        c_layout.addWidget(btn_start)

        btn_stop = QPushButton("■  Parar")
        btn_stop.setObjectName("DangerBtn")
        btn_stop.setCursor(Qt.PointingHandCursor)
        btn_stop.clicked.connect(self._parar_receptor)
        c_layout.addWidget(btn_stop)

        c_layout.addStretch()

        btn_csv = QPushButton("📂  Importar CSV/TXT")
        btn_csv.setObjectName("SecondaryBtn")
        btn_csv.setCursor(Qt.PointingHandCursor)
        btn_csv.clicked.connect(self._importar_csv)
        c_layout.addWidget(btn_csv)

        btn_sim = QPushButton("⚡  Simular Analisador")
        btn_sim.setObjectName("SuccessBtn")
        btn_sim.setCursor(Qt.PointingHandCursor)
        btn_sim.clicked.connect(self._simular_analisador)
        c_layout.addWidget(btn_sim)

        layout.addWidget(ctrl)

        log_card = QFrame()
        log_card.setObjectName("Card")
        l_layout = QVBoxLayout(log_card)
        l_layout.setContentsMargins(16, 14, 16, 14)
        l_layout.setSpacing(8)

        lbl_console = QLabel("CONSOLE DE TELEMETRIA DO ANALISADOR")
        lbl_console.setStyleSheet("font-size: 11px; font-weight: bold; color: #94A3B8; letter-spacing: 0.5px; background: transparent;")
        l_layout.addWidget(lbl_console)

        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setPlaceholderText("Aguardando pacotes TCP ou importação de resultados...")
        l_layout.addWidget(self.txt_log)
        layout.addWidget(log_card, 1)
        return page

    def _iniciar_receptor(self):
        try:
            porta = int(self.entry_porta.text().strip())
            self.bridge.port = porta
        except ValueError:
            QMessageBox.warning(self, "Porta inválida", "Informe uma porta numérica.")
            return
        self.bridge.start_tcp_server()
        self.lbl_lis_status_pill.setText(f"● LIS TCP: Porta {porta}")
        self.lbl_lis_status_pill.setStyleSheet("""
            background-color: rgba(16, 185, 129, 0.14);
            color: #34D399;
            border: 1px solid rgba(16, 185, 129, 0.4);
            padding: 5px 10px;
            border-radius: 7px;
            font-size: 11px;
            font-weight: bold;
        """)

    def _parar_receptor(self):
        self.bridge.stop_tcp_server()
        self.lbl_lis_status_pill.setText("● LIS TCP: Standby")
        self.lbl_lis_status_pill.setStyleSheet("""
            background-color: #0F172A;
            color: #94A3B8;
            border: 1px solid #1E293B;
            padding: 5px 10px;
            border-radius: 7px;
            font-size: 11px;
            font-weight: 600;
        """)

    def _importar_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar arquivo", "", "Dados (*.csv *.txt);;Todos (*.*)"
        )
        if path:
            self.bridge.importar_arquivo_csv(path)
            self._carregar_itens_resultado()
            self._refresh_dashboard()

    def _simular_analisador(self):
        self.bridge.process_payload_line("R|1|^^^GLI^|94.0|mg/dL|N||F|||20261208")
        self._carregar_itens_resultado()
        self._refresh_dashboard()

    def _append_log_threadsafe(self, msg: str):
        self.txt_log.append(msg)

    # --- PÁGINA 9: IMPRESSÃO ---
    def _build_impressao_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        top_hdr = QHBoxLayout()
        lbl_title = QLabel("Configurações de Impressão & Etiquetas")
        lbl_title.setStyleSheet("font-size: 19px; font-weight: bold; color: #F8FAFC; background: transparent;")
        top_hdr.addWidget(lbl_title)
        top_hdr.addStretch()

        btn_atualizar_imp = QPushButton("↻  Atualizar Impressoras do Sistema")
        btn_atualizar_imp.setObjectName("SecondaryBtn")
        btn_atualizar_imp.setCursor(Qt.PointingHandCursor)
        btn_atualizar_imp.clicked.connect(self._popular_impressoras_sistema)
        top_hdr.addWidget(btn_atualizar_imp)
        layout.addLayout(top_hdr)

        panel = QFrame()
        panel.setObjectName("PrintBox")
        p_layout = QVBoxLayout(panel)
        p_layout.setContentsMargins(0, 0, 0, 16)
        p_layout.setSpacing(14)

        banner = QFrame()
        banner.setObjectName("StatusBannerOk")
        banner.setFixedHeight(44)
        b_hbox = QHBoxLayout(banner)
        b_hbox.setContentsMargins(16, 0, 16, 0)
        self.lbl_conn_status = QLabel("●  Conexão com Serviço de Impressão: Ativa")
        self.lbl_conn_status.setAlignment(Qt.AlignCenter)
        self.lbl_conn_status.setStyleSheet("font-size: 13px; font-weight: bold; color: #34D399; background: transparent;")
        b_hbox.addWidget(self.lbl_conn_status)
        p_layout.addWidget(banner)

        srv_box = QVBoxLayout()
        srv_box.setContentsMargins(20, 4, 20, 0)
        srv_box.setSpacing(8)

        srv_row = QHBoxLayout()
        srv_row.setSpacing(10)
        lbl_srv = QLabel("Servidor WS:")
        lbl_srv.setFixedWidth(85)
        lbl_srv.setStyleSheet("color: #CBD5E1; font-weight: bold; background: transparent;")
        srv_row.addWidget(lbl_srv)

        self.imp_servidor = QLineEdit("ws://127.1:8181")
        srv_row.addWidget(self.imp_servidor, 1)

        btn_reload_srv = QPushButton("↻")
        btn_reload_srv.setObjectName("SecondaryBtn")
        btn_reload_srv.setFixedSize(38, 38)
        btn_reload_srv.setCursor(Qt.PointingHandCursor)
        btn_reload_srv.clicked.connect(self._testar_conexao_impressao)
        srv_row.addWidget(btn_reload_srv)
        srv_box.addLayout(srv_row)

        alt_row = QHBoxLayout()
        alt_row.setSpacing(8)
        alt_row.addSpacing(95)
        lbl_alt = QLabel("Alternativos:")
        lbl_alt.setStyleSheet("color: #64748B; font-size: 12px; background: transparent;")
        alt_row.addWidget(lbl_alt)

        for alt_url in ["wss://localhost:8182", "ws://localhost:8181"]:
            chip = QPushButton(alt_url)
            chip.setObjectName("ChipBtn")
            chip.setCursor(Qt.PointingHandCursor)
            chip.clicked.connect(lambda _c=False, u=alt_url: self._selecionar_servidor_alt(u))
            alt_row.addWidget(chip)
        alt_row.addStretch()
        srv_box.addLayout(alt_row)
        p_layout.addLayout(srv_box)

        devices_wrap = QVBoxLayout()
        devices_wrap.setContentsMargins(20, 0, 20, 0)
        devices_wrap.setSpacing(12)

        devices_wrap.addWidget(
            self._build_printer_device_section(
                titulo="EtiquetaAmostra (Zebra / Térmica)",
                attr_combo="combo_imp_etiqueta",
                attr_qtd="txt_qtd_etiqueta",
                attr_auto="chk_auto_etiqueta",
                on_clear=self._limpar_imp_etiqueta,
            )
        )

        devices_wrap.addWidget(
            self._build_printer_device_section(
                titulo="Comprovante de Atendimento",
                attr_combo="combo_imp_comprovante",
                attr_qtd="txt_qtd_comprovante",
                attr_auto="chk_auto_comprovante",
                on_clear=self._limpar_imp_comprovante,
            )
        )
        p_layout.addLayout(devices_wrap)

        layout.addWidget(panel)
        layout.addStretch()

        footer = QHBoxLayout()
        footer.setSpacing(10)
        footer.addStretch()

        btn_fechar = QPushButton("Voltar ao Início")
        btn_fechar.setObjectName("SecondaryBtn")
        btn_fechar.setCursor(Qt.PointingHandCursor)
        btn_fechar.clicked.connect(lambda: self._switch_page("inicio"))
        footer.addWidget(btn_fechar)

        btn_salvar = QPushButton("✓  Salvar Configurações")
        btn_salvar.setObjectName("ActionBtn")
        btn_salvar.setCursor(Qt.PointingHandCursor)
        btn_salvar.clicked.connect(self._salvar_config_impressao)
        footer.addWidget(btn_salvar)

        layout.addLayout(footer)
        self._popular_impressoras_sistema()
        return page

    def _build_printer_device_section(
        self, titulo: str, attr_combo: str, attr_qtd: str, attr_auto: str, on_clear
    ) -> QFrame:
        box = QFrame()
        box.setObjectName("MiniCard")
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 14)
        v.setSpacing(12)

        hdr = QLabel(f"   🖨  {titulo}")
        hdr.setFixedHeight(36)
        hdr.setStyleSheet(
            "background-color: #131C31; color: #E2E8F0; font-weight: bold; font-size: 13px; "
            "border-bottom: 1px solid #1E293B; border-top-left-radius: 9px; border-top-right-radius: 9px;"
        )
        v.addWidget(hdr)

        row = QHBoxLayout()
        row.setContentsMargins(16, 0, 16, 0)
        row.setSpacing(12)

        combo = QComboBox()
        combo.setMinimumHeight(38)
        setattr(self, attr_combo, combo)
        row.addWidget(combo, 1)

        qtd = QLineEdit("1")
        qtd.setAlignment(Qt.AlignCenter)
        qtd.setFixedSize(52, 38)
        qtd.setToolTip("Quantidade de cópias")
        qtd.setStyleSheet("font-size: 15px; font-weight: bold;")
        setattr(self, attr_qtd, qtd)
        row.addWidget(qtd)

        btn_del = QPushButton("🗑")
        btn_del.setObjectName("DangerBtn")
        btn_del.setFixedSize(38, 38)
        btn_del.setToolTip("Limpar impressora")
        btn_del.setCursor(Qt.PointingHandCursor)
        btn_del.clicked.connect(on_clear)
        row.addWidget(btn_del)

        chk = QCheckBox("Imprimir Auto")
        chk.setChecked(True)
        setattr(self, attr_auto, chk)
        row.addWidget(chk)

        v.addLayout(row)
        return box

    def _popular_impressoras_sistema(self):
        if not hasattr(self, "combo_imp_etiqueta"):
            return
        nomes = [p.printerName() for p in QPrinterInfo.availablePrinters() if p.printerName()]
        opcoes = [""] + nomes

        atual_etq = self.combo_imp_etiqueta.currentText()
        atual_cmp = self.combo_imp_comprovante.currentText()

        self.combo_imp_etiqueta.clear()
        self.combo_imp_etiqueta.addItems(opcoes)
        if atual_etq and atual_etq not in opcoes:
            self.combo_imp_etiqueta.addItem(atual_etq)
        if atual_etq:
            self.combo_imp_etiqueta.setCurrentText(atual_etq)

        self.combo_imp_comprovante.clear()
        self.combo_imp_comprovante.addItems(opcoes)
        if atual_cmp and atual_cmp not in opcoes:
            self.combo_imp_comprovante.addItem(atual_cmp)
        if atual_cmp:
            self.combo_imp_comprovante.setCurrentText(atual_cmp)

    def _selecionar_servidor_alt(self, url: str):
        self.imp_servidor.setText(url)
        self._testar_conexao_impressao()

    def _testar_conexao_impressao(self):
        srv = self.imp_servidor.text().strip()
        if srv:
            self.lbl_conn_status.setText("●  Conexão com Serviço de Impressão: Ativa")
        else:
            self.lbl_conn_status.setText("●  Conexão: Modo Local / Padrão")

    def _limpar_imp_etiqueta(self):
        self.combo_imp_etiqueta.setCurrentIndex(0)
        self.txt_qtd_etiqueta.setText("0")
        self.chk_auto_etiqueta.setChecked(False)

    def _limpar_imp_comprovante(self):
        self.combo_imp_comprovante.setCurrentIndex(0)
        self.txt_qtd_comprovante.setText("0")
        self.chk_auto_comprovante.setChecked(False)

    def _carregar_config_impressao_ui(self):
        if not hasattr(self, "imp_servidor"):
            return
        cfg = LabRepository.obter_config_impressao()
        self.imp_servidor.setText(cfg.get("servidor") or "ws://127.1:8181")
        self._popular_impressoras_sistema()

        etq_imp = cfg.get("etiqueta_impressora") or ""
        if etq_imp and self.combo_imp_etiqueta.findText(etq_imp) < 0:
            self.combo_imp_etiqueta.addItem(etq_imp)
        self.combo_imp_etiqueta.setCurrentText(etq_imp)
        self.txt_qtd_etiqueta.setText(str(cfg.get("etiqueta_copias", 1)))
        self.chk_auto_etiqueta.setChecked(bool(cfg.get("etiqueta_auto", 1)))

        cmp_imp = cfg.get("comprovante_impressora") or ""
        if cmp_imp and self.combo_imp_comprovante.findText(cmp_imp) < 0:
            self.combo_imp_comprovante.addItem(cmp_imp)
        self.combo_imp_comprovante.setCurrentText(cmp_imp)
        self.txt_qtd_comprovante.setText(str(cfg.get("comprovante_copias", 1)))
        self.chk_auto_comprovante.setChecked(bool(cfg.get("comprovante_auto", 1)))

    def _salvar_config_impressao(self):
        try:
            qtd_etq = int(self.txt_qtd_etiqueta.text().strip() or "0")
            qtd_cmp = int(self.txt_qtd_comprovante.text().strip() or "0")
            if qtd_etq < 0 or qtd_cmp < 0:
                raise ValueError()
        except ValueError:
            QMessageBox.warning(self, "Valor inválido", "Informe quantidades inteiras válidas.")
            return

        LabRepository.salvar_config_impressao(
            {
                "servidor": self.imp_servidor.text(),
                "etiqueta_impressora": self.combo_imp_etiqueta.currentText(),
                "etiqueta_copias": qtd_etq,
                "etiqueta_auto": self.chk_auto_etiqueta.isChecked(),
                "comprovante_impressora": self.combo_imp_comprovante.currentText(),
                "comprovante_copias": qtd_cmp,
                "comprovante_auto": self.chk_auto_comprovante.isChecked(),
            }
        )
        self._testar_conexao_impressao()
        QMessageBox.information(self, "Sucesso", "Configurações de impressão salvas.")

    # --- ATUALIZAÇÃO DE TABELAS E DASHBOARD ---
    def _preencher_tabela_pacientes(self):
        self.tree_pacientes.setRowCount(0)
        termo = self.pac_busca.text().strip().lower() if hasattr(self, "pac_busca") else ""
        for p in LabRepository.listar_pacientes():
            if termo and termo not in (p.get("nome") or "").lower() and termo not in (p.get("cpf") or "").lower():
                continue
            r = self.tree_pacientes.rowCount()
            self.tree_pacientes.insertRow(r)
            vals = [
                str(p["id"]),
                p["nome"],
                p["cpf"],
                p["data_nascimento"],
                p["sexo"],
                p["telefone"] or "-",
            ]
            for c, v in enumerate(vals):
                self.tree_pacientes.setItem(r, c, QTableWidgetItem(v))

    def _status_color(self, status: str) -> QColor:
        st = (status or "").upper()
        if st in ("LIBERADO", "CONCLUIDO"):
            return QColor("#34D399")
        if st in ("CONFERENCIA", "EM_ANALISE"):
            return QColor("#FBBF24")
        return QColor("#94A3B8")

    def _refresh_dashboard(self):
        pacientes = LabRepository.listar_pacientes()
        atendimentos = LabRepository.listar_atendimentos()
        exames = LabRepository.listar_exames()
        usuarios = LabRepository.listar_usuarios() if self.pode_gerir_tecnico else []

        pendentes_cnt = 0
        conferencia_cnt = 0
        liberados_cnt = 0
        guias_com_liberado = 0
        pendencias_rows = []

        for at in atendimentos:
            itens = LabRepository.buscar_itens_atendimento(at["id"])
            tem_lib = False
            for it in itens:
                st = (it.get("status_item") or "PENDENTE").upper()
                if st == "PENDENTE":
                    pendentes_cnt += 1
                    pendencias_rows.append((f"#{at['id']}", it["nome"], it["resultado"] or "-", st))
                elif st == "CONFERENCIA":
                    conferencia_cnt += 1
                    pendencias_rows.append((f"#{at['id']}", it["nome"], it["resultado"] or "-", st))
                elif st == "LIBERADO":
                    liberados_cnt += 1
                    tem_lib = True
            if tem_lib:
                guias_com_liberado += 1

        self._kpi_cards["pacientes"].setText(str(len(pacientes)))
        self._kpi_cards["atendimentos"].setText(str(len(atendimentos)))
        self._kpi_cards["pendentes"].setText(str(pendentes_cnt))
        self._kpi_cards["conferencia"].setText(str(conferencia_cnt))
        self._kpi_cards["liberados"].setText(str(liberados_cnt))

        self._bottom_cards["exames_cat"].setText(str(len(exames)))
        self._bottom_cards["usuarios_cat"].setText(
            str(len(usuarios)) if self.pode_gerir_tecnico else "-"
        )
        self._bottom_cards["laudos_prontos"].setText(str(guias_com_liberado))

        self.dash_ultimos_table.setRowCount(0)
        for at in atendimentos[:8]:
            r = self.dash_ultimos_table.rowCount()
            self.dash_ultimos_table.insertRow(r)
            vals = [
                f"#{at['id']}",
                at["paciente_nome"],
                at["medico_solicitante"] or "-",
                at["status"],
            ]
            for c, v in enumerate(vals):
                cell = QTableWidgetItem(v)
                if c == 3:
                    cell.setForeground(self._status_color(v))
                self.dash_ultimos_table.setItem(r, c, cell)

        self.dash_pendencias_table.setRowCount(0)
        for guia, exame_nome, res_val, st_val in pendencias_rows[:10]:
            r = self.dash_pendencias_table.rowCount()
            self.dash_pendencias_table.insertRow(r)
            for c, v in enumerate([guia, exame_nome, res_val, st_val]):
                cell = QTableWidgetItem(v)
                if c == 3:
                    cell.setForeground(self._status_color(v))
                self.dash_pendencias_table.setItem(r, c, cell)

    def _refresh_all(self):
        self._preencher_tabela_pacientes()
        pacientes = LabRepository.listar_pacientes()

        pac_atual = self.combo_paciente.currentText()
        self.combo_paciente.clear()
        pac_vals = [f"{p['id']} - {p['nome']}" for p in pacientes]
        self.combo_paciente.addItems(pac_vals)
        if pac_atual in pac_vals:
            self.combo_paciente.setCurrentText(pac_atual)

        exames = LabRepository.listar_exames()
        while self.exames_layout.count():
            child = self.exames_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self._exame_checks.clear()
        for ex in exames:
            chk = QCheckBox(f"{ex['codigo']} — {ex['nome']}")
            self.exames_layout.addWidget(chk)
            self._exame_checks[ex["id"]] = chk

        if hasattr(self, "tree_exames"):
            self.tree_exames.setRowCount(0)
            for ex in exames:
                r = self.tree_exames.rowCount()
                self.tree_exames.insertRow(r)
                for c, v in enumerate(
                    [
                        str(ex["id"]),
                        ex["codigo"],
                        ex["nome"],
                        ex["material"],
                        ex["unidade_medida"],
                        ex["valor_referencia"],
                    ]
                ):
                    self.tree_exames.setItem(r, c, QTableWidgetItem(v))

        if hasattr(self, "tree_usuarios"):
            self.tree_usuarios.setRowCount(0)
            for u in LabRepository.listar_usuarios():
                r = self.tree_usuarios.rowCount()
                self.tree_usuarios.insertRow(r)
                for c, v in enumerate(
                    [
                        str(u["id"]),
                        u["nome"],
                        u["login"],
                        u["perfil"],
                        u["registro_profissional"] or "-",
                    ]
                ):
                    self.tree_usuarios.setItem(r, c, QTableWidgetItem(v))

        atendimentos = LabRepository.listar_atendimentos()
        self.tree_pedidos.setRowCount(0)
        for a in atendimentos:
            r = self.tree_pedidos.rowCount()
            self.tree_pedidos.insertRow(r)
            for c, v in enumerate(
                [
                    str(a["id"]),
                    a["paciente_nome"],
                    a["medico_solicitante"] or "-",
                    a["status"],
                    str(a["data_atendimento"]),
                ]
            ):
                cell = QTableWidgetItem(v)
                if c == 3:
                    cell.setForeground(self._status_color(v))
                self.tree_pedidos.setItem(r, c, cell)

        at_atual = self.combo_atendimento_res.currentText()
        self.combo_atendimento_res.blockSignals(True)
        self.combo_atendimento_res.clear()
        at_vals = [f"#{a['id']} - {a['paciente_nome']}" for a in atendimentos]
        self.combo_atendimento_res.addItems(at_vals)
        if at_atual in at_vals:
            self.combo_atendimento_res.setCurrentText(at_atual)
        self.combo_atendimento_res.blockSignals(False)
        self._carregar_itens_resultado()
        self._refresh_planos_module()
        self._refresh_dashboard()

    def _sair_usuario(self):
        reply = QMessageBox.question(
            self,
            "Sair",
            "Deseja encerrar a sessão e voltar para a tela de login?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.logout_solicitado = True
            self.close()

    def closeEvent(self, event):
        self.bridge.stop_tcp_server()
        super().closeEvent(event)