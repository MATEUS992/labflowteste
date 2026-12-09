import csv
import re
import socket
import threading
from database.connection import get_connection


class BiochemistryBridge:
    def __init__(self, host: str = "0.0.0.0", port: int = 5000, on_log=None):
        self.host = host
        self.port = port
        self.on_log = on_log or (lambda msg: None)
        self._running = False
        self._server_socket = None
        self._thread = None

    def start_tcp_server(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        self.on_log(f"[BIOQUÍMICA] Escutando analisadores em {self.host}:{self.port}...")

    def stop_tcp_server(self):
        self._running = False
        if self._server_socket:
            try:
                self._server_socket.close()
            except OSError:
                pass
        self.on_log("[BIOQUÍMICA] Servidor de interfaceamento parado.")

    def _listen_loop(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            self._server_socket = server
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.settimeout(1.0)
            try:
                server.bind((self.host, self.port))
                server.listen(5)
            except OSError as exc:
                self.on_log(f"[ERRO BIOQUÍMICA] Falha ao abrir porta {self.port}: {exc}")
                self._running = False
                return

            while self._running:
                try:
                    conn, addr = server.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break

                threading.Thread(
                    target=self._handle_client, args=(conn, addr), daemon=True
                ).start()

    def _handle_client(self, conn: socket.socket, addr):
        self.on_log(f"[BIOQUÍMICA] Conexão recebida de {addr[0]}:{addr[1]}")
        buffer = ""
        with conn:
            while self._running:
                data = conn.recv(4096)
                if not data:
                    break
                buffer += data.decode("utf-8", errors="ignore")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if line:
                        self.process_payload_line(line)

    def process_payload_line(self, payload: str):
        payload = payload.strip()
        if not payload:
            return

        if "," in payload and not payload.startswith(("H|", "P|", "O|", "R|", "L|")):
            parts = [p.strip() for p in payload.split(",")]
            if len(parts) >= 3:
                try:
                    atendimento_id = int(re.sub(r"\D", "", parts[0]))
                    codigo_exame = parts[1].upper()
                    resultado = parts[2]
                    self._gravar_resultado_exame(atendimento_id, codigo_exame, resultado)
                    return
                except ValueError:
                    self.on_log(f"[AVISO] Linha inválida ignorada: {payload}")
                    return

        if payload.startswith("R|"):
            fields = payload.split("|")
            codigo_match = re.search(r"\^([A-Z0-9_-]+)\^", payload.upper())
            if codigo_match and len(fields) > 3:
                codigo_exame = codigo_match.group(1)
                resultado = fields[3].strip()
                atendimento_id = self._localizar_atendimento_pendente(codigo_exame)
                if atendimento_id:
                    self._gravar_resultado_exame(atendimento_id, codigo_exame, resultado)
                else:
                    self.on_log(
                        f"[AVISO] Nenhum atendimento pendente encontrado para exame {codigo_exame} (valor {resultado})."
                    )

    def importar_arquivo_csv(self, caminho_arquivo: str) -> int:
        importados = 0
        with open(caminho_arquivo, mode="r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            for row in reader:
                if not row or len(row) < 3:
                    continue
                if row[0].strip().lower() in ("atendimento_id", "pedido", "amostra", "id"):
                    continue
                try:
                    atendimento_id = int(re.sub(r"\D", "", row[0]))
                    codigo_exame = row[1].strip().upper()
                    resultado = row[2].strip()
                    if self._gravar_resultado_exame(atendimento_id, codigo_exame, resultado):
                        importados += 1
                except ValueError:
                    continue
        self.on_log(f"[BIOQUÍMICA] Importação concluída: {importados} resultado(s) gravado(s).")
        return importados

    def _localizar_atendimento_pendente(self, codigo_exame: str):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT a.id
            FROM atendimento_itens ai
            JOIN atendimentos a ON a.id = ai.atendimento_id
            JOIN exames e ON e.id = ai.exame_id
            WHERE UPPER(e.codigo) = ? AND ai.status_item = 'PENDENTE'
            ORDER BY a.id DESC
            LIMIT 1
            """,
            (codigo_exame.upper(),),
        )
        row = cursor.fetchone()
        conn.close()
        return row["id"] if row else None

    def _gravar_resultado_exame(self, atendimento_id: int, codigo_exame: str, resultado: str) -> bool:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT ai.id, e.nome, e.unidade_medida
            FROM atendimento_itens ai
            JOIN exames e ON e.id = ai.exame_id
            WHERE ai.atendimento_id = ? AND UPPER(e.codigo) = ?
            """,
            (atendimento_id, codigo_exame.upper()),
        )
        item = cursor.fetchone()
        if not item:
            conn.close()
            self.on_log(
                f"[AVISO] Exame '{codigo_exame}' não encontrado no Atendimento #{atendimento_id}."
            )
            return False

        cursor.execute(
            """
            UPDATE atendimento_itens
            SET resultado = ?, status_item = 'CONFERENCIA'
            WHERE id = ?
            """,
            (resultado, item["id"]),
        )
        conn.commit()
        conn.close()
        self.on_log(
            f"[OK] Atendimento #{atendimento_id} | {item['nome']} ({codigo_exame}): {resultado} {item['unidade_medida']} -> Em conferência."
        )
        return True