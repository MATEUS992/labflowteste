from database.connection import get_connection, hash_password


class LabRepository:
    @staticmethod
    def autenticar(login: str, senha: str):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM usuarios WHERE login = ? AND senha_hash = ?",
            (login.strip().lower(), hash_password(senha)),
        )
        user = cursor.fetchone()
        conn.close()
        return dict(user) if user else None

    @staticmethod
    def listar_usuarios():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, nome, login, perfil, registro_profissional
            FROM usuarios
            ORDER BY id DESC
            """
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def cadastrar_usuario(
        nome: str, login: str, senha: str, perfil: str, registro_profissional: str = ""
    ):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO usuarios (nome, login, senha_hash, perfil, registro_profissional)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                nome.strip(),
                login.strip().lower(),
                hash_password(senha),
                perfil.strip().upper(),
                registro_profissional.strip(),
            ),
        )
        conn.commit()
        usuario_id = cursor.lastrowid
        conn.close()
        return usuario_id

    @staticmethod
    def atualizar_usuario(
        usuario_id: int,
        nome: str,
        login: str,
        perfil: str,
        registro_profissional: str = "",
        nova_senha: str | None = None,
    ):
        conn = get_connection()
        cursor = conn.cursor()
        if nova_senha:
            cursor.execute(
                """
                UPDATE usuarios
                SET nome = ?, login = ?, senha_hash = ?, perfil = ?, registro_profissional = ?
                WHERE id = ?
                """,
                (
                    nome.strip(),
                    login.strip().lower(),
                    hash_password(nova_senha),
                    perfil.strip().upper(),
                    registro_profissional.strip(),
                    int(usuario_id),
                ),
            )
        else:
            cursor.execute(
                """
                UPDATE usuarios
                SET nome = ?, login = ?, perfil = ?, registro_profissional = ?
                WHERE id = ?
                """,
                (
                    nome.strip(),
                    login.strip().lower(),
                    perfil.strip().upper(),
                    registro_profissional.strip(),
                    int(usuario_id),
                ),
            )
        conn.commit()
        conn.close()

    @staticmethod
    def excluir_usuario(usuario_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM usuario_tipos_planos WHERE usuario_id = ?", (int(usuario_id),))
        cursor.execute("DELETE FROM usuarios WHERE id = ?", (int(usuario_id),))
        conn.commit()
        conn.close()

    @staticmethod
    def cadastrar_paciente(nome: str, cpf: str, data_nasc: str, sexo: str, telefone: str):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO pacientes (nome, cpf, data_nascimento, sexo, telefone)
            VALUES (?, ?, ?, ?, ?)
            """,
            (nome.strip(), cpf.strip(), data_nasc.strip(), sexo, telefone.strip()),
        )
        conn.commit()
        paciente_id = cursor.lastrowid
        conn.close()
        return paciente_id

    @staticmethod
    def atualizar_paciente(
        paciente_id: int, nome: str, cpf: str, data_nasc: str, sexo: str, telefone: str
    ):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE pacientes
            SET nome = ?, cpf = ?, data_nascimento = ?, sexo = ?, telefone = ?
            WHERE id = ?
            """,
            (nome.strip(), cpf.strip(), data_nasc.strip(), sexo, telefone.strip(), int(paciente_id)),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def excluir_paciente(paciente_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM pacientes WHERE id = ?", (int(paciente_id),))
        conn.commit()
        conn.close()

    @staticmethod
    def listar_pacientes():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pacientes ORDER BY id DESC")
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def cadastrar_exame(
        codigo: str,
        nome: str,
        material: str,
        unidade_medida: str,
        valor_referencia: str,
    ):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO exames (codigo, nome, material, unidade_medida, valor_referencia)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                codigo.strip().upper(),
                nome.strip(),
                material.strip(),
                unidade_medida.strip(),
                valor_referencia.strip(),
            ),
        )
        conn.commit()
        exame_id = cursor.lastrowid
        conn.close()
        return exame_id

    @staticmethod
    def atualizar_exame(
        exame_id: int,
        codigo: str,
        nome: str,
        material: str,
        unidade_medida: str,
        valor_referencia: str,
    ):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE exames
            SET codigo = ?, nome = ?, material = ?, unidade_medida = ?, valor_referencia = ?
            WHERE id = ?
            """,
            (
                codigo.strip().upper(),
                nome.strip(),
                material.strip(),
                unidade_medida.strip(),
                valor_referencia.strip(),
                int(exame_id),
            ),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def excluir_exame(exame_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM exames WHERE id = ?", (int(exame_id),))
        conn.commit()
        conn.close()

    @staticmethod
    def listar_exames():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM exames ORDER BY nome ASC")
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def criar_atendimento(paciente_id: int, medico: str, exames_ids: list[int]):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO atendimentos (paciente_id, medico_solicitante, status)
            VALUES (?, ?, 'EM_ANALISE')
            """,
            (paciente_id, medico.strip()),
        )
        atendimento_id = cursor.lastrowid

        for exame_id in exames_ids:
            cursor.execute(
                """
                INSERT INTO atendimento_itens (atendimento_id, exame_id, status_item)
                VALUES (?, ?, 'PENDENTE')
                """,
                (atendimento_id, exame_id),
            )

        conn.commit()
        conn.close()
        return atendimento_id

    @staticmethod
    def atualizar_atendimento(
        atendimento_id: int, paciente_id: int, medico: str, status: str
    ):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE atendimentos
            SET paciente_id = ?, medico_solicitante = ?, status = ?
            WHERE id = ?
            """,
            (int(paciente_id), medico.strip(), status.strip().upper(), int(atendimento_id)),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def excluir_atendimento(atendimento_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM atendimento_itens WHERE atendimento_id = ?", (int(atendimento_id),))
        cursor.execute("DELETE FROM atendimentos WHERE id = ?", (int(atendimento_id),))
        conn.commit()
        conn.close()

    @staticmethod
    def listar_atendimentos():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT a.id, p.nome AS paciente_nome, p.cpf, a.medico_solicitante,
                   a.status, a.data_atendimento
            FROM atendimentos a
            JOIN pacientes p ON p.id = a.paciente_id
            ORDER BY a.id DESC
            """
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def buscar_itens_atendimento(atendimento_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT ai.id AS item_id, e.codigo, e.nome, e.material,
                   e.unidade_medida, e.valor_referencia, ai.resultado, ai.status_item
            FROM atendimento_itens ai
            JOIN exames e ON e.id = ai.exame_id
            WHERE ai.atendimento_id = ?
            """,
            (atendimento_id,),
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def salvar_resultado(item_id: int, resultado: str, usuario_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE atendimento_itens
            SET resultado = ?, status_item = 'LIBERADO', liberado_por_id = ?
            WHERE id = ?
            """,
            (resultado.strip(), usuario_id, item_id),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def limpar_resultado_item(item_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE atendimento_itens
            SET resultado = NULL, status_item = 'PENDENTE', liberado_por_id = NULL
            WHERE id = ?
            """,
            (int(item_id),),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def excluir_item_atendimento(item_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM atendimento_itens WHERE id = ?", (int(item_id),))
        conn.commit()
        conn.close()

    @staticmethod
    def buscar_dados_laudo(atendimento_id: int):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT a.id AS atendimento_id, a.medico_solicitante, a.status, a.data_atendimento,
                   p.nome AS paciente_nome, p.cpf, p.data_nascimento, p.sexo, p.telefone
            FROM atendimentos a
            JOIN pacientes p ON p.id = a.paciente_id
            WHERE a.id = ?
            """,
            (atendimento_id,),
        )
        atendimento = cursor.fetchone()
        if not atendimento:
            conn.close()
            return None, [], None

        cursor.execute(
            """
            SELECT e.codigo, e.nome, e.material, e.unidade_medida, e.valor_referencia,
                   ai.resultado, ai.observacao, ai.status_item,
                   u.nome AS liberado_por, u.registro_profissional
            FROM atendimento_itens ai
            JOIN exames e ON e.id = ai.exame_id
            LEFT JOIN usuarios u ON u.id = ai.liberado_por_id
            WHERE ai.atendimento_id = ?
            ORDER BY e.nome ASC
            """,
            (atendimento_id,),
        )
        itens = [dict(row) for row in cursor.fetchall()]

        responsavel = None
        for item in itens:
            if item.get("liberado_por"):
                responsavel = {
                    "nome": item["liberado_por"],
                    "registro": item["registro_profissional"] or "",
                }
                break

        conn.close()
        return dict(atendimento), itens, responsavel

    # --- TIPOS DE PLANOS ---
    @staticmethod
    def cadastrar_tipo_plano(codigo: str, nome: str, descricao: str = "", ativo: int = 1):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO tipos_planos (codigo, nome, descricao, ativo)
            VALUES (?, ?, ?, ?)
            """,
            (codigo.strip().upper(), nome.strip(), descricao.strip(), 1 if ativo else 0),
        )
        conn.commit()
        tipo_id = cursor.lastrowid
        conn.close()
        return tipo_id

    @staticmethod
    def atualizar_tipo_plano(
        tipo_id: int, codigo: str, nome: str, descricao: str = "", ativo: int = 1
    ):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE tipos_planos
            SET codigo = ?, nome = ?, descricao = ?, ativo = ?
            WHERE id = ?
            """,
            (
                codigo.strip().upper(),
                nome.strip(),
                descricao.strip(),
                1 if ativo else 0,
                int(tipo_id),
            ),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def excluir_tipo_plano(tipo_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM usuario_tipos_planos WHERE tipo_plano_id = ?", (int(tipo_id),))
        cursor.execute("DELETE FROM tipos_planos WHERE id = ?", (int(tipo_id),))
        conn.commit()
        conn.close()

    @staticmethod
    def listar_tipos_planos(apenas_ativos: bool = False):
        conn = get_connection()
        cursor = conn.cursor()
        if apenas_ativos:
            cursor.execute("SELECT * FROM tipos_planos WHERE ativo = 1 ORDER BY nome ASC")
        else:
            cursor.execute("SELECT * FROM tipos_planos ORDER BY id DESC")
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows

    # --- PLANOS (DADOS EMPRESARIAIS) ---
    @staticmethod
    def cadastrar_plano(dados: dict):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO planos (
                tipo_plano_id, razao_social, nome_fantasia, cnpj,
                inscricao_estadual, inscricao_municipal, registro_ans,
                email, telefone, cep, logradouro, numero, complemento,
                bairro, cidade, uf, responsavel_contato, observacoes, ativo
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(dados["tipo_plano_id"]),
                dados["razao_social"].strip(),
                dados["nome_fantasia"].strip(),
                dados["cnpj"].strip(),
                dados.get("inscricao_estadual", "").strip(),
                dados.get("inscricao_municipal", "").strip(),
                dados.get("registro_ans", "").strip(),
                dados.get("email", "").strip(),
                dados.get("telefone", "").strip(),
                dados.get("cep", "").strip(),
                dados.get("logradouro", "").strip(),
                dados.get("numero", "").strip(),
                dados.get("complemento", "").strip(),
                dados.get("bairro", "").strip(),
                dados.get("cidade", "").strip(),
                dados.get("uf", "").strip().upper(),
                dados.get("responsavel_contato", "").strip(),
                dados.get("observacoes", "").strip(),
                1 if dados.get("ativo", True) else 0,
            ),
        )
        conn.commit()
        plano_id = cursor.lastrowid
        conn.close()
        return plano_id

    @staticmethod
    def atualizar_plano(plano_id: int, dados: dict):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE planos
            SET tipo_plano_id = ?, razao_social = ?, nome_fantasia = ?, cnpj = ?,
                inscricao_estadual = ?, inscricao_municipal = ?, registro_ans = ?,
                email = ?, telefone = ?, cep = ?, logradouro = ?, numero = ?,
                complemento = ?, bairro = ?, cidade = ?, uf = ?,
                responsavel_contato = ?, observacoes = ?, ativo = ?
            WHERE id = ?
            """,
            (
                int(dados["tipo_plano_id"]),
                dados["razao_social"].strip(),
                dados["nome_fantasia"].strip(),
                dados["cnpj"].strip(),
                dados.get("inscricao_estadual", "").strip(),
                dados.get("inscricao_municipal", "").strip(),
                dados.get("registro_ans", "").strip(),
                dados.get("email", "").strip(),
                dados.get("telefone", "").strip(),
                dados.get("cep", "").strip(),
                dados.get("logradouro", "").strip(),
                dados.get("numero", "").strip(),
                dados.get("complemento", "").strip(),
                dados.get("bairro", "").strip(),
                dados.get("cidade", "").strip(),
                dados.get("uf", "").strip().upper(),
                dados.get("responsavel_contato", "").strip(),
                dados.get("observacoes", "").strip(),
                1 if dados.get("ativo", True) else 0,
                int(plano_id),
            ),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def excluir_plano(plano_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tabela_precos_plano WHERE plano_id = ?", (int(plano_id),))
        cursor.execute("DELETE FROM planos WHERE id = ?", (int(plano_id),))
        conn.commit()
        conn.close()

    @staticmethod
    def buscar_plano_por_id(plano_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM planos WHERE id = ?", (int(plano_id),))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def listar_planos():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.*, tp.nome AS tipo_plano_nome, tp.codigo AS tipo_plano_codigo
            FROM planos p
            JOIN tipos_planos tp ON tp.id = p.tipo_plano_id
            ORDER BY p.id DESC
            """
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows

    # --- TABELA DE PREÇOS POR PLANO ---
    @staticmethod
    def salvar_preco_plano(
        plano_id: int,
        exame_id: int,
        preco: float,
        codigo_tabela: str = "",
        vigencia_inicio: str = "",
        observacao: str = "",
    ):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO tabela_precos_plano (
                plano_id, exame_id, codigo_tabela, preco, vigencia_inicio, observacao
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(plano_id, exame_id) DO UPDATE SET
                codigo_tabela = excluded.codigo_tabela,
                preco = excluded.preco,
                vigencia_inicio = excluded.vigencia_inicio,
                observacao = excluded.observacao
            """,
            (
                int(plano_id),
                int(exame_id),
                codigo_tabela.strip().upper(),
                float(preco),
                vigencia_inicio.strip(),
                observacao.strip(),
            ),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def excluir_preco_plano(preco_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tabela_precos_plano WHERE id = ?", (int(preco_id),))
        conn.commit()
        conn.close()

    @staticmethod
    def listar_precos_por_plano(plano_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT tp.id, tp.plano_id, tp.exame_id, tp.codigo_tabela,
                   tp.preco, tp.vigencia_inicio, tp.observacao,
                   e.codigo AS exame_codigo, e.nome AS exame_nome, e.unidade_medida
            FROM tabela_precos_plano tp
            JOIN exames e ON e.id = tp.exame_id
            WHERE tp.plano_id = ?
            ORDER BY e.nome ASC
            """,
            (int(plano_id),),
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows

    # --- VÍNCULO USUÁRIO <-> TIPO DE PLANO ---
    @staticmethod
    def vincular_usuario_tipo_plano(usuario_id: int, tipo_plano_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT OR IGNORE INTO usuario_tipos_planos (usuario_id, tipo_plano_id)
            VALUES (?, ?)
            """,
            (int(usuario_id), int(tipo_plano_id)),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def desvincular_usuario_tipo_plano(vinculo_id: int):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM usuario_tipos_planos WHERE id = ?", (int(vinculo_id),))
        conn.commit()
        conn.close()

    @staticmethod
    def listar_vinculos_usuario_tipo_plano():
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT utp.id, utp.usuario_id, utp.tipo_plano_id,
                   u.nome AS usuario_nome, u.login AS usuario_login, u.perfil AS usuario_perfil,
                   tp.codigo AS tipo_codigo, tp.nome AS tipo_nome
            FROM usuario_tipos_planos utp
            JOIN usuarios u ON u.id = utp.usuario_id
            JOIN tipos_planos tp ON tp.id = utp.tipo_plano_id
            ORDER BY u.nome ASC, tp.nome ASC
            """
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows

    # --- CONFIGURAÇÃO DE IMPRESSÃO ---
    @staticmethod
    def obter_config_impressao() -> dict:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM config_impressao WHERE id = 1")
        row = cursor.fetchone()
        conn.close()
        if row:
            return dict(row)
        return {
            "id": 1,
            "servidor": "ws://127.1:8181",
            "etiqueta_impressora": "",
            "etiqueta_copias": 1,
            "etiqueta_auto": 1,
            "comprovante_impressora": "",
            "comprovante_copias": 1,
            "comprovante_auto": 1,
        }

    @staticmethod
    def salvar_config_impressao(cfg: dict):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO config_impressao (
                id, servidor, etiqueta_impressora, etiqueta_copias, etiqueta_auto,
                comprovante_impressora, comprovante_copias, comprovante_auto
            )
            VALUES (1, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                servidor = excluded.servidor,
                etiqueta_impressora = excluded.etiqueta_impressora,
                etiqueta_copias = excluded.etiqueta_copias,
                etiqueta_auto = excluded.etiqueta_auto,
                comprovante_impressora = excluded.comprovante_impressora,
                comprovante_copias = excluded.comprovante_copias,
                comprovante_auto = excluded.comprovante_auto
            """,
            (
                (cfg.get("servidor") or "ws://127.1:8181").strip(),
                (cfg.get("etiqueta_impressora") or "").strip(),
                max(0, int(cfg.get("etiqueta_copias", 1))),
                1 if cfg.get("etiqueta_auto", True) else 0,
                (cfg.get("comprovante_impressora") or "").strip(),
                max(0, int(cfg.get("comprovante_copias", 1))),
                1 if cfg.get("comprovante_auto", True) else 0,
            ),
        )
        conn.commit()
        conn.close()