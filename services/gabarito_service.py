import fdb
from datetime import datetime

def listar_cursos_para_gabarito(conn, id_concurso):
    """Lista cursos disponíveis para cadastro de gabarito"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_CURSO,
            CURSO,
            CODIGO
        FROM CURSOS
        WHERE ID_CONCURSO = ?
        ORDER BY CURSO
    """, (id_concurso,))
    return cursor.fetchall()

def verificar_gabarito_existente(conn, id_curso):
    """Verifica se já existe gabarito cadastrado para o curso"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) 
        FROM CONCURSO_GABARITO 
        WHERE ID_GABARITO = ?
    """, (id_curso,))
    count = cursor.fetchone()[0]
    return count > 0

def buscar_gabarito_existente(conn, id_curso):
    """Busca o gabarito existente para o curso"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT GABARITO
        FROM CONCURSO_GABARITO 
        WHERE ID_GABARITO = ?
    """, (id_curso,))
    result = cursor.fetchone()
    
    if result and result[0]:
        gabarito = result[0]
        tamanho = len(gabarito)
        return gabarito, tamanho
    
    return None, 0

def salvar_gabarito(conn, id_curso, curso_nome, gabarito, id_concurso, num_questoes):
    """Salva o gabarito do curso - ID_GABARITO = ID_CURSO"""
    cursor = conn.cursor()
    
    # Verificar se já existe
    cursor.execute("""
        SELECT ID_GABARITO 
        FROM CONCURSO_GABARITO 
        WHERE ID_GABARITO = ?
    """, (id_curso,))
    exists = cursor.fetchone()
    
    data_atual = datetime.now().date()
    hora_atual = datetime.now().time()
    
    if exists:
        # Atualizar existente
        cursor.execute("""
            UPDATE CONCURSO_GABARITO 
            SET DESCRICAO = ?,
                ID_CONCURSO = ?,
                GABARITO = ?,
                DATA = ?,
                HORA = ?
            WHERE ID_GABARITO = ?
        """, (curso_nome, id_concurso, gabarito, data_atual, hora_atual, id_curso))
    else:
        # Inserir novo usando o ID_CURSO como ID_GABARITO
        cursor.execute("""
            INSERT INTO CONCURSO_GABARITO (
                ID_GABARITO, 
                DESCRICAO, 
                ID_CONCURSO, 
                GABARITO, 
                DATA, 
                HORA
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (id_curso, curso_nome, id_concurso, gabarito, data_atual, hora_atual))
    
    conn.commit()
    return True

def excluir_gabarito(conn, id_curso):
    """Exclui o gabarito do curso"""
    cursor = conn.cursor()
    cursor.execute("""
        DELETE FROM CONCURSO_GABARITO 
        WHERE ID_GABARITO = ?
    """, (id_curso,))
    conn.commit()
    return True

def listar_gabaritos_salvos(conn, id_concurso):
    """Lista todos os gabaritos salvos"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            cg.ID_GABARITO,
            cg.DESCRICAO,
            cg.GABARITO,
            cg.DATA,
            cg.HORA
        FROM CONCURSO_GABARITO cg
        WHERE cg.ID_CONCURSO = ?
        ORDER BY cg.DESCRICAO
    """, (id_concurso,))
    return cursor.fetchall()