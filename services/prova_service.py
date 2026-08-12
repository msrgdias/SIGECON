import fdb
from datetime import datetime

def listar_provas(conn, id_concurso):
    """Lista todas as provas do concurso ordenadas por nível e questão inicial"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_CONCURSO_PROVA,
            PROVA,
            TIPO,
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
            CAST(INICIAL AS INTEGER)
    """, (id_concurso,))
    return cursor.fetchall()

def listar_niveis_provas(conn, id_concurso):
    """Lista níveis distintos das provas"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT NIVEL
        FROM CONCURSO_PROVA
        WHERE ID_CONCURSO = ? AND NIVEL IS NOT NULL
        ORDER BY 
            CASE NIVEL
                WHEN 'FUNDAMENTAL' THEN 1
                WHEN 'MEDIO' THEN 2
                WHEN 'SUPERIOR' THEN 3
                WHEN 'SUPERIOR MAGISTERIO' THEN 4
                ELSE 5
            END
    """, (id_concurso,))
    return cursor.fetchall()

def buscar_prova(conn, id_prova):
    """Busca uma prova específica"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_CONCURSO_PROVA,
            PROVA,
            TIPO,
            PESO,
            QUESTAO,
            INICIAL,
            FINAL,
            NIVEL
        FROM CONCURSO_PROVA
        WHERE ID_CONCURSO_PROVA = ?
    """, (id_prova,))
    return cursor.fetchone()

def salvar_prova(conn, id_concurso, dados):
    """Salva ou atualiza uma prova"""
    cursor = conn.cursor()
    
    if dados.get('id_prova'):
        cursor.execute("""
            UPDATE CONCURSO_PROVA 
            SET PROVA = ?,
                TIPO = ?,
                PESO = ?,
                QUESTAO = ?,
                INICIAL = ?,
                FINAL = ?,
                NIVEL = ?
            WHERE ID_CONCURSO_PROVA = ? AND ID_CONCURSO = ?
        """, (
            dados['prova'],
            dados['tipo'],
            dados['peso'],
            dados['questao'],
            dados['inicial'],
            dados['final'],
            dados['nivel'],
            dados['id_prova'],
            id_concurso
        ))
    else:
        cursor.execute("SELECT COALESCE(MAX(ID_CONCURSO_PROVA), 0) + 1 FROM CONCURSO_PROVA")
        novo_id = cursor.fetchone()[0]
        
        cursor.execute("""
            INSERT INTO CONCURSO_PROVA (
                ID_CONCURSO_PROVA,
                ID_CONCURSO,
                PROVA,
                TIPO,
                PESO,
                QUESTAO,
                INICIAL,
                FINAL,
                NIVEL
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            novo_id,
            id_concurso,
            dados['prova'],
            dados['tipo'],
            dados['peso'],
            dados['questao'],
            dados['inicial'],
            dados['final'],
            dados['nivel']
        ))
    
    conn.commit()
    return True

def excluir_prova(conn, id_prova, id_concurso):
    """Exclui uma prova"""
    cursor = conn.cursor()
    cursor.execute("""
        DELETE FROM CONCURSO_PROVA 
        WHERE ID_CONCURSO_PROVA = ? AND ID_CONCURSO = ?
    """, (id_prova, id_concurso))
    conn.commit()
    return True