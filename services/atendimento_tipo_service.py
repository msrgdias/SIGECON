import fdb
from datetime import datetime

def listar_tipos_atendimento(conn, id_concurso):
    """Lista todos os tipos de atendimento especial do concurso"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_ATENDIMENTO_ESPECIAL,
            DESCRICAO,
            RESERVAR
        FROM ATENDIMENTO_ESPECIAL_TIPOS
        WHERE ID_CONCURSO = ?
        ORDER BY DESCRICAO
    """, (id_concurso,))
    return cursor.fetchall()

def buscar_tipo_atendimento(conn, id_tipo, id_concurso):
    """Busca um tipo de atendimento especial específico"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_ATENDIMENTO_ESPECIAL,
            DESCRICAO,
            RESERVAR
        FROM ATENDIMENTO_ESPECIAL_TIPOS
        WHERE ID_ATENDIMENTO_ESPECIAL = ? AND ID_CONCURSO = ?
    """, (id_tipo, id_concurso))
    return cursor.fetchone()

def salvar_tipo_atendimento(conn, id_concurso, dados):
    """Salva ou atualiza um tipo de atendimento especial"""
    cursor = conn.cursor()
    
    if dados.get('id_tipo'):
        # Atualizar existente
        cursor.execute("""
            UPDATE ATENDIMENTO_ESPECIAL_TIPOS 
            SET DESCRICAO = ?, RESERVAR = ?
            WHERE ID_ATENDIMENTO_ESPECIAL = ? AND ID_CONCURSO = ?
        """, (dados['descricao'].upper(), dados.get('reservar', 'NÃO'), dados['id_tipo'], id_concurso))
    else:
        # Buscar próximo ID
        cursor.execute("SELECT COALESCE(MAX(ID_ATENDIMENTO_ESPECIAL), 0) + 1 FROM ATENDIMENTO_ESPECIAL_TIPOS")
        novo_id = cursor.fetchone()[0]
        
        # Inserir novo
        cursor.execute("""
            INSERT INTO ATENDIMENTO_ESPECIAL_TIPOS (ID_ATENDIMENTO_ESPECIAL, ID_CONCURSO, DESCRICAO, RESERVAR)
            VALUES (?, ?, ?, ?)
        """, (novo_id, id_concurso, dados['descricao'].upper(), dados.get('reservar', 'NÃO')))
    
    conn.commit()
    return True

def excluir_tipo_atendimento(conn, id_tipo, id_concurso):
    """Exclui um tipo de atendimento especial"""
    cursor = conn.cursor()
    cursor.execute("""
        DELETE FROM ATENDIMENTO_ESPECIAL_TIPOS 
        WHERE ID_ATENDIMENTO_ESPECIAL = ? AND ID_CONCURSO = ?
    """, (id_tipo, id_concurso))
    conn.commit()
    return True

def obter_id_concurso(conn):
    """Obtém o ID do concurso atual"""
    cursor = conn.cursor()
    cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
    result = cursor.fetchone()
    return result[0] if result else 1