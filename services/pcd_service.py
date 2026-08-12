def listar_cargos_com_cota_pcd(conn):
    """Lista cargos que possuem cota_inclusao > 0"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID_CURSO, CURSO, NUMERO_VAGAS, COTA_INCLUSAO
        FROM CURSOS 
        WHERE COTA_INCLUSAO > 0
        ORDER BY CURSO
    """)
    return cursor.fetchall()


def obter_id_concurso(conn):
    """Obtém o ID do concurso atual"""
    cursor = conn.cursor()
    cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
    result = cursor.fetchone()
    return result[0] if result else 1


def listar_candidatos_pcd_por_cargo(conn, id_curso, id_concurso):
    """Lista candidatos que solicitaram PCD para um cargo específico"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ci.ID_INSC, ci.NOME, ci.CPF, ci.DEFICIENCIA, 
               ci.NESSECIDADE, ci.ID_CURSO, d.STATUS as STATUS_DEF
        FROM CANDIDATO_INSCRICAO ci
        LEFT JOIN DEFICIENCIA d ON ci.ID_INSC = d.ID_INSC AND d.ID_CONCURSO = ?
        WHERE ci.ID_CURSO = ? 
          AND (ci.DEFICIENCIA = 'Desejo concorrer às vagas destinadas a candidatos com deficiência' 
               OR ci.DEFICIENCIA = 'SIM' OR ci.DEFICIENCIA = 'NAO')
        ORDER BY ci.NOME
    """, (id_concurso, id_curso))
    return cursor.fetchall()


def atualizar_status_pcd(conn, id_insc, id_concurso, cpf, id_curso, status, deficiencia, necessidade):
    """Atualiza ou insere o status do candidato PCD"""
    try:
        cursor = conn.cursor()
        
        print(f"Processando candidato {id_insc} - ID_CONCURSO: {id_concurso}")
        
        # Verificar se já existe registro na tabela DEFICIENCIA
        cursor.execute("""
            SELECT ID_INSC FROM DEFICIENCIA 
            WHERE ID_INSC = ? AND ID_CONCURSO = ?
        """, (id_insc, id_concurso))
        
        existente = cursor.fetchone()
        
        if existente:
            # Atualizar registro existente
            cursor.execute("""
                UPDATE DEFICIENCIA 
                SET STATUS = ?, DEFICIENCIA = ?, NECESSIDADE = ?, ID_CURSO = ?
                WHERE ID_INSC = ? AND ID_CONCURSO = ?
            """, (status, deficiencia, necessidade, id_curso, id_insc, id_concurso))
            print(f"Registro DEFICIENCIA atualizado para candidato {id_insc}")
        else:
            # Inserir novo registro
            cursor.execute("""
                INSERT INTO DEFICIENCIA (ID_INSC, ID_CONCURSO, ID_CPF, ID_CURSO, DEFICIENCIA, NECESSIDADE, STATUS)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (id_insc, id_concurso, cpf, id_curso, deficiencia, necessidade, status))
            print(f"Registro DEFICIENCIA inserido para candidato {id_insc}")
        
        # Atualizar campo DEFICIENCIA na tabela CANDIDATO_INSCRICAO
        if status == "SIM":
            novo_status_deficiencia = "SIM"
        else:
            novo_status_deficiencia = "NAO"
        
        cursor.execute("""
            UPDATE CANDIDATO_INSCRICAO 
            SET DEFICIENCIA = ?
            WHERE ID_INSC = ?
        """, (novo_status_deficiencia, id_insc))
        
        conn.commit()
        print(f"Candidato {id_insc} atualizado: DEFICIENCIA={novo_status_deficiencia}, STATUS_DEF={status}")
        return True
        
    except Exception as e:
        print(f"Erro ao atualizar status PCD: {e}")
        conn.rollback()
        return False
    
def obter_resumo_avaliacoes_pcd(conn, id_concurso):
    """Obtém o resumo geral de avaliações PCD do concurso"""
    cursor = conn.cursor()
    
    # Contar deferidos e indeferidos na tabela DEFICIENCIA
    cursor.execute("""
        SELECT 
            COUNT(CASE WHEN STATUS = 'SIM' THEN 1 END) as DEFERIDOS,
            COUNT(CASE WHEN STATUS = 'NAO' THEN 1 END) as INDEFERIDOS
        FROM DEFICIENCIA
        WHERE ID_CONCURSO = ?
    """, (id_concurso,))
    result = cursor.fetchone()
    deferidos = result[0] if result[0] else 0
    indeferidos = result[1] if result[1] else 0
    
    # Contar total de candidatos que solicitaram vaga PCD
    cursor.execute("""
        SELECT COUNT(*)
        FROM DEFICIENCIA
        WHERE (DEFICIENCIA = 'Desejo concorrer às vagas destinadas a candidatos com deficiência' 
               OR DEFICIENCIA = 'SIM' OR DEFICIENCIA = 'NAO')
    """)
    total_candidatos = cursor.fetchone()[0]
    
    # Calcular pendentes
    pendentes = total_candidatos - (deferidos + indeferidos)
    
    return {
        'deferidos': deferidos,
        'indeferidos': indeferidos,
        'pendentes': pendentes if pendentes > 0 else 0,
        'total': total_candidatos
    }