from datetime import datetime

# =========================================================
# CONSTANTES DE TURNOS
# =========================================================
TURNO_MANHA = 0
TURNO_TARDE = 1
TURNO_NOITE = 2

NOMES_TURNOS = {
    TURNO_MANHA: "MANHÃ",
    TURNO_TARDE: "TARDE", 
    TURNO_NOITE: "NOITE"
}


# =========================================================
# FUNÇÕES AUXILIARES
# =========================================================

def get_proximo_id_cartao(conn):
    """Obtém o próximo ID para a tabela CANDIDATO_CARTAO_INSC"""
    cursor = conn.cursor()
    cursor.execute("SELECT COALESCE(MAX(ID_CARTAO), 0) + 1 FROM CANDIDATO_CARTAO_INSC")
    return cursor.fetchone()[0]


def contar_total_candidatos_nao_alocados(conn, id_concurso):
    """Conta total de candidatos que ainda não foram alocados"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) 
        FROM CANDIDATO_INSCRICAO ci
        LEFT JOIN CANDIDATO_CARTAO_INSC cci ON ci.ID_INSC = cci.ID_INSCRICAO AND cci.ID_CONCURSO = ?
        WHERE cci.ID_INSCRICAO IS NULL
    """, (id_concurso,))
    return cursor.fetchone()[0]


def limpar_locais_prova(conn, id_concurso):
    """Remove todos os locais de prova gerados e limpa os campos da tabela CANDIDATO_INSCRICAO"""
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM CANDIDATO_CARTAO_INSC WHERE ID_CONCURSO = ?", (id_concurso,))
        total_registros = cursor.fetchone()[0]
        
        if total_registros == 0:
            return True, "Nenhum registro para remover"
        
        cursor.execute("""
            UPDATE CANDIDATO_INSCRICAO 
            SET CARTAO_INSC = NULL, 
                SALA = NULL, 
                CADEIRA = NULL, 
                LOCALDEPROVA = NULL
        """)
        
        cursor.execute("DELETE FROM CANDIDATO_CARTAO_INSC WHERE ID_CONCURSO = ?", (id_concurso,))
        linhas_afetadas = cursor.rowcount
        
        conn.commit()
        return True, f"{linhas_afetadas} registros removidos e campos limpos"
        
    except Exception as e:
        print(f"Erro ao limpar locais de prova: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return False, f"Erro: {str(e)}"


def _alocar_candidato(conn, id_concurso, candidato, sala, data_atual, hora_atual, ultima_carteira=None):
    """
    Função auxiliar para alocar um candidato em uma sala
    """
    cursor = conn.cursor()
    id_inscricao = candidato[0]
    
    if ultima_carteira is not None:
        carteira_num = ultima_carteira + 1
    else:
        cursor.execute("""
            SELECT MAX(CAST(CARTEIRA AS INTEGER))
            FROM CANDIDATO_CARTAO_INSC
            WHERE ID_SETOR = ? AND ID_SALA = ?
        """, (sala['id_setor'], sala['id_sala']))
        resultado = cursor.fetchone()
        ultima = resultado[0] if resultado and resultado[0] else 0
        carteira_num = ultima + 1
    
    carteira_formatada = f"{carteira_num:03d}"
    num_insc = f"{sala['setor_codigo']}{sala['sala_ref']}{carteira_formatada}"
    
    proximo_id = get_proximo_id_cartao(conn)
    cursor.execute("""
        INSERT INTO CANDIDATO_CARTAO_INSC 
        (ID_CARTAO, ID_CONCURSO, ID_INSCRICAO, ID_SETOR, ID_SALA, 
         CIDADE, SETOR, SALA, CARTEIRA, NUM_INSC, DATA, HORA)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (proximo_id, id_concurso, id_inscricao, sala['id_setor'], sala['id_sala'],
          sala['cidade'], sala['setor_codigo'], sala['sala_ref'], 
          carteira_formatada, num_insc, data_atual, hora_atual))
    
    cursor.execute("""
        UPDATE CANDIDATO_INSCRICAO 
        SET CARTAO_INSC = ?, SALA = ?, CADEIRA = ?, LOCALDEPROVA = ?
        WHERE ID_INSC = ?
    """, (num_insc, sala['sala_ref'], carteira_formatada, sala['id_setor'], id_inscricao))
    
    return carteira_num


# =========================================================
# FUNÇÕES PARA CONFIGURAÇÃO DE TURNOS
# =========================================================

def listar_niveis_disponiveis(conn, id_concurso):
    """Lista todos os níveis distintos dos candidatos do concurso"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT c.NIVEL
        FROM CURSOS c
        INNER JOIN CANDIDATO_INSCRICAO ci ON c.ID_CURSO = ci.ID_CURSO
        WHERE c.ID_CONCURSO = ? AND c.NIVEL IS NOT NULL AND c.NIVEL != ''
        ORDER BY c.NIVEL
    """, (id_concurso,))
    return [row[0] for row in cursor.fetchall()]


def listar_candidatos_por_nivel(conn, id_concurso):
    """Lista a quantidade de candidatos por nível"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            c.NIVEL,
            COUNT(ci.ID_INSC) as TOTAL_CANDIDATOS
        FROM CURSOS c
        INNER JOIN CANDIDATO_INSCRICAO ci ON c.ID_CURSO = ci.ID_CURSO
        WHERE c.ID_CONCURSO = ?
        GROUP BY c.NIVEL
        ORDER BY 
            CASE c.NIVEL
                WHEN 'FUNDAMENTAL' THEN 1
                WHEN 'MÉDIO' THEN 2
                WHEN 'TÉCNICO' THEN 3
                WHEN 'SUPERIOR' THEN 4
                WHEN 'SUPERIOR MAGISTERIO' THEN 5
                WHEN 'PÓS-GRADUAÇÃO' THEN 6
                WHEN 'MESTRADO' THEN 7
                WHEN 'DOUTORADO' THEN 8
                ELSE 99
            END
    """, (id_concurso,))
    return cursor.fetchall()


def listar_candidatos_atendimento_por_nivel(conn, id_concurso):
    """Lista a quantidade de candidatos com atendimento especial deferido por nível"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            c.NIVEL,
            COUNT(ci.ID_INSC) as TOTAL_ATENDIMENTO
        FROM CURSOS c
        INNER JOIN CANDIDATO_INSCRICAO ci ON c.ID_CURSO = ci.ID_CURSO
        INNER JOIN ATENDIMENTO_ESPECIAL ae ON ci.ID_INSC = ae.ID_INSC AND ae.ID_CONCURSO = ?
        WHERE c.ID_CONCURSO = ? AND ae.STATUS = 'SIM'
        GROUP BY c.NIVEL
        ORDER BY 
            CASE c.NIVEL
                WHEN 'FUNDAMENTAL' THEN 1
                WHEN 'MÉDIO' THEN 2
                WHEN 'TÉCNICO' THEN 3
                WHEN 'SUPERIOR' THEN 4
                WHEN 'SUPERIOR MAGISTERIO' THEN 5
                WHEN 'PÓS-GRADUAÇÃO' THEN 6
                WHEN 'MESTRADO' THEN 7
                WHEN 'DOUTORADO' THEN 8
                ELSE 99
            END
    """, (id_concurso, id_concurso))
    return cursor.fetchall()


def obter_configuracao_niveis_turnos(conn, id_concurso):
    """
    Obtém a configuração de quais níveis estão em quais turnos (0=Manhã, 1=Tarde, 2=Noite)
    """
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT COUNT(*) FROM RDB$RELATIONS 
            WHERE RDB$RELATION_NAME = 'CONCURSO_NIVEL_TURNO'
        """)
        tabela_existe = cursor.fetchone()[0] > 0
        
        if not tabela_existe:
            print("⚠️ Tabela CONCURSO_NIVEL_TURNO não existe!")
            return {}
        
        cursor.execute("""
            SELECT NIVEL, TURNO
            FROM CONCURSO_NIVEL_TURNO
            WHERE ID_CONCURSO = ?
            ORDER BY NIVEL
        """, (id_concurso,))
        
        resultados = cursor.fetchall()
        print(f"📊 CONFIGURAÇÃO DE TURNOS ENCONTRADA: {len(resultados)} registros")
        
        config = {}
        for nivel, turno in resultados:
            try:
                turno_int = int(turno)
            except (ValueError, TypeError):
                turno_int = 0
            
            if turno_int in [TURNO_MANHA, TURNO_TARDE, TURNO_NOITE]:
                config[nivel] = turno_int
                print(f"   - Nível '{nivel}' -> Turno {NOMES_TURNOS[turno_int]} ({turno_int})")
            else:
                print(f"   ⚠️ Nível '{nivel}' com turno inválido: {turno}")
        
        return config
        
    except Exception as e:
        print(f"Erro ao obter configuração de turnos: {e}")
        import traceback
        traceback.print_exc()
        return {}


def salvar_configuracao_niveis_turnos(conn, id_concurso, configuracao):
    """Salva a configuração de níveis por turno (0=Manhã, 1=Tarde, 2=Noite)"""
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT COUNT(*) FROM RDB$RELATIONS 
            WHERE RDB$RELATION_NAME = 'CONCURSO_NIVEL_TURNO'
        """)
        tabela_existe = cursor.fetchone()[0] > 0
        
        if not tabela_existe:
            print("⚠️ Tabela CONCURSO_NIVEL_TURNO não existe. Criando...")
            cursor.execute("""
                CREATE TABLE CONCURSO_NIVEL_TURNO (
                    ID_NIVEL_TURNO INTEGER NOT NULL,
                    ID_CONCURSO INTEGER NOT NULL,
                    NIVEL VARCHAR(100),
                    TURNO INTEGER
                )
            """)
            cursor.execute("""
                ALTER TABLE CONCURSO_NIVEL_TURNO ADD CONSTRAINT PK_CONCURSO_NIVEL_TURNO 
                PRIMARY KEY (ID_NIVEL_TURNO)
            """)
            conn.commit()
            print("✅ Tabela CONCURSO_NIVEL_TURNO criada com sucesso!")
        
        cursor.execute("DELETE FROM CONCURSO_NIVEL_TURNO WHERE ID_CONCURSO = ?", (id_concurso,))
        
        cursor.execute("SELECT COALESCE(MAX(ID_NIVEL_TURNO), 0) FROM CONCURSO_NIVEL_TURNO")
        ultimo_id = cursor.fetchone()[0]
        
        print(f"💾 Salvando {len(configuracao)} configurações de turnos...")
        
        for nivel, turno in configuracao.items():
            ultimo_id += 1
            if isinstance(turno, str):
                turno = int(turno) if turno.isdigit() else 0
            
            cursor.execute("""
                INSERT INTO CONCURSO_NIVEL_TURNO (ID_NIVEL_TURNO, ID_CONCURSO, NIVEL, TURNO)
                VALUES (?, ?, ?, ?)
            """, (ultimo_id, id_concurso, nivel, turno))
            print(f"   - {nivel} -> {NOMES_TURNOS.get(turno, 'DESCONHECIDO')}")
        
        conn.commit()
        print(f"✅ Configuração salva com sucesso! {len(configuracao)} registros.")
        return True
        
    except Exception as e:
        print(f"❌ Erro ao salvar configuração: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return False


def get_turno_por_nivel(conn, id_concurso, nivel):
    """Retorna o turno configurado para um determinado nível"""
    config = obter_configuracao_niveis_turnos(conn, id_concurso)
    return config.get(nivel, None)


# =========================================================
# VALIDAÇÕES
# =========================================================

def validar_capacidade_por_turno(conn, id_concurso, configuracao):
    """Valida se a capacidade dos turnos é suficiente para os candidatos"""
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT c.NIVEL, COUNT(ci.ID_INSC) as TOTAL
        FROM CURSOS c
        INNER JOIN CANDIDATO_INSCRICAO ci ON c.ID_CURSO = ci.ID_CURSO
        WHERE c.ID_CONCURSO = ?
        GROUP BY c.NIVEL
        ORDER BY c.NIVEL
    """, (id_concurso,))
    candidatos_por_nivel = {row[0]: row[1] for row in cursor.fetchall()}
    
    candidatos_por_turno = {TURNO_MANHA: 0, TURNO_TARDE: 0, TURNO_NOITE: 0}
    niveis_sem_config = []
    
    for nivel, total in candidatos_por_nivel.items():
        turno = configuracao.get(nivel)
        if turno is not None:
            if turno in candidatos_por_turno:
                candidatos_por_turno[turno] += total
        else:
            niveis_sem_config.append(nivel)
    
    capacidade_turno = get_capacidade_por_turno(conn, id_concurso)
    
    validacao = {
        'valido': True,
        'mensagens': [],
        'candidatos_por_turno': candidatos_por_turno,
        'capacidade_por_turno': capacidade_turno,
        'niveis_sem_config': niveis_sem_config
    }
    
    for turno in [TURNO_MANHA, TURNO_TARDE, TURNO_NOITE]:
        candidatos = candidatos_por_turno.get(turno, 0)
        capacidade = capacidade_turno.get(turno, 0)
        if candidatos > capacidade:
            validacao['valido'] = False
            validacao['mensagens'].append(
                f"Turno {NOMES_TURNOS[turno]}: {candidatos} candidatos excedem a capacidade de {capacidade} vagas"
            )
    
    if niveis_sem_config:
        validacao['valido'] = False
        validacao['mensagens'].append(
            f"Níveis sem configuração de turno: {', '.join(niveis_sem_config[:5])}"
        )
    
    return validacao


def get_capacidade_por_turno(conn, id_concurso):
    """Retorna a capacidade total de carteiras por turno (0=Manhã, 1=Tarde, 2=Noite)"""
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT 
                COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0) as TURNO,
                SUM(sl.QUANT_CARTEIRA) as TOTAL_CAPACIDADE
            FROM CONCURSO_SETOR s
            INNER JOIN CONCURSO_SETOR_SALAS sl ON s.ID_SETOR = sl.ID_SETOR
            WHERE sl.QUANT_CARTEIRA > 0
            GROUP BY COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0)
            ORDER BY TURNO
        """)
        resultados = cursor.fetchall()
        
        capacidade_por_turno = {}
        for row in resultados:
            turno = row[0]
            capacidade = row[1] or 0
            capacidade_por_turno[turno] = capacidade
        
        for turno in [TURNO_MANHA, TURNO_TARDE, TURNO_NOITE]:
            if turno not in capacidade_por_turno:
                capacidade_por_turno[turno] = 0
        
        return capacidade_por_turno
    except Exception as e:
        print(f"Erro get_capacidade_por_turno: {e}")
        return {TURNO_MANHA: 0, TURNO_TARDE: 0, TURNO_NOITE: 0}


def validar_atendimento_especial_completo(conn, id_concurso):
    """
    Validação completa para atendimento especial: 
    Apenas considera tipos de atendimento com RESERVAR = 'SIM'
    """
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT aet.DESCRICAO, COUNT(ae.ID_INSC) as TOTAL
        FROM ATENDIMENTO_ESPECIAL ae
        INNER JOIN ATENDIMENTO_ESPECIAL_TIPOS aet ON ae.DEFICIENCIA = aet.DESCRICAO
        WHERE ae.ID_CONCURSO = ? 
          AND ae.STATUS = 'SIM'
          AND aet.ID_CONCURSO = ?
          AND aet.RESERVAR = 'SIM'
        GROUP BY aet.DESCRICAO
        ORDER BY aet.DESCRICAO
    """, (id_concurso, id_concurso))
    candidatos_por_tipo = {row[0]: row[1] for row in cursor.fetchall()}
    
    if not candidatos_por_tipo:
        return {
            'valido': True, 
            'mensagens': [], 
            'tipos_faltando': [],
            'tipos_capacidade_insuficiente': []
        }
    
    cursor.execute("""
        SELECT sl.TIPO_RESERVA, SUM(sl.QUANT_CARTEIRA) as CAPACIDADE
        FROM CONCURSO_SETOR s
        INNER JOIN CONCURSO_SETOR_SALAS sl ON s.ID_SETOR = sl.ID_SETOR
        WHERE s.ID_CONCURSO = ? 
            AND sl.TIPO_RESERVA IS NOT NULL 
            AND sl.TIPO_RESERVA != ''
            AND sl.QUANT_CARTEIRA > 0
        GROUP BY sl.TIPO_RESERVA
        ORDER BY sl.TIPO_RESERVA
    """, (id_concurso,))
    salas_por_tipo = {row[0]: row[1] for row in cursor.fetchall()}
    
    tipos_faltando = []
    tipos_capacidade_insuficiente = []
    mensagens = []
    
    for tipo, total_candidatos in candidatos_por_tipo.items():
        capacidade = salas_por_tipo.get(tipo, 0)
        
        if capacidade == 0:
            tipos_faltando.append(tipo)
            mensagens.append(f"❌ Tipo '{tipo}': {total_candidatos} candidato(s) deferido(s) mas NÃO EXISTE sala reservada")
        elif total_candidatos > capacidade:
            tipos_capacidade_insuficiente.append(tipo)
            mensagens.append(f"⚠️ Tipo '{tipo}': {total_candidatos} candidato(s) deferido(s) mas capacidade é de apenas {capacidade} vaga(s)")
    
    return {
        'valido': len(tipos_faltando) == 0 and len(tipos_capacidade_insuficiente) == 0,
        'mensagens': mensagens,
        'tipos_faltando': tipos_faltando,
        'tipos_capacidade_insuficiente': tipos_capacidade_insuficiente,
        'candidatos_por_tipo': candidatos_por_tipo,
        'salas_por_tipo': salas_por_tipo
    }


# =========================================================
# FUNÇÕES DE LISTAGEM PARA GERAÇÃO
# =========================================================

def listar_tipos_atendimento_com_reserva(conn, id_concurso):
    """
    Lista os tipos de atendimento que requerem reserva de sala especial (RESERVAR = 'SIM')
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DESCRICAO
        FROM ATENDIMENTO_ESPECIAL_TIPOS
        WHERE ID_CONCURSO = ? AND RESERVAR = 'SIM'
        ORDER BY DESCRICAO
    """, (id_concurso,))
    return [row[0] for row in cursor.fetchall()]


def listar_salas_por_tipo_atendimento(conn, id_concurso):
    """Lista salas agrupadas por tipo de atendimento especial"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            sl.TIPO_RESERVA,
            s.ID_SETOR,
            s.CODIGO as SETOR_CODIGO,
            s.DESCRICAO as SETOR_DESCRICAO,
            s.CIDADE,
            sl.ID_SALA,
            sl.REFERENCIA as SALA_REF,
            sl.QUANT_CARTEIRA as CAPACIDADE,
            COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0) as TURNO
        FROM CONCURSO_SETOR s
        INNER JOIN CONCURSO_SETOR_SALAS sl ON s.ID_SETOR = sl.ID_SETOR
        WHERE sl.QUANT_CARTEIRA > 0 
            AND sl.TIPO_RESERVA IS NOT NULL 
            AND sl.TIPO_RESERVA != ''
        ORDER BY sl.TIPO_RESERVA, s.ID_SETOR, sl.SEQUENCIAL
    """)
    return cursor.fetchall()


def listar_salas_comuns(conn, id_concurso):
    """Lista salas sem tipo de reserva (para candidatos comuns)"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            s.ID_SETOR,
            s.CODIGO as SETOR_CODIGO,
            s.DESCRICAO as SETOR_DESCRICAO,
            s.CIDADE,
            sl.ID_SALA,
            sl.REFERENCIA as SALA_REF,
            sl.QUANT_CARTEIRA as CAPACIDADE,
            COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0) as TURNO
        FROM CONCURSO_SETOR s
        INNER JOIN CONCURSO_SETOR_SALAS sl ON s.ID_SETOR = sl.ID_SETOR
        WHERE sl.QUANT_CARTEIRA > 0 
            AND (sl.TIPO_RESERVA IS NULL OR sl.TIPO_RESERVA = '')
        ORDER BY s.ID_SETOR, sl.SEQUENCIAL
    """)
    return cursor.fetchall()


def contar_candidatos_atendimento_especial(conn, id_concurso):
    """Conta todos os candidatos com atendimento especial deferido (STATUS = 'SIM')"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*)
        FROM ATENDIMENTO_ESPECIAL ae
        WHERE ae.ID_CONCURSO = ? AND ae.STATUS = 'SIM'
    """, (id_concurso,))
    return cursor.fetchone()[0]


def contar_candidatos_atendimento_com_reserva(conn, id_concurso):
    """
    Conta apenas candidatos com atendimento especial deferido que possuem
    tipo de atendimento que requer reserva de sala (RESERVAR = 'SIM')
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(DISTINCT ae.ID_INSC)
        FROM ATENDIMENTO_ESPECIAL ae
        INNER JOIN ATENDIMENTO_ESPECIAL_TIPOS aet ON ae.DEFICIENCIA = aet.DESCRICAO
        WHERE ae.ID_CONCURSO = ? 
          AND ae.STATUS = 'SIM'
          AND aet.ID_CONCURSO = ?
          AND aet.RESERVAR = 'SIM'
    """, (id_concurso, id_concurso))
    return cursor.fetchone()[0]


def listar_candidatos_atendimento_especial_com_reserva(conn, id_concurso):
    """Lista APENAS candidatos com atendimento especial deferido que REQUEREM reserva de sala"""
    tipos_com_reserva = listar_tipos_atendimento_com_reserva(conn, id_concurso)
    
    if not tipos_com_reserva:
        return []
    
    cursor = conn.cursor()
    placeholders = ','.join(['?' for _ in tipos_com_reserva])
    
    cursor.execute(f"""
        SELECT 
            ci.ID_INSC, 
            ci.NOME, 
            ci.CPF, 
            c.NIVEL, 
            c.CURSO,
            ae.DEFICIENCIA as ATENDIMENTO_TIPO,
            ci.ID_CURSO
        FROM CANDIDATO_INSCRICAO ci
        INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        INNER JOIN ATENDIMENTO_ESPECIAL ae ON ci.ID_INSC = ae.ID_INSC AND ae.ID_CONCURSO = ? AND ae.STATUS = 'SIM'
        LEFT JOIN CANDIDATO_CARTAO_INSC cci ON ci.ID_INSC = cci.ID_INSCRICAO AND cci.ID_CONCURSO = ?
        WHERE cci.ID_INSCRICAO IS NULL
            AND ae.DEFICIENCIA IN ({placeholders})
        ORDER BY ae.DEFICIENCIA, c.NIVEL, c.CURSO, ci.NOME
    """, (id_concurso, id_concurso) + tuple(tipos_com_reserva))
    return cursor.fetchall()


def listar_candidatos_comuns(conn, id_concurso):
    """Lista candidatos comuns + candidatos com atendimento que NÃO requer reserva"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ci.ID_INSC, 
            ci.NOME, 
            ci.CPF, 
            c.NIVEL, 
            c.CURSO,
            ci.ID_CURSO
        FROM CANDIDATO_INSCRICAO ci
        INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        LEFT JOIN ATENDIMENTO_ESPECIAL ae ON ci.ID_INSC = ae.ID_INSC AND ae.ID_CONCURSO = ? AND ae.STATUS = 'SIM'
        LEFT JOIN CANDIDATO_CARTAO_INSC cci ON ci.ID_INSC = cci.ID_INSCRICAO AND cci.ID_CONCURSO = ?
        WHERE cci.ID_INSCRICAO IS NULL
            AND (
                ae.STATUS IS NULL 
                OR ae.DEFICIENCIA NOT IN (SELECT DESCRICAO FROM ATENDIMENTO_ESPECIAL_TIPOS WHERE ID_CONCURSO = ? AND RESERVAR = 'SIM')
            )
        ORDER BY c.NIVEL, c.CURSO, ci.NOME
    """, (id_concurso, id_concurso, id_concurso))
    return cursor.fetchall()


# =========================================================
# FUNÇÕES PRINCIPAIS DE GERAÇÃO
# =========================================================

def gerar_locais_prova_original(conn, id_concurso):
    """Função original de geração (fallback quando não há configuração de turnos)"""
    try:
        cursor = conn.cursor()
        
        total_nao_alocados = contar_total_candidatos_nao_alocados(conn, id_concurso)
        
        if total_nao_alocados == 0:
            return False, "Nenhum candidato para alocar!"
        
        tipos_com_reserva = listar_tipos_atendimento_com_reserva(conn, id_concurso)
        
        candidatos_atendimento = listar_candidatos_atendimento_especial_com_reserva(conn, id_concurso)
        candidatos_comuns = listar_candidatos_comuns(conn, id_concurso)
        
        salas_por_atendimento = listar_salas_por_tipo_atendimento(conn, id_concurso)
        salas_comuns_list = listar_salas_comuns(conn, id_concurso)
        
        mapa_salas_atendimento = {}
        for sala in salas_por_atendimento:
            tipo = sala[0]
            if tipo not in mapa_salas_atendimento:
                mapa_salas_atendimento[tipo] = []
            mapa_salas_atendimento[tipo].append({
                'id_setor': sala[1],
                'setor_codigo': sala[2],
                'setor_descricao': sala[3],
                'cidade': sala[4],
                'id_sala': sala[5],
                'sala_ref': sala[6],
                'capacidade_total': sala[7],
                'capacidade_restante': sala[7],
                'turno': sala[8],
                'ultima_carteira': 0
            })
        
        salas_comuns = []
        for sala in salas_comuns_list:
            salas_comuns.append({
                'id_setor': sala[0],
                'setor_codigo': sala[1],
                'setor_descricao': sala[2],
                'cidade': sala[3],
                'id_sala': sala[4],
                'sala_ref': sala[5],
                'capacidade_total': sala[6],
                'capacidade_restante': sala[6],
                'turno': sala[7],
                'ultima_carteira': 0
            })
        
        total_alocados = 0
        data_atual = datetime.now().strftime("%Y-%m-%d")
        hora_atual = datetime.now().strftime("%H:%M:%S")
        
        for candidato in candidatos_atendimento:
            tipo_atendimento = candidato[5] if len(candidato) > 5 else None
            alocado = False
            
            if tipo_atendimento:
                salas_disponiveis = mapa_salas_atendimento.get(tipo_atendimento, [])
                for sala_info in salas_disponiveis:
                    if sala_info['capacidade_restante'] > 0:
                        carteira = _alocar_candidato(
                            conn, id_concurso, candidato, sala_info, 
                            data_atual, hora_atual, sala_info.get('ultima_carteira', 0)
                        )
                        if carteira:
                            sala_info['capacidade_restante'] -= 1
                            sala_info['ultima_carteira'] = carteira
                            total_alocados += 1
                            alocado = True
                            break
            
            if not alocado:
                for sala_info in salas_comuns:
                    if sala_info['capacidade_restante'] > 0:
                        carteira = _alocar_candidato(
                            conn, id_concurso, candidato, sala_info, 
                            data_atual, hora_atual, sala_info.get('ultima_carteira', 0)
                        )
                        if carteira:
                            sala_info['capacidade_restante'] -= 1
                            sala_info['ultima_carteira'] = carteira
                            total_alocados += 1
                            alocado = True
                            break
        
        for candidato in candidatos_comuns:
            for sala_info in salas_comuns:
                if sala_info['capacidade_restante'] > 0:
                    carteira = _alocar_candidato(
                        conn, id_concurso, candidato, sala_info, 
                        data_atual, hora_atual, sala_info.get('ultima_carteira', 0)
                    )
                    if carteira:
                        sala_info['capacidade_restante'] -= 1
                        sala_info['ultima_carteira'] = carteira
                        total_alocados += 1
                        break
        
        conn.commit()
        nao_alocados = contar_total_candidatos_nao_alocados(conn, id_concurso)
        
        if total_alocados == 0:
            return False, "Nenhum candidato foi alocado!"
        
        if nao_alocados > 0:
            return True, f"{total_alocados} candidatos alocados! (Ainda restam {nao_alocados} candidatos sem alocação por falta de vagas)"
        
        return True, f"{total_alocados} candidatos alocados com sucesso!"
        
    except Exception as e:
        print(f"Erro ao gerar locais de prova: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return False, f"Erro: {str(e)}"


def gerar_locais_prova_por_turno(conn, id_concurso):
    """Gera os locais de prova respeitando a configuração de níveis por turno"""
    try:
        cursor = conn.cursor()
        
        tipos_com_reserva = listar_tipos_atendimento_com_reserva(conn, id_concurso)
        print(f"Tipos de atendimento que requerem reserva: {tipos_com_reserva}")
        
        candidatos_com_reserva = contar_candidatos_atendimento_com_reserva(conn, id_concurso)
        
        if candidatos_com_reserva > 0:
            validacao = validar_atendimento_especial_completo(conn, id_concurso)
            if not validacao['valido']:
                return False, "; ".join(validacao['mensagens'])
        
        config_turnos = obter_configuracao_niveis_turnos(conn, id_concurso)
        
        if not config_turnos:
            return gerar_locais_prova_original(conn, id_concurso)
        
        validacao = validar_capacidade_por_turno(conn, id_concurso, config_turnos)
        if not validacao['valido']:
            return False, f"Validação falhou: {'; '.join(validacao['mensagens'])}"
        
        candidatos_por_turno = {TURNO_MANHA: [], TURNO_TARDE: [], TURNO_NOITE: []}
        
        for turno in [TURNO_MANHA, TURNO_TARDE, TURNO_NOITE]:
            niveis_turno = [n for n, t in config_turnos.items() if t == turno]
            
            if niveis_turno:
                placeholders = ','.join(['?' for _ in niveis_turno])
                
                if tipos_com_reserva:
                    tipos_placeholders = ','.join(['?' for _ in tipos_com_reserva])
                    cursor.execute(f"""
                        SELECT ci.ID_INSC, ci.NOME, ci.CPF, c.NIVEL, c.CURSO,
                               'SIM' as ATENDIMENTO_STATUS, ae.DEFICIENCIA as ATENDIMENTO_TIPO, ci.ID_CURSO
                        FROM CANDIDATO_INSCRICAO ci
                        INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
                        INNER JOIN ATENDIMENTO_ESPECIAL ae ON ci.ID_INSC = ae.ID_INSC AND ae.ID_CONCURSO = ? AND ae.STATUS = 'SIM'
                        LEFT JOIN CANDIDATO_CARTAO_INSC cci ON ci.ID_INSC = cci.ID_INSCRICAO AND cci.ID_CONCURSO = ?
                        WHERE c.ID_CONCURSO = ? 
                            AND c.NIVEL IN ({placeholders})
                            AND ae.DEFICIENCIA IN ({tipos_placeholders})
                            AND cci.ID_INSCRICAO IS NULL
                        ORDER BY c.NIVEL, c.CURSO, ci.NOME
                    """, (id_concurso, id_concurso, id_concurso) + tuple(niveis_turno) + tuple(tipos_com_reserva))
                    candidatos_atendimento_turno = cursor.fetchall()
                else:
                    candidatos_atendimento_turno = []
                
                cursor.execute(f"""
                    SELECT ci.ID_INSC, ci.NOME, ci.CPF, c.NIVEL, c.CURSO,
                           'NAO' as ATENDIMENTO_STATUS, NULL as ATENDIMENTO_TIPO, ci.ID_CURSO
                    FROM CANDIDATO_INSCRICAO ci
                    INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
                    LEFT JOIN ATENDIMENTO_ESPECIAL ae ON ci.ID_INSC = ae.ID_INSC AND ae.ID_CONCURSO = ? AND ae.STATUS = 'SIM'
                    LEFT JOIN CANDIDATO_CARTAO_INSC cci ON ci.ID_INSC = cci.ID_INSCRICAO AND cci.ID_CONCURSO = ?
                    WHERE c.ID_CONCURSO = ? 
                        AND c.NIVEL IN ({placeholders})
                        AND cci.ID_INSCRICAO IS NULL
                        AND (
                            ae.STATUS IS NULL 
                            OR ae.STATUS != 'SIM'
                            OR ae.DEFICIENCIA NOT IN (SELECT DESCRICAO FROM ATENDIMENTO_ESPECIAL_TIPOS WHERE ID_CONCURSO = ? AND RESERVAR = 'SIM')
                        )
                    ORDER BY c.NIVEL, c.CURSO, ci.NOME
                """, (id_concurso, id_concurso, id_concurso) + tuple(niveis_turno) + (id_concurso,))
                
                candidatos_comuns_turno = cursor.fetchall()
                
                candidatos_por_turno[turno] = list(candidatos_atendimento_turno) + list(candidatos_comuns_turno)
        
        salas_por_turno = {TURNO_MANHA: [], TURNO_TARDE: [], TURNO_NOITE: []}
        
        for turno in [TURNO_MANHA, TURNO_TARDE, TURNO_NOITE]:
            cursor.execute("""
                SELECT s.ID_SETOR, s.CODIGO, s.DESCRICAO, s.CIDADE,
                       sl.ID_SALA, sl.REFERENCIA, sl.QUANT_CARTEIRA,
                       sl.TIPO_RESERVA
                FROM CONCURSO_SETOR s
                INNER JOIN CONCURSO_SETOR_SALAS sl ON s.ID_SETOR = sl.ID_SETOR
                WHERE s.ID_CONCURSO = ? 
                    AND COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0) = ?
                    AND sl.QUANT_CARTEIRA > 0
                ORDER BY s.CODIGO, sl.SEQUENCIAL
            """, (id_concurso, turno))
            
            salas = cursor.fetchall()
            for sala in salas:
                salas_por_turno[turno].append({
                    'id_setor': sala[0],
                    'setor_codigo': sala[1],
                    'setor_descricao': sala[2],
                    'cidade': sala[3],
                    'id_sala': sala[4],
                    'sala_ref': sala[5],
                    'capacidade_total': sala[6],
                    'capacidade_restante': sala[6],
                    'tipo_reserva': sala[7] if sala[7] else None,
                    'ultima_carteira': 0
                })
        
        total_alocados = 0
        data_atual = datetime.now().strftime("%Y-%m-%d")
        hora_atual = datetime.now().strftime("%H:%M:%S")
        
        for turno in [TURNO_MANHA, TURNO_TARDE, TURNO_NOITE]:
            candidatos = candidatos_por_turno[turno]
            salas = salas_por_turno[turno]
            
            candidatos_atendimento_lista = [c for c in candidatos if c[5] == 'SIM']
            candidatos_comuns_lista = [c for c in candidatos if c[5] != 'SIM']
            
            for candidato in candidatos_atendimento_lista:
                tipo_atendimento = candidato[6] if len(candidato) > 6 else None
                alocado = False
                
                for sala in salas:
                    if sala['capacidade_restante'] > 0:
                        if tipo_atendimento and sala['tipo_reserva'] == tipo_atendimento:
                            carteira = _alocar_candidato(
                                conn, id_concurso, candidato, sala, 
                                data_atual, hora_atual, sala.get('ultima_carteira', 0)
                            )
                            if carteira:
                                sala['capacidade_restante'] -= 1
                                sala['ultima_carteira'] = carteira
                                total_alocados += 1
                                alocado = True
                                break
                
                if not alocado:
                    for sala in salas:
                        if sala['capacidade_restante'] > 0 and not sala['tipo_reserva']:
                            carteira = _alocar_candidato(
                                conn, id_concurso, candidato, sala, 
                                data_atual, hora_atual, sala.get('ultima_carteira', 0)
                            )
                            if carteira:
                                sala['capacidade_restante'] -= 1
                                sala['ultima_carteira'] = carteira
                                total_alocados += 1
                                alocado = True
                                break
            
            for candidato in candidatos_comuns_lista:
                alocado = False
                
                for sala in salas:
                    if sala['capacidade_restante'] > 0 and not sala['tipo_reserva']:
                        carteira = _alocar_candidato(
                            conn, id_concurso, candidato, sala, 
                            data_atual, hora_atual, sala.get('ultima_carteira', 0)
                        )
                        if carteira:
                            sala['capacidade_restante'] -= 1
                            sala['ultima_carteira'] = carteira
                            total_alocados += 1
                            alocado = True
                            break
                
                if not alocado:
                    for sala in salas:
                        if sala['capacidade_restante'] > 0 and sala['tipo_reserva']:
                            carteira = _alocar_candidato(
                                conn, id_concurso, candidato, sala, 
                                data_atual, hora_atual, sala.get('ultima_carteira', 0)
                            )
                            if carteira:
                                sala['capacidade_restante'] -= 1
                                sala['ultima_carteira'] = carteira
                                total_alocados += 1
                                alocado = True
                                break
        
        conn.commit()
        nao_alocados = contar_total_candidatos_nao_alocados(conn, id_concurso)
        
        if total_alocados == 0:
            return False, "Nenhum candidato foi alocado!"
        
        if nao_alocados > 0:
            return True, f"{total_alocados} candidatos alocados! (Ainda restam {nao_alocados} candidatos sem alocação por falta de vagas)"
        
        return True, f"{total_alocados} candidatos alocados com sucesso!"
        
    except Exception as e:
        print(f"Erro ao gerar locais de prova: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return False, f"Erro: {str(e)}"


def gerar_locais_prova_por_turno_com_callback(conn, id_concurso, callback_log=None):
    """
    Gera os locais de prova com callback para logs em tempo real
    """
    def log(mensagem, tipo="info"):
        print(mensagem)
        if callback_log:
            callback_log(mensagem, tipo)
    
    try:
        cursor = conn.cursor()
        
        log("🔍 VERIFICANDO TIPOS DE ATENDIMENTO COM RESERVA...", "destaque")
        tipos_com_reserva = listar_tipos_atendimento_com_reserva(conn, id_concurso)
        log(f"   ✅ Tipos que requerem reserva de sala: {len(tipos_com_reserva)}", "info")
        for tipo in tipos_com_reserva:
            log(f"      - {tipo}", "info")
        
        log("🔍 VERIFICANDO CANDIDATOS COM ATENDIMENTO ESPECIAL...", "destaque")
        candidatos_atendimento_total = contar_candidatos_atendimento_especial(conn, id_concurso)
        log(f"   ✅ Total de candidatos com atendimento deferido: {candidatos_atendimento_total}", "info")
        
        candidatos_com_reserva = contar_candidatos_atendimento_com_reserva(conn, id_concurso)
        candidatos_atendimento_sem_reserva = candidatos_atendimento_total - candidatos_com_reserva
        log(f"   ✅ Candidatos que requerem sala reservada: {candidatos_com_reserva}", "info")
        log(f"   ℹ️ Candidatos com atendimento SEM reserva (tratados como comuns): {candidatos_atendimento_sem_reserva}", "info")
        
        if candidatos_com_reserva > 0:
            validacao = validar_atendimento_especial_completo(conn, id_concurso)
            if not validacao['valido']:
                for msg in validacao['mensagens']:
                    log(f"   ❌ {msg}", "erro")
                return False, "; ".join(validacao['mensagens'])
            else:
                log(f"   ✅ Validação de salas reservadas OK!", "sucesso")
        
        log("\n📋 VERIFICANDO CONFIGURAÇÃO DE TURNOS...", "destaque")
        config_turnos = obter_configuracao_niveis_turnos(conn, id_concurso)
        log(f"   ✅ {len(config_turnos)} níveis configurados", "info")
        
        if not config_turnos:
            log("   ⚠️ Nenhuma configuração encontrada. Usando método fallback...", "aviso")
            return gerar_locais_prova_original(conn, id_concurso)
        
        log("\n🔍 VALIDANDO CAPACIDADE POR TURNO...", "destaque")
        validacao = validar_capacidade_por_turno(conn, id_concurso, config_turnos)
        if not validacao['valido']:
            for msg in validacao['mensagens']:
                log(f"   ❌ {msg}", "erro")
            return False, f"Validação falhou: {'; '.join(validacao['mensagens'])}"
        else:
            for turno, candidatos in validacao['candidatos_por_turno'].items():
                capacidade = validacao['capacidade_por_turno'].get(turno, 0)
                log(f"   ✅ Turno {NOMES_TURNOS[turno]}: {candidatos} candidatos, {capacidade} vagas", "sucesso")
        
        log("\n📊 BUSCANDO CANDIDATOS POR TURNO...", "destaque")
        candidatos_por_turno = {TURNO_MANHA: [], TURNO_TARDE: [], TURNO_NOITE: []}
        
        for turno in [TURNO_MANHA, TURNO_TARDE, TURNO_NOITE]:
            niveis_turno = [n for n, t in config_turnos.items() if t == turno]
            log(f"   📌 Turno {NOMES_TURNOS[turno]}: {len(niveis_turno)} níveis", "info")
            
            if niveis_turno:
                placeholders = ','.join(['?' for _ in niveis_turno])
                
                if tipos_com_reserva:
                    tipos_placeholders = ','.join(['?' for _ in tipos_com_reserva])
                    cursor.execute(f"""
                        SELECT ci.ID_INSC, ci.NOME, ci.CPF, c.NIVEL, c.CURSO,
                               'SIM' as ATENDIMENTO_STATUS, ae.DEFICIENCIA as ATENDIMENTO_TIPO, ci.ID_CURSO,
                               1 as PRIORIDADE
                        FROM CANDIDATO_INSCRICAO ci
                        INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
                        INNER JOIN ATENDIMENTO_ESPECIAL ae ON ci.ID_INSC = ae.ID_INSC AND ae.ID_CONCURSO = ? AND ae.STATUS = 'SIM'
                        LEFT JOIN CANDIDATO_CARTAO_INSC cci ON ci.ID_INSC = cci.ID_INSCRICAO AND cci.ID_CONCURSO = ?
                        WHERE c.ID_CONCURSO = ? 
                            AND c.NIVEL IN ({placeholders})
                            AND ae.DEFICIENCIA IN ({tipos_placeholders})
                            AND cci.ID_INSCRICAO IS NULL
                        ORDER BY c.NIVEL, c.CURSO, ci.NOME
                    """, (id_concurso, id_concurso, id_concurso) + tuple(niveis_turno) + tuple(tipos_com_reserva))
                    candidatos_atendimento_turno = cursor.fetchall()
                else:
                    candidatos_atendimento_turno = []
                
                cursor.execute(f"""
                    SELECT ci.ID_INSC, ci.NOME, ci.CPF, c.NIVEL, c.CURSO,
                           'NAO' as ATENDIMENTO_STATUS, NULL as ATENDIMENTO_TIPO, ci.ID_CURSO,
                           2 as PRIORIDADE
                    FROM CANDIDATO_INSCRICAO ci
                    INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
                    LEFT JOIN ATENDIMENTO_ESPECIAL ae ON ci.ID_INSC = ae.ID_INSC AND ae.ID_CONCURSO = ? AND ae.STATUS = 'SIM'
                    LEFT JOIN CANDIDATO_CARTAO_INSC cci ON ci.ID_INSC = cci.ID_INSCRICAO AND cci.ID_CONCURSO = ?
                    WHERE c.ID_CONCURSO = ? 
                        AND c.NIVEL IN ({placeholders})
                        AND cci.ID_INSCRICAO IS NULL
                        AND (
                            ae.STATUS IS NULL 
                            OR ae.STATUS != 'SIM'
                            OR ae.DEFICIENCIA NOT IN (SELECT DESCRICAO FROM ATENDIMENTO_ESPECIAL_TIPOS WHERE ID_CONCURSO = ? AND RESERVAR = 'SIM')
                        )
                    ORDER BY c.NIVEL, c.CURSO, ci.NOME
                """, (id_concurso, id_concurso, id_concurso) + tuple(niveis_turno) + (id_concurso,))
                
                candidatos_comuns_turno = cursor.fetchall()
                
                candidatos_por_turno[turno] = list(candidatos_atendimento_turno) + list(candidatos_comuns_turno)
                log(f"      - Com reserva: {len(candidatos_atendimento_turno)}", "info")
                log(f"      - Comuns (inclui atendimento sem reserva): {len(candidatos_comuns_turno)}", "info")
        
        log("\n🏫 BUSCANDO SALAS POR TURNO...", "destaque")
        salas_por_turno = {TURNO_MANHA: [], TURNO_TARDE: [], TURNO_NOITE: []}
        total_vagas = 0
        
        for turno in [TURNO_MANHA, TURNO_TARDE, TURNO_NOITE]:
            cursor.execute("""
                SELECT s.ID_SETOR, s.CODIGO, s.DESCRICAO, s.CIDADE,
                       sl.ID_SALA, sl.REFERENCIA, sl.QUANT_CARTEIRA,
                       sl.TIPO_RESERVA
                FROM CONCURSO_SETOR s
                INNER JOIN CONCURSO_SETOR_SALAS sl ON s.ID_SETOR = sl.ID_SETOR
                WHERE s.ID_CONCURSO = ? 
                    AND COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0) = ?
                    AND sl.QUANT_CARTEIRA > 0
                ORDER BY s.CODIGO, sl.SEQUENCIAL
            """, (id_concurso, turno))
            
            salas = cursor.fetchall()
            capacidade_turno = 0
            salas_reservadas_turno = 0
            salas_comuns_turno = 0
            
            for sala in salas:
                capacidade = sala[6]
                capacidade_turno += capacidade
                if sala[7]:
                    salas_reservadas_turno += 1
                else:
                    salas_comuns_turno += 1
                    
                salas_por_turno[turno].append({
                    'id_setor': sala[0],
                    'setor_codigo': sala[1],
                    'setor_descricao': sala[2],
                    'cidade': sala[3],
                    'id_sala': sala[4],
                    'sala_ref': sala[5],
                    'capacidade_total': capacidade,
                    'capacidade_restante': capacidade,
                    'tipo_reserva': sala[7] if sala[7] else None,
                    'ultima_carteira': 0
                })
            total_vagas += capacidade_turno
            log(f"   📌 Turno {NOMES_TURNOS[turno]}: {len(salas)} salas, {capacidade_turno} vagas", "info")
            log(f"      - Salas reservadas: {salas_reservadas_turno}, Salas comuns: {salas_comuns_turno}", "info")
        
        log(f"\n📈 RESUMO INICIAL:", "destaque")
        log(f"   - Total de vagas disponíveis: {total_vagas}", "info")
        log(f"   - Total de candidatos pendentes: {sum(len(c) for c in candidatos_por_turno.values())}", "info")
        log(f"   - Candidatos com reserva: {candidatos_com_reserva}", "info")
        log(f"   - Candidatos com atendimento SEM reserva (tratados como comuns): {candidatos_atendimento_sem_reserva}", "info")
        
        total_alocados = 0
        data_atual = datetime.now().strftime("%Y-%m-%d")
        hora_atual = datetime.now().strftime("%H:%M:%S")
        
        for turno in [TURNO_MANHA, TURNO_TARDE, TURNO_NOITE]:
            candidatos = candidatos_por_turno[turno]
            salas = salas_por_turno[turno]
            
            log(f"\n🔄 PROCESSANDO TURNO {NOMES_TURNOS[turno]}...", "destaque")
            log(f"   - Candidatos: {len(candidatos)}", "info")
            log(f"   - Salas: {len(salas)}", "info")
            log(f"   - Vagas: {sum(s['capacidade_total'] for s in salas)}", "info")
            
            candidatos_atendimento_lista = [c for c in candidatos if c[5] == 'SIM']
            candidatos_comuns_lista = [c for c in candidatos if c[5] != 'SIM']
            
            log(f"   - Com reserva: {len(candidatos_atendimento_lista)}", "info")
            log(f"   - Comuns (inclui atendimento sem reserva): {len(candidatos_comuns_lista)}", "info")
            
            atendimento_alocados = 0
            atendimento_sem_sala_reservada = 0
            
            for candidato in candidatos_atendimento_lista:
                tipo_atendimento = candidato[6] if len(candidato) > 6 else None
                alocado = False
                
                for sala in salas:
                    if sala['capacidade_restante'] > 0:
                        if tipo_atendimento and sala['tipo_reserva'] == tipo_atendimento:
                            carteira = _alocar_candidato(
                                conn, id_concurso, candidato, sala, 
                                data_atual, hora_atual, sala['ultima_carteira']
                            )
                            if carteira:
                                sala['capacidade_restante'] -= 1
                                sala['ultima_carteira'] = carteira
                                total_alocados += 1
                                atendimento_alocados += 1
                                alocado = True
                                break
                
                if not alocado:
                    atendimento_sem_sala_reservada += 1
                    for sala in salas:
                        if sala['capacidade_restante'] > 0 and not sala['tipo_reserva']:
                            carteira = _alocar_candidato(
                                conn, id_concurso, candidato, sala, 
                                data_atual, hora_atual, sala['ultima_carteira']
                            )
                            if carteira:
                                sala['capacidade_restante'] -= 1
                                sala['ultima_carteira'] = carteira
                                total_alocados += 1
                                atendimento_alocados += 1
                                alocado = True
                                break
            
            log(f"   ✅ Com reserva alocados: {atendimento_alocados}/{len(candidatos_atendimento_lista)}", "sucesso")
            if atendimento_sem_sala_reservada > 0:
                log(f"   ⚠️ Com reserva que usaram sala comum (sem vaga na reservada): {atendimento_sem_sala_reservada}", "aviso")
            
            comuns_alocados = 0
            for candidato in candidatos_comuns_lista:
                alocado = False
                
                for sala in salas:
                    if sala['capacidade_restante'] > 0 and not sala['tipo_reserva']:
                        carteira = _alocar_candidato(
                            conn, id_concurso, candidato, sala, 
                            data_atual, hora_atual, sala['ultima_carteira']
                        )
                        if carteira:
                            sala['capacidade_restante'] -= 1
                            sala['ultima_carteira'] = carteira
                            total_alocados += 1
                            comuns_alocados += 1
                            alocado = True
                            break
                
                if not alocado:
                    for sala in salas:
                        if sala['capacidade_restante'] > 0 and sala['tipo_reserva']:
                            carteira = _alocar_candidato(
                                conn, id_concurso, candidato, sala, 
                                data_atual, hora_atual, sala['ultima_carteira']
                            )
                            if carteira:
                                sala['capacidade_restante'] -= 1
                                sala['ultima_carteira'] = carteira
                                total_alocados += 1
                                comuns_alocados += 1
                                alocado = True
                                break
            
            log(f"   ✅ Comuns alocados: {comuns_alocados}/{len(candidatos_comuns_lista)}", "sucesso")
        
        conn.commit()
        nao_alocados = contar_total_candidatos_nao_alocados(conn, id_concurso)
        
        log(f"\n{'='*60}", "destaque")
        log(f"📊 RESUMO FINAL:", "destaque")
        log(f"   ✅ Total alocados: {total_alocados}", "sucesso")
        log(f"   ⚠️ Ainda não alocados: {nao_alocados}", "aviso" if nao_alocados > 0 else "sucesso")
        log(f"   ℹ️ Candidatos com atendimento SEM reserva (tratados como comuns): {candidatos_atendimento_sem_reserva}", "info")
        log(f"{'='*60}", "destaque")
        
        if total_alocados == 0:
            return False, "Nenhum candidato foi alocado!"
        
        if nao_alocados > 0:
            return True, f"{total_alocados} candidatos alocados! (Ainda restam {nao_alocados} candidatos sem alocação por falta de vagas)"
        
        return True, f"{total_alocados} candidatos alocados com sucesso!"
        
    except Exception as e:
        log(f"❌ Erro crítico: {str(e)}", "erro")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return False, f"Erro: {str(e)}"