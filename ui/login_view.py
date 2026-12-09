import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from models.lab_models import LabRepository


class LoginWindow(QWidget):
    def __init__(self, on_login_success):
        super().__init__()
        self.on_login_success = on_login_success
        self.usuario_autenticado = None

        self.setWindowTitle("LabFlow — Acesso ao Sistema")
        self.resize(880, 540)
        self.setMinimumSize(820, 500)
        self._apply_styles()
        self._build_ui()

    def _apply_styles(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #070B14;
                color: #F1F5F9;
                font-family: 'Segoe UI', 'Inter', Arial, sans-serif;
                font-size: 13px;
            }

            /* Painel Esquerdo (Marca) */
            QFrame#BrandPanel {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #0B1222,
                    stop: 1 #0F172A
                );
                border-right: 1px solid #1E293B;
            }
            QLabel#BadgeTag {
                background-color: rgba(37, 99, 235, 0.16);
                color: #60A5FA;
                border: 1px solid rgba(59, 130, 246, 0.35);
                border-radius: 6px;
                padding: 4px 10px;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 0.8px;
            }
            QFrame#FeatureItem {
                background-color: rgba(15, 23, 42, 0.65);
                border: 1px solid #1E293B;
                border-radius: 8px;
            }
            QFrame#StatusBox {
                background-color: #090E1A;
                border: 1px solid #1E293B;
                border-radius: 8px;
            }

            /* Card de Login */
            QFrame#LoginCard {
                background-color: #0F172A;
                border: 1px solid #1E293B;
                border-radius: 14px;
            }
            QLabel#FieldLabel {
                color: #CBD5E1;
                font-size: 12px;
                font-weight: 600;
            }

            /* Campos de Texto */
            QLineEdit {
                background-color: #090E1A;
                border: 1px solid #273549;
                border-radius: 8px;
                padding: 11px 14px;
                color: #F8FAFC;
                font-size: 13px;
                selection-background-color: #2563EB;
            }
            QLineEdit:hover {
                border: 1px solid #3B4E6B;
            }
            QLineEdit:focus {
                border: 1px solid #3B82F6;
                background-color: #0B1120;
            }
            QLineEdit[error="true"] {
                border: 1px solid #EF4444;
                background-color: #181018;
            }

            /* Botão Mostrar/Ocultar Senha */
            QPushButton#TogglePwdBtn {
                background-color: transparent;
                border: none;
                color: #64748B;
                font-size: 11px;
                font-weight: 600;
                padding: 4px 8px;
            }
            QPushButton#TogglePwdBtn:hover {
                color: #93C5FD;
            }

            /* Banner de Erro Inline */
            QFrame#ErrorBanner {
                background-color: rgba(239, 68, 68, 0.12);
                border: 1px solid rgba(239, 68, 68, 0.4);
                border-radius: 8px;
            }

            /* Botão Principal */
            QPushButton#PrimaryBtn {
                background-color: #2563EB;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 12px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton#PrimaryBtn:hover {
                background-color: #1D4ED8;
            }
            QPushButton#PrimaryBtn:pressed {
                background-color: #1E40AF;
            }
        """)

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ================= PAINEL ESQUERDO =================
        brand = QFrame()
        brand.setObjectName("BrandPanel")
        brand.setFixedWidth(330)
        brand_layout = QVBoxLayout(brand)
        brand_layout.setContentsMargins(32, 36, 32, 28)
        brand_layout.setSpacing(12)

        lbl_badge = QLabel("SISTEMA LABORATORIAL • LIS")
        lbl_badge.setObjectName("BadgeTag")
        lbl_badge.setFixedWidth(185)
        lbl_badge.setAlignment(Qt.AlignCenter)
        brand_layout.addWidget(lbl_badge)

        brand_layout.addSpacing(4)

        # Logo + Título
        logo_row = QHBoxLayout()
        logo_row.setSpacing(10)
        lbl_icon = QLabel("⚕")
        lbl_icon.setFixedSize(36, 36)
        lbl_icon.setAlignment(Qt.AlignCenter)
        lbl_icon.setStyleSheet("""
            background-color: #2563EB;
            color: #FFFFFF;
            font-size: 18px;
            font-weight: bold;
            border-radius: 9px;
        """)
        lbl_logo = QLabel("LabFlow")
        lbl_logo.setStyleSheet("font-size: 26px; font-weight: bold; color: #F8FAFC; background: transparent;")
        logo_row.addWidget(lbl_icon)
        logo_row.addWidget(lbl_logo)
        logo_row.addStretch()
        brand_layout.addLayout(logo_row)

        lbl_desc = QLabel(
            "Plataforma integrada para gestão de exames,\n"
            "interfaceamento automatizado e emissão de laudos."
        )
        lbl_desc.setStyleSheet("color: #94A3B8; font-size: 12px; line-height: 1.4; background: transparent;")
        brand_layout.addWidget(lbl_desc)

        brand_layout.addSpacing(14)

        features = [
            ("Pacientes & OS", "Cadastro ágil e rastreio de amostras"),
            ("Interfaceamento", "Receptor TCP / CSV para bioquímica"),
            ("Laudos em PDF", "Assinatura digital e impressão de etiquetas"),
            ("Controle de Acesso", "Perfis Admin, Biomédico e Recepção"),
        ]

        for titulo, subtitulo in features:
            feat_box = QFrame()
            feat_box.setObjectName("FeatureItem")
            feat_layout = QVBoxLayout(feat_box)
            feat_layout.setContentsMargins(12, 9, 12, 9)
            feat_layout.setSpacing(2)

            lbl_t = QLabel(f"▸  {titulo}")
            lbl_t.setStyleSheet("color: #E2E8F0; font-size: 12px; font-weight: 600; background: transparent;")
            lbl_s = QLabel(f"    {subtitulo}")
            lbl_s.setStyleSheet("color: #64748B; font-size: 11px; background: transparent;")

            feat_layout.addWidget(lbl_t)
            feat_layout.addWidget(lbl_s)
            brand_layout.addWidget(feat_box)

        brand_layout.addStretch()

        # Rodapé de status do sistema
        status_box = QFrame()
        status_box.setObjectName("StatusBox")
        status_layout = QHBoxLayout(status_box)
        status_layout.setContentsMargins(12, 8, 12, 8)
        lbl_dot = QLabel("●")
        lbl_dot.setStyleSheet("color: #22C55E; font-size: 10px; background: transparent;")
        lbl_unit = QLabel("Unidade Matriz • SQLite Local Ativo")
        lbl_unit.setStyleSheet("color: #94A3B8; font-size: 11px; background: transparent;")
        status_layout.addWidget(lbl_dot)
        status_layout.addWidget(lbl_unit)
        status_layout.addStretch()
        brand_layout.addWidget(status_box)

        # ================= PAINEL DIREITO (LOGIN) =================
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(52, 40, 52, 40)
        right_layout.setAlignment(Qt.AlignCenter)

        card = QFrame()
        card.setObjectName("LoginCard")
        card.setMaximumWidth(420)

        # Sombra suave no card
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(36)
        shadow.setXOffset(0)
        shadow.setYOffset(12)
        shadow.setColor(QColor(0, 0, 0, 140))
        card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(34, 34, 34, 30)
        card_layout.setSpacing(10)

        lbl_title = QLabel("Bem-vindo de volta")
        lbl_title.setStyleSheet("font-size: 22px; font-weight: bold; color: #F8FAFC; background: transparent;")
        card_layout.addWidget(lbl_title)

        lbl_sub = QLabel("Insira suas credenciais para iniciar a sessão.")
        lbl_sub.setStyleSheet("color: #94A3B8; font-size: 12px; background: transparent;")
        card_layout.addWidget(lbl_sub)

        card_layout.addSpacing(10)

        # Campo Usuário
        lbl_user = QLabel("Usuário")
        lbl_user.setObjectName("FieldLabel")
        lbl_user.setStyleSheet("background: transparent;")
        card_layout.addWidget(lbl_user)

        self.input_login = QLineEdit()
        self.input_login.setPlaceholderText("Digite seu usuário (ex.: admin)")
        self.input_login.setText("admin")
        self.input_login.textChanged.connect(self._limpar_erro)
        card_layout.addWidget(self.input_login)

        card_layout.addSpacing(4)

        # Campo Senha com botão Mostrar/Ocultar embutido
        lbl_pass = QLabel("Senha")
        lbl_pass.setObjectName("FieldLabel")
        lbl_pass.setStyleSheet("background: transparent;")
        card_layout.addWidget(lbl_pass)

        self.input_senha = QLineEdit()
        self.input_senha.setPlaceholderText("••••••••")
        self.input_senha.setEchoMode(QLineEdit.Password)
        self.input_senha.setTextMargins(0, 0, 62, 0)
        self.input_senha.textChanged.connect(self._limpar_erro)

        pwd_btn_layout = QHBoxLayout(self.input_senha)
        pwd_btn_layout.setContentsMargins(0, 0, 6, 0)
        pwd_btn_layout.addStretch()

        self.btn_toggle_pwd = QPushButton("Mostrar")
        self.btn_toggle_pwd.setObjectName("TogglePwdBtn")
        self.btn_toggle_pwd.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_pwd.setFocusPolicy(Qt.NoFocus)
        self.btn_toggle_pwd.clicked.connect(self._alternar_visibilidade_senha)
        pwd_btn_layout.addWidget(self.btn_toggle_pwd)

        card_layout.addWidget(self.input_senha)

        # Navegação via teclado (Enter no usuário foca a senha; Enter na senha entra)
        self.input_login.returnPressed.connect(self.input_senha.setFocus)
        self.input_senha.returnPressed.connect(self._entrar)

        card_layout.addSpacing(4)

        # Banner de Erro Inline (substitui o popup QMessageBox)
        self.error_banner = QFrame()
        self.error_banner.setObjectName("ErrorBanner")
        self.error_banner.setVisible(False)
        err_layout = QHBoxLayout(self.error_banner)
        err_layout.setContentsMargins(12, 8, 12, 8)
        self.lbl_erro = QLabel("")
        self.lbl_erro.setStyleSheet("color: #FCA5A5; font-size: 12px; background: transparent;")
        err_layout.addWidget(self.lbl_erro)
        card_layout.addWidget(self.error_banner)

        card_layout.addSpacing(6)

        btn_entrar = QPushButton("Acessar Sistema  →")
        btn_entrar.setObjectName("PrimaryBtn")
        btn_entrar.setCursor(Qt.PointingHandCursor)
        btn_entrar.clicked.connect(self._entrar)
        card_layout.addWidget(btn_entrar)

        card_layout.addSpacing(12)

        lbl_hint = QLabel("Acesso padrão inicial: admin / admin123")
        lbl_hint.setAlignment(Qt.AlignCenter)
        lbl_hint.setStyleSheet("color: #475569; font-size: 11px; background: transparent;")
        card_layout.addWidget(lbl_hint)

        right_layout.addWidget(card)
        root.addWidget(brand)
        root.addWidget(right, 1)

        self.input_senha.setFocus()

    def _alternar_visibilidade_senha(self):
        if self.input_senha.echoMode() == QLineEdit.Password:
            self.input_senha.setEchoMode(QLineEdit.Normal)
            self.btn_toggle_pwd.setText("Ocultar")
        else:
            self.input_senha.setEchoMode(QLineEdit.Password)
            self.btn_toggle_pwd.setText("Mostrar")

    def _set_input_error(self, has_error: bool):
        for field in (self.input_login, self.input_senha):
            field.setProperty("error", has_error)
            field.style().unpolish(field)
            field.style().polish(field)

    def _mostrar_erro(self, mensagem: str):
        self.lbl_erro.setText(f"⚠  {mensagem}")
        self.error_banner.setVisible(True)
        self._set_input_error(True)

    def _limpar_erro(self):
        if self.error_banner.isVisible():
            self.error_banner.setVisible(False)
            self._set_input_error(False)

    def _entrar(self):
        login = self.input_login.text().strip().lower()
        senha = self.input_senha.text()

        if not login or not senha:
            self._mostrar_erro("Preencha o usuário e a senha para continuar.")
            return

        usuario = LabRepository.autenticar(login, senha)
        if not usuario:
            self._mostrar_erro("Usuário ou senha inválidos. Tente novamente.")
            self.input_senha.clear()
            self.input_senha.setFocus()
            return

        self._limpar_erro()
        self.usuario_autenticado = usuario
        self.on_login_success(usuario)
        self.close()