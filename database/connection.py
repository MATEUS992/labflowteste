import hashlib
import os
import sqlite3
import sys


def _get_base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


DB_PATH = os.path.join(_get_base_dir(), "labflow.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        login TEXT UNIQUE NOT NULL,
        senha_hash TEXT NOT NULL,
        perfil TEXT NOT NULL CHECK(perfil IN ('ADMIN', 'BIOMEDICO', 'RECEPCAO')),
        registro_profissional TEXT
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pacientes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        cpf TEXT UNIQUE NOT NULL,
        data_nascimento TEXT NOT NULL,
        sexo TEXT NOT NULL CHECK(sexo IN ('M', 'F')),
        telefone TEXT,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exames (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo TEXT UNIQUE NOT NULL,
        nome TEXT NOT NULL,
        material TEXT NOT NULL,
        unidade_medida TEXT NOT NULL,
        valor_referencia TEXT NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS atendimentos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        paciente_id INTEGER NOT NULL,
        medico_solicitante TEXT,
        status TEXT NOT NULL DEFAULT 'AGUARDANDO_COLETA',
        data_atendimento TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (paciente_id) REFERENCES pacientes(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS atendimento_itens (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        atendimento_id INTEGER NOT NULL,
        exame_id INTEGER NOT NULL,
        resultado TEXT,
        observacao TEXT,
        status_item TEXT NOT NULL DEFAULT 'PENDENTE',
        liberado_por_id INTEGER,
        FOREIGN KEY (atendimento_id) REFERENCES atendimentos(id),
        FOREIGN KEY (exame_id) REFERENCES exames(id),
        FOREIGN KEY (liberado_por_id) REFERENCES usuarios(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tipos_planos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo TEXT UNIQUE NOT NULL,
        nome TEXT UNIQUE NOT NULL,
        descricao TEXT,
        ativo INTEGER NOT NULL DEFAULT 1
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS planos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipo_plano_id INTEGER NOT NULL,
        razao_social TEXT NOT NULL,
        nome_fantasia TEXT NOT NULL,
        cnpj TEXT UNIQUE NOT NULL,
        inscricao_estadual TEXT,
        inscricao_municipal TEXT,
        registro_ans TEXT,
        email TEXT,
        telefone TEXT,
        cep TEXT,
        logradouro TEXT,
        numero TEXT,
        complemento TEXT,
        bairro TEXT,
        cidade TEXT,
        uf TEXT,
        responsavel_contato TEXT,
        observacoes TEXT,
        ativo INTEGER NOT NULL DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (tipo_plano_id) REFERENCES tipos_planos(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tabela_precos_plano (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plano_id INTEGER NOT NULL,
        exame_id INTEGER NOT NULL,
        codigo_tabela TEXT,
        preco REAL NOT NULL,
        vigencia_inicio TEXT,
        observacao TEXT,
        UNIQUE(plano_id, exame_id),
        FOREIGN KEY (plano_id) REFERENCES planos(id),
        FOREIGN KEY (exame_id) REFERENCES exames(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuario_tipos_planos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER NOT NULL,
        tipo_plano_id INTEGER NOT NULL,
        UNIQUE(usuario_id, tipo_plano_id),
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
        FOREIGN KEY (tipo_plano_id) REFERENCES tipos_planos(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS config_impressao (
        id INTEGER PRIMARY KEY CHECK(id = 1),
        servidor TEXT NOT NULL DEFAULT 'ws://127.1:8181',
        etiqueta_impressora TEXT DEFAULT '',
        etiqueta_copias INTEGER NOT NULL DEFAULT 1,
        etiqueta_auto INTEGER NOT NULL DEFAULT 1,
        comprovante_impressora TEXT DEFAULT '',
        comprovante_copias INTEGER NOT NULL DEFAULT 1,
        comprovante_auto INTEGER NOT NULL DEFAULT 1
    );
    """)

    cursor.execute("SELECT COUNT(*) FROM config_impressao WHERE id = 1")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
        INSERT INTO config_impressao (
            id, servidor, etiqueta_impressora, etiqueta_copias, etiqueta_auto,
            comprovante_impressora, comprovante_copias, comprovante_auto
        ) VALUES (1, 'ws://127.1:8181', '', 1, 1, '', 1, 1)
        """)

    cursor.execute("SELECT COUNT(*) FROM usuarios")
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            """
            INSERT INTO usuarios (nome, login, senha_hash, perfil, registro_profissional)
            VALUES (?, ?, ?, ?, ?)
            """,
            ("Dr. Administrador", "admin", hash_password("admin123"), "ADMIN", "CRBM 00001"),
        )

    cursor.execute("SELECT COUNT(*) FROM exames")
    if cursor.fetchone()[0] == 0:
        exames_iniciais = [
            ("GLI", "Glicose em Jejum", "Soro", "mg/dL", "70 a 99 mg/dL"),
            ("COL", "Colesterol Total", "Soro", "mg/dL", "Desejável: menor que 190 mg/dL"),
            ("TSH", "TSH Ultra-Sensível", "Soro", "uUI/mL", "0,40 a 4,50 uUI/mL"),
            ("HEM", "Hemoglobina", "Sangue Total", "g/dL", "Homens: 13,5-17,5 | Mulheres: 12,0-15,5"),
            ("CRE", "Creatinina", "Soro", "mg/dL", "0,70 a 1,30 mg/dL"),
        ]
        cursor.executemany(
            """
            INSERT INTO exames (codigo, nome, material, unidade_medida, valor_referencia)
            VALUES (?, ?, ?, ?, ?)
            """,
            exames_iniciais,
        )

    cursor.execute("SELECT COUNT(*) FROM tipos_planos")
    if cursor.fetchone()[0] == 0:
        tipos_iniciais = [
            ("PART", "Particular", "Atendimento direto ao paciente particular", 1),
            ("CONV", "Convênio / Saúde", "Operadoras de planos de saúde", 1),
            ("EMP", "Empresa / Ocupacional", "Exames admissionais, periódicos e corporativos", 1),
        ]
        cursor.executemany(
            """
            INSERT INTO tipos_planos (codigo, nome, descricao, ativo)
            VALUES (?, ?, ?, ?)
            """,
            tipos_iniciais,
        )

    conn.commit()
    conn.close()