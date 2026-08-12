# services/redistribuicao_service.py
from datetime import datetime
import threading

def listar_candidatos_nao_alocados(conn, id_concurso):
    """
    Lista todos os candidatos que ainda não foram alocados
    """
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            ci.ID_INSC,
            ci.NOME,
            ci.CPF,
            ci.ID_CURSO,
            c.CURSO,
            c.NIVEL,
            CASE 
                WHEN ae.STATUS = 'SIM' AND aet.RESERVAR = 'SIM' THEN ae.DEFICIENCIA
                ELSE NULL
            END as TIPO_ATENDIMENTO
        FROM CANDIDATO_INSCRICAO ci
        INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        LEFT JOIN ATENDIMENTO_ESPECIAL ae ON ci.ID_INSC = ae.ID_INSC AND ae.ID_CONCURSO = ?
        LEFT JOIN ATENDIMENTO_ESPECIAL_TIPOS aet ON ae.DEFICIENCIA = aet.DESCRICAO AND aet.ID_CONCURSO = ?
        LEFT JOIN CANDIDATO_CARTAO_INSC cci ON ci.ID_INSC = cci.ID_INSCRICAO AND cci.ID_CONCURSO = ?
        WHERE c.ID_CONCURSO = ?
            AND cci.ID_INSCRICAO IS NULL
        ORDER BY ci.NOME
    """, (id_concurso, id_concurso, id_concurso, id_concurso))
    
    resultados = cursor.fetchall()
    
    print(f"🔍 Encontrados {len(resultados)} candidatos não alocados")
    
    candidatos = []
    for row in resultados:
        candidatos.append({
            'id_insc': row[0],
            'nome': row[1] or "Não informado",
            'cpf': row[2] or "Não informado",
            'id_curso': row[3],
            'curso': row[4] or "Não informado",
            'nivel': row[5] or "Não informado",
            'tipo_atendimento': row[6]
        })
    
    return candidatos


def listar_setores_com_vagas(conn, id_concurso):
    """
    Lista todos os setores e salas com vagas disponíveis
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            s.ID_SETOR,
            s.CODIGO as SETOR_CODIGO,
            s.DESCRICAO as SETOR_DESCRICAO,
            s.CIDADE,
            s.ID_GRUPO_DISTRIBUICAO as TURNO,
            sl.ID_SALA,
            sl.REFERENCIA as SALA_REF,
            sl.QUANT_CARTEIRA as CAPACIDADE_TOTAL,
            sl.TIPO_RESERVA,
            COALESCE(
                (SELECT COUNT(*) 
                 FROM CANDIDATO_CARTAO_INSC cci 
                 WHERE cci.ID_SETOR = s.ID_SETOR 
                   AND cci.ID_SALA = sl.ID_SALA 
                   AND cci.ID_CONCURSO = ?),
                0
            ) as OCUPADAS,
            sl.QUANT_CARTEIRA - COALESCE(
                (SELECT COUNT(*) 
                 FROM CANDIDATO_CARTAO_INSC cci 
                 WHERE cci.ID_SETOR = s.ID_SETOR 
                   AND cci.ID_SALA = sl.ID_SALA 
                   AND cci.ID_CONCURSO = ?),
                0
            ) as VAGAS_DISPONIVEIS
        FROM CONCURSO_SETOR s
        INNER JOIN CONCURSO_SETOR_SALAS sl ON s.ID_SETOR = sl.ID_SETOR
        WHERE s.ID_CONCURSO = ?
            AND sl.QUANT_CARTEIRA > 0
            AND sl.QUANT_CARTEIRA - COALESCE(
                (SELECT COUNT(*) 
                 FROM CANDIDATO_CARTAO_INSC cci 
                 WHERE cci.ID_SETOR = s.ID_SETOR 
                   AND cci.ID_SALA = sl.ID_SALA 
                   AND cci.ID_CONCURSO = ?),
                0
            ) > 0
        ORDER BY s.CODIGO, s.DESCRICAO, sl.REFERENCIA
    """, (id_concurso, id_concurso, id_concurso, id_concurso))
    
    resultados = cursor.fetchall()
    
    setores = {}
    for row in resultados:
        id_setor = row[0]
        if id_setor not in setores:
            setores[id_setor] = {
                'id_setor': id_setor,
                'codigo': row[1],
                'descricao': row[2],
                'cidade': row[3],
                'turno': row[4],
                'salas': []
            }
        
        setores[id_setor]['salas'].append({
            'id_sala': row[5],
            'referencia': row[6],
            'capacidade_total': row[7],
            'tipo_reserva': row[8],
            'ocupadas': row[9],
            'vagas_disponiveis': row[10]
        })
    
    return list(setores.values())


def redistribuir_candidatos(conn, id_concurso, alocacoes, callback_log=None):
    """
    Redistribui candidatos específicos para setores/salas específicos
    
    Retorna: (sucesso, mensagem, detalhes_alocacao)
    onde detalhes_alocacao é uma lista de dicionários com informações de cada alocação
    """
    def log(msg, tipo="info"):
        print(msg)
        if callback_log:
            callback_log(msg, tipo)
    
    try:
        cursor = conn.cursor()
        data_atual = datetime.now().strftime("%Y-%m-%d")
        hora_atual = datetime.now().strftime("%H:%M:%S")
        
        log("=" * 60, "destaque")
        log("🚀 INICIANDO REDISTRIBUIÇÃO DE CANDIDATOS", "destaque")
        log(f"📋 Total de candidatos a alocar: {len(alocacoes)}", "info")
        log("=" * 60, "destaque")
        
        if not alocacoes:
            log("⚠️ Nenhum candidato selecionado para alocação", "aviso")
            return True, "Nenhum candidato para alocar", []
        
        # Verificar vagas disponíveis antes de alocar
        for alocacao in alocacoes:
            cursor.execute("""
                SELECT 
                    sl.QUANT_CARTEIRA - COALESCE(
                        (SELECT COUNT(*) 
                         FROM CANDIDATO_CARTAO_INSC cci 
                         WHERE cci.ID_SETOR = ? 
                           AND cci.ID_SALA = ? 
                           AND cci.ID_CONCURSO = ?),
                        0
                    ) as VAGAS_DISPONIVEIS
                FROM CONCURSO_SETOR_SALAS sl
                WHERE sl.ID_SETOR = ? AND sl.ID_SALA = ?
            """, (alocacao['id_setor'], alocacao['id_sala'], id_concurso, 
                  alocacao['id_setor'], alocacao['id_sala']))
            
            vagas = cursor.fetchone()
            if not vagas or vagas[0] <= 0:
                return False, f"Sem vagas disponíveis na sala {alocacao['id_sala']}", []
        
        # Buscar informações das salas
        salas_info = {}
        for alocacao in alocacoes:
            key = f"{alocacao['id_setor']}_{alocacao['id_sala']}"
            if key not in salas_info:
                cursor.execute("""
                    SELECT 
                        s.CODIGO as SETOR_CODIGO,
                        s.DESCRICAO as SETOR_DESCRICAO,
                        s.CIDADE,
                        sl.REFERENCIA as SALA_REF,
                        COALESCE(
                            (SELECT MAX(CAST(CARTEIRA AS INTEGER))
                             FROM CANDIDATO_CARTAO_INSC 
                             WHERE ID_SETOR = ? AND ID_SALA = ?),
                            0
                        ) as ULTIMA_CARTEIRA
                    FROM CONCURSO_SETOR s
                    INNER JOIN CONCURSO_SETOR_SALAS sl ON s.ID_SETOR = sl.ID_SETOR
                    WHERE s.ID_SETOR = ? AND sl.ID_SALA = ?
                """, (alocacao['id_setor'], alocacao['id_sala'],
                      alocacao['id_setor'], alocacao['id_sala']))
                
                info = cursor.fetchone()
                if info:
                    salas_info[key] = {
                        'setor_codigo': info[0],
                        'setor_descricao': info[1],
                        'cidade': info[2],
                        'sala_ref': info[3],
                        'ultima_carteira': info[4] or 0
                    }
        
        # Função para obter próximo ID do cartão
        def get_proximo_id_cartao():
            cursor.execute("SELECT COALESCE(MAX(ID_CARTAO), 0) + 1 FROM CANDIDATO_CARTAO_INSC")
            return cursor.fetchone()[0]
        
        # Função para alocar um candidato e retornar detalhes
        def alocar_candidato(candidato, id_setor, id_sala):
            key = f"{id_setor}_{id_sala}"
            sala_info = salas_info.get(key)
            if not sala_info:
                return False, "Sala não encontrada", None
            
            # Próxima carteira
            sala_info['ultima_carteira'] += 1
            carteira_num = sala_info['ultima_carteira']
            carteira_formatada = f"{carteira_num:03d}"
            
            # Gerar número de inscrição
            num_insc = f"{sala_info['setor_codigo']}{sala_info['sala_ref']}{carteira_formatada}"
            
            # Inserir na tabela CANDIDATO_CARTAO_INSC
            proximo_id = get_proximo_id_cartao()
            cursor.execute("""
                INSERT INTO CANDIDATO_CARTAO_INSC 
                (ID_CARTAO, ID_CONCURSO, ID_INSCRICAO, ID_SETOR, ID_SALA, 
                 CIDADE, SETOR, SALA, CARTEIRA, NUM_INSC, DATA, HORA)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (proximo_id, id_concurso, candidato['id_insc'], id_setor, id_sala,
                  sala_info['cidade'], sala_info['setor_codigo'], sala_info['sala_ref'], 
                  carteira_formatada, num_insc, data_atual, hora_atual))
            
            # Atualizar a tabela CANDIDATO_INSCRICAO
            cursor.execute("""
                UPDATE CANDIDATO_INSCRICAO 
                SET CARTAO_INSC = ?, SALA = ?, CADEIRA = ?, LOCALDEPROVA = ?
                WHERE ID_INSC = ?
            """, (num_insc, sala_info['sala_ref'], carteira_formatada, id_setor, candidato['id_insc']))
            
            # Retornar detalhes da alocação
            detalhes = {
                'nome': candidato['nome'],
                'id_insc': candidato['id_insc'],
                'num_insc': num_insc,
                'setor_codigo': sala_info['setor_codigo'],
                'setor_descricao': sala_info['setor_descricao'],
                'sala_ref': sala_info['sala_ref'],
                'carteira': carteira_formatada,
                'cidade': sala_info['cidade']
            }
            
            return True, f"Candidato {candidato['nome']} alocado na sala {sala_info['sala_ref']} - Carteira {carteira_formatada}", detalhes
        
        # Alocar cada candidato
        alocados = 0
        erros = []
        detalhes_alocacao = []
        
        for idx, alocacao in enumerate(alocacoes):
            candidato = alocacao.get('candidato', {})
            id_setor = alocacao['id_setor']
            id_sala = alocacao['id_sala']
            
            log(f"🔄 Alocando {idx+1}/{len(alocacoes)}: {candidato.get('nome', 'N/A')}", "info")
            
            sucesso, mensagem, detalhes = alocar_candidato(candidato, id_setor, id_sala)
            
            if sucesso:
                alocados += 1
                detalhes_alocacao.append(detalhes)
                log(f"   ✅ {mensagem}", "sucesso")
            else:
                erros.append(f"Candidato {candidato.get('nome', 'N/A')}: {mensagem}")
                log(f"   ❌ {mensagem}", "erro")
        
        # Commit
        conn.commit()
        
        log("=" * 60, "destaque")
        log(f"📊 RESULTADO DA REDISTRIBUIÇÃO:", "destaque")
        log(f"   ✅ Alocados com sucesso: {alocados}", "sucesso")
        if erros:
            log(f"   ❌ Falhas: {len(erros)}", "erro")
            for erro in erros:
                log(f"      - {erro}", "erro")
        log("=" * 60, "destaque")
        
        if alocados == 0:
            return False, "Nenhum candidato foi alocado!", []
        
        # Construir mensagem com detalhes
        mensagem_detalhada = f"{alocados} candidato(s) alocado(s) com sucesso!\n\n"
        for detalhe in detalhes_alocacao:
            mensagem_detalhada += (
                f"📌 {detalhe['nome']}\n"
                f"   Inscrição: {detalhe['num_insc']}\n"
                f"   Setor: {detalhe['setor_codigo']} - {detalhe['setor_descricao']}\n"
                f"   Sala: {detalhe['sala_ref']} | Carteira: {detalhe['carteira']}\n\n"
            )
        
        if erros:
            mensagem_detalhada += f"⚠️ {len(erros)} falha(s) ocorreram. Verifique os logs."
        
        return True, mensagem_detalhada, detalhes_alocacao
        
    except Exception as e:
        log(f"❌ Erro crítico: {str(e)}", "erro")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return False, f"Erro: {str(e)}", []