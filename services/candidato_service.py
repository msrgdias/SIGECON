from services.db import get_connection

def listar_candidatos_db_paginado(conn, pagina=1, por_pagina=50, filtro_nome="", filtro_cargo=""):
    """Lista candidatos com paginação para Firebird 2.5 usando FIRST/SKIP"""
    cursor = conn.cursor()
    skip = (pagina - 1) * por_pagina
    
    query = """
        SELECT FIRST ? SKIP ? 
               ci.ID_INSC, ci.NOME, ci.TELEFONE, ci.CELULAR, 
               ci.EMAIL, ci.CARTAO_INSC, ci.CPF, 
               COALESCE(c.CURSO, 'Sem cargo') as CARGO,
               ci.SEXO, ci.DATANASC, ci.RG_NUMERO, 
               ci.DEFICIENCIA, ci.NESSECIDADE
        FROM CANDIDATO_INSCRICAO ci
        LEFT JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        WHERE 1=1
    """
    params = [por_pagina, skip]
    
    if filtro_nome:
        query += " AND UPPER(ci.NOME) LIKE ?"
        params.append(f"%{filtro_nome.upper()}%")
    
    if filtro_cargo and filtro_cargo != "TODOS":
        query += " AND COALESCE(c.CURSO, 'Sem cargo') = ?"
        params.append(filtro_cargo)
    
    query += " ORDER BY ci.ID_INSC"
    
    cursor.execute(query, params)
    return cursor.fetchall()

def contar_candidatos(conn, filtro_nome="", filtro_cargo=""):
    """Conta o total de candidatos para os filtros"""
    cursor = conn.cursor()
    query = """
        SELECT COUNT(*)
        FROM CANDIDATO_INSCRICAO ci
        LEFT JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        WHERE 1=1
    """
    params = []
    
    if filtro_nome:
        query += " AND UPPER(ci.NOME) LIKE ?"
        params.append(f"%{filtro_nome.upper()}%")
    
    if filtro_cargo and filtro_cargo != "TODOS":
        query += " AND COALESCE(c.CURSO, 'Sem cargo') = ?"
        params.append(filtro_cargo)
    
    cursor.execute(query, params)
    return cursor.fetchone()[0]

def listar_cargos_para_candidato(conn):
    """Lista os cargos disponíveis"""
    cursor = conn.cursor()
    cursor.execute("SELECT ID_CURSO, CURSO FROM CURSOS ORDER BY CURSO")
    return cursor.fetchall()

def listar_candidatos_db(conn):
    """Lista todos os candidatos (sem paginação)"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ci.ID_INSC, ci.NOME, ci.TELEFONE, ci.CELULAR, 
               ci.EMAIL, ci.CARTAO_INSC, ci.CPF, 
               COALESCE(c.CURSO, 'Sem cargo') as CARGO,
               ci.SEXO, ci.DATANASC, ci.RG_NUMERO, 
               ci.DEFICIENCIA, ci.NESSECIDADE
        FROM CANDIDATO_INSCRICAO ci
        LEFT JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        ORDER BY ci.ID_INSC
    """)
    return cursor.fetchall()

def atualizar_candidato(conn, id_insc, nome, telefone, celular, email, cartao_insc, cpf, id_curso,
                        sexo, datanasc, rg_numero, deficiencia, necessidade):
    """Atualiza os dados de um candidato"""
    try:
        cursor = conn.cursor()
        print(f"=== ATUALIZANDO CANDIDATO ===")
        print(f"ID: {id_insc}")
        print(f"Nome: {nome}")
        
        cursor.execute("""
            UPDATE CANDIDATO_INSCRICAO 
            SET NOME = ?, TELEFONE = ?, CELULAR = ?, EMAIL = ?, 
                CARTAO_INSC = ?, CPF = ?, ID_CURSO = ?,
                SEXO = ?, DATANASC = ?, RG_NUMERO = ?,
                DEFICIENCIA = ?, NESSECIDADE = ?
            WHERE ID_INSC = ?
        """, (nome, telefone, celular, email, cartao_insc, cpf, id_curso,
              sexo, datanasc, rg_numero, deficiencia, necessidade, id_insc))
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro ao atualizar candidato: {e}")
        return False