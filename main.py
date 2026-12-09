import sys
from PySide6.QtWidgets import QApplication
from database.connection import init_database
from ui.login_view import LoginWindow
from ui.main_window import MainWindow


def main():
    init_database()
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")

    while True:
        sessao = {"usuario": None}

        def ao_logar(usuario):
            sessao["usuario"] = usuario

        login_win = LoginWindow(on_login_success=ao_logar)
        login_win.show()
        app.exec()

        if not sessao["usuario"]:
            break

        main_win = MainWindow(sessao["usuario"])
        main_win.show()
        app.exec()

        if not main_win.logout_solicitado:
            break


if __name__ == "__main__":
    main()