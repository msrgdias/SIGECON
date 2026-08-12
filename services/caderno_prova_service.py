import fdb
from datetime import datetime

def listar_cursos_por_nivel(conn, id_concurso):
    """Lista os cursos agrupados por nível"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_CURSO,
            CODIGO,
            CURSO,
            NIVEL
        FROM CURSOS
        WHERE ID_CONCURSO = ?
        ORDER BY 
            CASE NIVEL
                WHEN 'FUNDAMENTAL' THEN 1
                WHEN 'MEDIO' THEN 2
                WHEN 'SUPERIOR' THEN 3
                WHEN 'SUPERIOR MAGISTERIO' THEN 4
                ELSE 5
            END,
            CURSO
    """, (id_concurso,))
    return cursor.fetchall()

def listar_provas_por_nivel(conn, id_concurso):
    """Lista as provas agrupadas por nível"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_CONCURSO_PROVA,
            PROVA,
            PESO,
            QUESTAO,
            INICIAL,
            FINAL,
            NIVEL
        FROM CONCURSO_PROVA
        WHERE ID_CONCURSO = ?
        ORDER BY 
            CASE NIVEL
                WHEN 'FUNDAMENTAL' THEN 1
                WHEN 'MEDIO' THEN 2
                WHEN 'SUPERIOR' THEN 3
                WHEN 'SUPERIOR MAGISTERIO' THEN 4
                ELSE 5
            END,
            INICIAL
    """, (id_concurso,))
    return cursor.fetchall()

def verificar_caderno_existente(conn, id_concurso, id_curso):
    """Verifica se já existe caderno de prova para o curso"""
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT COUNT(*) 
            FROM CADERNO_PROVA 
            WHERE ID_CONCURSO = ? AND ID_CADERNO = ?
        """, (id_concurso, id_curso))
        result = cursor.fetchone()
        return result[0] > 0 if result else False
    except Exception as e:
        print(f"Erro ao verificar caderno existente: {e}")
        return False

def verificar_existencia_cadernos(conn, id_concurso):
    """Verifica se existe algum caderno de prova gerado para o concurso"""
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT COUNT(*) 
            FROM CADERNO_PROVA 
            WHERE ID_CONCURSO = ?
        """, (id_concurso,))
        result = cursor.fetchone()
        print(f"Total de cadernos encontrados: {result[0] if result else 0}")
        return result[0] > 0 if result else False
    except Exception as e:
        print(f"Erro ao verificar existência de cadernos: {e}")
        return False

def limpar_caderno_prova(conn, id_concurso):
    """Remove todos os cadernos de prova do concurso"""
    cursor = conn.cursor()
    try:
        print(f"=== EXECUTANDO LIMPEZA NO SERVIÇO ===")
        print(f"ID Concurso: {id_concurso}")
        
        # Verificar antes
        cursor.execute("SELECT COUNT(*) FROM CADERNO_PROVA WHERE ID_CONCURSO = ?", (id_concurso,))
        antes = cursor.fetchone()[0]
        print(f"Registros antes da exclusão: {antes}")
        
        if antes == 0:
            print("Nenhum registro para excluir")
            return True
        
        # Executar DELETE
        cursor.execute("DELETE FROM CADERNO_PROVA WHERE ID_CONCURSO = ?", (id_concurso,))
        
        # Forçar commit
        conn.commit()
        
        # Verificar depois
        cursor.execute("SELECT COUNT(*) FROM CADERNO_PROVA WHERE ID_CONCURSO = ?", (id_concurso,))
        depois = cursor.fetchone()[0]
        print(f"Registros depois da exclusão: {depois}")
        
        # Verificar o rowcount
        print(f"Linhas afetadas: {cursor.rowcount}")
        
        return depois == 0
    except Exception as e:
        print(f"ERRO na limpeza: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return False

def gerar_caderno_prova(conn, id_concurso, cursos, provas):
    """Gera os cadernos de prova para todos os cursos"""
    cursor = conn.cursor()
    
    try:
        # Buscar próximo ID para CADERNO_PROVA
        cursor.execute("SELECT COALESCE(MAX(ID_CADERNO_PROVA), 0) FROM CADERNO_PROVA")
        next_id = cursor.fetchone()[0] + 1
        
        registros_inseridos = 0
        
        for curso in cursos:
            id_curso = curso[0]
            nivel_curso = curso[3]
            
            # Filtrar provas pelo nível do curso
            provas_do_nivel = [p for p in provas if p[6] == nivel_curso]
            
            for prova in provas_do_nivel:
                id_prova = prova[0]
                nome_prova = prova[1]
                peso = prova[2]
                qtd_questoes = prova[3]
                questao_inicial = prova[4]
                questao_final = prova[5]
                
                cursor.execute("""
                    INSERT INTO CADERNO_PROVA (
                        ID_CADERNO_PROVA,
                        ID_CONCURSO,
                        ID_CADERNO,
                        ID_CONCURSO_PROVA,
                        PROVA,
                        PONTUACAO,
                        VINCULAR,
                        ID_PROVA_VINCULO,
                        PROVA_VINCULO,
                        TIPO,
                        ID_GABARITO,
                        QUANT_QUESTOES,
                        QUESTAO_INICIAL,
                        QUESTAO_FINAL,
                        PESO
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    next_id,
                    id_concurso,
                    id_curso,
                    id_prova,
                    nome_prova,
                    None,  # PONTUACAO
                    None,  # VINCULAR
                    None,  # ID_PROVA_VINCULO
                    None,  # PROVA_VINCULO
                    None,  # TIPO
                    None,  # ID_GABARITO
                    int(qtd_questoes) if qtd_questoes else 0,
                    int(questao_inicial) if questao_inicial else 0,
                    int(questao_final) if questao_final else 0,
                    float(peso) if peso else 0
                ))
                next_id += 1
                registros_inseridos += 1
        
        conn.commit()
        print(f"Total de registros inseridos: {registros_inseridos}")
        return registros_inseridos
    except Exception as e:
        print(f"Erro ao gerar cadernos: {e}")
        conn.rollback()
        return 0