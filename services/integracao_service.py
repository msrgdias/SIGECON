import traceback


def listar_cargos_com_provas_adicionais(conn, id_concurso):
    """Lista os cargos que possuem prova prática ou títulos"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_CURSO,
            CURSO,
            NIVEL,
            NUMERO_VAGAS,
            COTA_INCLUSAO,
            PRATICA,
            TITULOS
        FROM CURSOS
        WHERE ID_CONCURSO = ?
        AND (PRATICA IN ('SIM', 'True', 'true', '1') OR TITULOS IN ('SIM', 'True', 'true', '1'))
        ORDER BY NIVEL, CURSO
    """, (id_concurso,))
    
    resultados = cursor.fetchall()
    
    cargos = []
    for row in resultados:
        pratica = row[5] in ['SIM', 'True', 'true', '1', 1, True]
        titulos = row[6] in ['SIM', 'True', 'true', '1', 1, True]
        
        cargos.append({
            'id_curso': row[0],
            'curso': row[1],
            'nivel': row[2] or "N/A",
            'num_vagas': row[3] or 0,
            'cota_inclusao': row[4] or 0,
            'pratica': pratica,
            'titulos': titulos
        })
    
    return cargos


def buscar_candidatos_por_cargo(conn, id_concurso, id_curso):
    """Busca os candidatos de um cargo com suas notas e status PCD"""
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            ci.ID_INSC,
            ci.NOME,
            ci.CPF,
            lc.NOTAOBJETIVA as NOTA_TOTAL,
            CASE WHEN d.ID_INSC IS NOT NULL THEN 1 ELSE 0 END as PCD
        FROM CANDIDATO_INSCRICAO ci
        INNER JOIN LISTAGEM_CANDIDATOS lc ON lc.ID_INSC = ci.ID_INSC AND lc.ID_CONCURSO = ci.ID_CONCURSO
        LEFT JOIN DEFICIENCIA d ON d.ID_INSC = ci.ID_INSC AND d.STATUS = 'SIM'
        WHERE ci.ID_CONCURSO = ? AND ci.ID_CURSO = ?
        ORDER BY lc.NOTAOBJETIVA DESC, lc.POSICAO
    """, (id_concurso, id_curso))
    
    resultados = cursor.fetchall()
    
    candidatos = []
    for row in resultados:
        candidatos.append({
            'id_insc': row[0],
            'nome': row[1],
            'cpf': row[2],
            'nota_total': row[3] or 0,
            'pcd': row[4] == 1
        })
    
    return candidatos


def atualizar_candidato_prova(conn, id_insc, tem_pratica, tem_titulos):
    """Atualiza o candidato marcando prova prática e/ou títulos"""
    try:
        cursor = conn.cursor()
        
        updates = []
        
        if tem_pratica:
            updates.append("PROVA_PRATICA = 'T'")
        if tem_titulos:
            updates.append("PROVA_TITULO = 'T'")
        
        if not updates:
            return True
        
        query = f"""
            UPDATE candidato_inscricao
            SET {', '.join(updates)}
            WHERE ID_INSC = ?
        """
        
        cursor.execute(query, (id_insc,))
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro ao atualizar candidato {id_insc}: {e}")
        traceback.print_exc()
        conn.rollback()
        return False


def limpar_candidatos_prova(conn, id_insc, tem_pratica=True, tem_titulos=True):
    """Limpa a marcação de prova prática e títulos do candidato"""
    try:
        cursor = conn.cursor()
        
        updates = []
        
        if tem_pratica:
            updates.append("PROVA_PRATICA = 'F'")
        if tem_titulos:
            updates.append("PROVA_TITULO = 'F'")
        
        if not updates:
            return True
        
        query = f"""
            UPDATE candidato_inscricao
            SET {', '.join(updates)}
            WHERE ID_INSC = ?
        """
        
        cursor.execute(query, (id_insc,))
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro ao limpar candidato {id_insc}: {e}")
        traceback.print_exc()
        conn.rollback()
        return False


def limpar_todos_candidatos_por_cargo(conn, id_concurso, id_curso, tem_pratica=True, tem_titulos=True):
    """Limpa a marcação de todos os candidatos de um cargo"""
    try:
        cursor = conn.cursor()
        
        updates = []
        
        if tem_pratica:
            updates.append("PROVA_PRATICA = 'F'")
        if tem_titulos:
            updates.append("PROVA_TITULO = 'F'")
        
        if not updates:
            return 0
        
        query = f"""
            UPDATE candidato_inscricao
            SET {', '.join(updates)}
            WHERE ID_CONCURSO = ? AND ID_CURSO = ?
        """
        
        cursor.execute(query, (id_concurso, id_curso))
        conn.commit()
        return cursor.rowcount
    except Exception as e:
        print(f"Erro ao limpar candidatos do cargo {id_curso}: {e}")
        traceback.print_exc()
        conn.rollback()
        return 0