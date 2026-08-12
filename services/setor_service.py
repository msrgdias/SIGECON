def listar_setores(conn):
    """Lista todos os setores do concurso incluindo total de carteiras por setor"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            s.ID_SETOR, 
            s.CODIGO, 
            s.DESCRICAO, 
            s.ENDERECO, 
            s.CIDADE, 
            s.UF, 
            s.QUANT_SALA,
            s.ID_GRUPO_DISTRIBUICAO,
            COALESCE(SUM(sl.QUANT_CARTEIRA), 0) as TOTAL_CARTEIRAS
        FROM CONCURSO_SETOR s
        LEFT JOIN CONCURSO_SETOR_SALAS sl ON s.ID_SETOR = sl.ID_SETOR
        GROUP BY 
            s.ID_SETOR, 
            s.CODIGO, 
            s.DESCRICAO, 
            s.ENDERECO, 
            s.CIDADE, 
            s.UF, 
            s.QUANT_SALA,
            s.ID_GRUPO_DISTRIBUICAO
        ORDER BY s.ID_SETOR
    """)
    return cursor.fetchall()


def listar_salas_por_setor(conn, id_setor):
    """Lista todas as salas de um setor"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID_SALA, SEQUENCIAL, DESCRICAO, REFERENCIA, 
               LOCALIZACAO, QUANT_CARTEIRA, RESERVAR, TIPO_RESERVA
        FROM CONCURSO_SETOR_SALAS 
        WHERE ID_SETOR = ?
        ORDER BY SEQUENCIAL
    """, (id_setor,))
    return cursor.fetchall()


def obter_setor_por_id(conn, id_setor):
    """Obtém um setor pelo ID com todos os campos (sem FAX)"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID_SETOR, CODIGO, DESCRICAO, ENDERECO, NUMERO, 
               BAIRRO, COMPLEMENTO, CIDADE, UF, CEP, 
               FONE1, FONE2, DIRETOR, QUANT_SALA, ID_GRUPO_DISTRIBUICAO
        FROM CONCURSO_SETOR 
        WHERE ID_SETOR = ?
    """, (id_setor,))
    result = cursor.fetchone()
    if result:
        return result
    return None


def obter_sala_por_id(conn, id_sala):
    """Obtém uma sala pelo ID"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID_SALA, ID_SETOR, SEQUENCIAL, DESCRICAO, REFERENCIA, 
               LOCALIZACAO, QUANT_CARTEIRA, RESERVAR, TIPO_RESERVA
        FROM CONCURSO_SETOR_SALAS 
        WHERE ID_SALA = ?
    """, (id_sala,))
    return cursor.fetchone()


def obter_id_concurso_atual(conn):
    """Obtém o ID do concurso atual da tabela CONCURSO"""
    cursor = conn.cursor()
    cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
    result = cursor.fetchone()
    if result:
        return result[0]
    return 1


def formatar_referencia(sequencial):
    """Formata a referência com 2 dígitos (01, 02, 03, ...)"""
    return f"{sequencial:02d}"


def recriar_salas_do_setor(conn, id_setor, nova_quantidade, id_concurso):
    """Remove todas as salas de um setor e recria com a nova quantidade"""
    try:
        cursor = conn.cursor()
        
        print(f"Recriando salas do setor {id_setor} para {nova_quantidade} salas")
        
        cursor.execute("DELETE FROM CONCURSO_SETOR_SALAS WHERE ID_SETOR = ?", (id_setor,))
        print(f"Salas antigas removidas")
        
        if nova_quantidade and nova_quantidade > 0:
            cursor.execute("SELECT COALESCE(MAX(ID_SALA), 0) FROM CONCURSO_SETOR_SALAS")
            max_sala_id = cursor.fetchone()[0]
            
            for i in range(1, nova_quantidade + 1):
                next_sala_id = max_sala_id + i
                sequencial = i
                descricao_sala = f"SALA {sequencial:02d}"
                referencia_sala = formatar_referencia(sequencial)
                
                cursor.execute("""
                    INSERT INTO CONCURSO_SETOR_SALAS 
                    (ID_SALA, ID_CONCURSO, ID_SETOR, SEQUENCIAL, DESCRICAO, REFERENCIA, 
                     LOCALIZACAO, QUANT_CARTEIRA, RESERVAR, TIPO_RESERVA)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (next_sala_id, id_concurso, id_setor, sequencial, descricao_sala, 
                      referencia_sala, "", 0, "NÃO", ""))
                print(f"Sala {sequencial} criada para o setor {id_setor}")
        
        cursor.execute("UPDATE CONCURSO_SETOR SET QUANT_SALA = ? WHERE ID_SETOR = ?", (nova_quantidade, id_setor))
        
        conn.commit()
        print(f"✅ Setor {id_setor} recriado com {nova_quantidade} sala(s)")
        return True
    except Exception as e:
        print(f"❌ Erro ao recriar salas do setor: {e}")
        conn.rollback()
        return False


def adicionar_setor(conn, id_concurso, codigo, descricao, endereco, numero, 
                    bairro, complemento, cidade, uf, cep, fone1, fone2, diretor, quant_sala, turno):
    """Adiciona um novo setor - usa o id_concurso passado (sem FAX)"""
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT COALESCE(MAX(ID_SETOR), 0) + 1 FROM CONCURSO_SETOR")
        next_id = cursor.fetchone()[0]
        
        print(f"Adicionando setor com ID_CONCURSO: {id_concurso}, TURNO: {turno}")
        
        cursor.execute("""
            INSERT INTO CONCURSO_SETOR 
            (ID_SETOR, ID_CONCURSO, CODIGO, DESCRICAO, ENDERECO, NUMERO, 
             BAIRRO, COMPLEMENTO, CIDADE, UF, CEP, 
             FONE1, FONE2, DIRETOR, QUANT_SALA, ID_GRUPO_DISTRIBUICAO)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (next_id, id_concurso, codigo, descricao, endereco, numero, 
              bairro, complemento, cidade, uf, cep, 
              fone1, fone2, diretor, quant_sala, turno))
        
        if quant_sala and quant_sala > 0:
            cursor.execute("SELECT COALESCE(MAX(ID_SALA), 0) FROM CONCURSO_SETOR_SALAS")
            max_sala_id = cursor.fetchone()[0]
            
            for i in range(1, quant_sala + 1):
                next_sala_id = max_sala_id + i
                sequencial = i
                descricao_sala = f"SALA {sequencial:02d}"
                referencia_sala = formatar_referencia(sequencial)
                
                cursor.execute("""
                    INSERT INTO CONCURSO_SETOR_SALAS 
                    (ID_SALA, ID_CONCURSO, ID_SETOR, SEQUENCIAL, DESCRICAO, REFERENCIA, 
                     LOCALIZACAO, QUANT_CARTEIRA, RESERVAR, TIPO_RESERVA)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (next_sala_id, id_concurso, next_id, sequencial, descricao_sala, 
                      referencia_sala, "", 0, "NÃO", ""))
                print(f"Sala {sequencial} criada para o setor {next_id}")
        
        conn.commit()
        return next_id
    except Exception as e:
        print(f"Erro ao adicionar setor: {e}")
        conn.rollback()
        return None


def atualizar_setor(conn, id_setor, codigo, descricao, endereco, numero, 
                    bairro, complemento, cidade, uf, cep, fone1, fone2, diretor, quant_sala, turno):
    """Atualiza um setor existente (sem recriar salas)"""
    try:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE CONCURSO_SETOR 
            SET CODIGO = ?, DESCRICAO = ?, ENDERECO = ?, NUMERO = ?, 
                BAIRRO = ?, COMPLEMENTO = ?, CIDADE = ?, UF = ?, CEP = ?, 
                FONE1 = ?, FONE2 = ?, DIRETOR = ?, QUANT_SALA = ?, ID_GRUPO_DISTRIBUICAO = ?
            WHERE ID_SETOR = ?
        """, (codigo, descricao, endereco, numero, 
              bairro, complemento, cidade, uf, cep, 
              fone1, fone2, diretor, quant_sala, turno, id_setor))
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro ao atualizar setor: {e}")
        conn.rollback()
        return False


def atualizar_setor_com_recriacao(conn, id_setor, codigo, descricao, endereco, numero, 
                                   bairro, complemento, cidade, uf, cep, fone1, fone2, 
                                   diretor, quant_sala, turno, id_concurso):
    """Atualiza um setor e recria as salas se a quantidade mudar"""
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT QUANT_SALA FROM CONCURSO_SETOR WHERE ID_SETOR = ?", (id_setor,))
        result = cursor.fetchone()
        quantidade_anterior = result[0] if result else 0
        
        print(f"Quantidade anterior: {quantidade_anterior}, Nova quantidade: {quant_sala}, Turno: {turno}")
        
        sucesso = atualizar_setor(conn, id_setor, codigo, descricao, endereco, numero,
                                  bairro, complemento, cidade, uf, cep, fone1, fone2,
                                  diretor, quant_sala, turno)
        
        if not sucesso:
            return False
        
        if quant_sala != quantidade_anterior:
            print(f"Quantidade de salas alterada. Recriando salas...")
            return recriar_salas_do_setor(conn, id_setor, quant_sala, id_concurso)
        
        return True
    except Exception as e:
        print(f"Erro ao atualizar setor com recriação: {e}")
        conn.rollback()
        return False


def excluir_setor(conn, id_setor):
    """Exclui um setor e suas salas"""
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM CONCURSO_SETOR_SALAS WHERE ID_SETOR = ?", (id_setor,))
        cursor.execute("DELETE FROM CONCURSO_SETOR WHERE ID_SETOR = ?", (id_setor,))
        conn.commit()
        print(f"Setor {id_setor} excluído com sucesso!")
        return True
    except Exception as e:
        print(f"Erro ao excluir setor {id_setor}: {e}")
        conn.rollback()
        return False


def adicionar_sala(conn, id_concurso, id_setor, sequencial, descricao, referencia, 
                   localizacao, quant_carteira, reservar, tipo_reserva):
    """Adiciona uma nova sala"""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COALESCE(MAX(ID_SALA), 0) + 1 FROM CONCURSO_SETOR_SALAS")
        next_id = cursor.fetchone()[0]
        
        cursor.execute("""
            INSERT INTO CONCURSO_SETOR_SALAS 
            (ID_SALA, ID_CONCURSO, ID_SETOR, SEQUENCIAL, DESCRICAO, REFERENCIA, 
             LOCALIZACAO, QUANT_CARTEIRA, RESERVAR, TIPO_RESERVA)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (next_id, id_concurso, id_setor, sequencial, descricao, referencia, 
              localizacao, quant_carteira, reservar, tipo_reserva))
        conn.commit()
        return next_id
    except Exception as e:
        print(f"Erro ao adicionar sala: {e}")
        conn.rollback()
        return None


def atualizar_sala(conn, id_sala, sequencial, descricao, referencia, 
                   localizacao, quant_carteira, reservar, tipo_reserva):
    """Atualiza uma sala existente"""
    try:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE CONCURSO_SETOR_SALAS 
            SET SEQUENCIAL = ?, DESCRICAO = ?, REFERENCIA = ?, 
                LOCALIZACAO = ?, QUANT_CARTEIRA = ?, 
                RESERVAR = ?, TIPO_RESERVA = ?
            WHERE ID_SALA = ?
        """, (sequencial, descricao, referencia, 
              localizacao, quant_carteira, reservar, tipo_reserva, id_sala))
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro ao atualizar sala: {e}")
        conn.rollback()
        return False


def excluir_sala(conn, id_sala):
    """Exclui uma sala e atualiza a quantidade do setor"""
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT ID_SETOR FROM CONCURSO_SETOR_SALAS WHERE ID_SALA = ?", (id_sala,))
        result = cursor.fetchone()
        if not result:
            return False
        id_setor = result[0]
        
        cursor.execute("DELETE FROM CONCURSO_SETOR_SALAS WHERE ID_SALA = ?", (id_sala,))
        
        cursor.execute("SELECT COUNT(*) FROM CONCURSO_SETOR_SALAS WHERE ID_SETOR = ?", (id_setor,))
        nova_quantidade = cursor.fetchone()[0]
        cursor.execute("UPDATE CONCURSO_SETOR SET QUANT_SALA = ? WHERE ID_SETOR = ?", (nova_quantidade, id_setor))
        
        conn.commit()
        print(f"Sala {id_sala} excluída. Setor {id_setor} agora tem {nova_quantidade} sala(s)")
        return True
    except Exception as e:
        print(f"Erro ao excluir sala {id_sala}: {e}")
        conn.rollback()
        return False
    
def listar_tipos_atendimento_para_reserva(conn, id_concurso):
    """Lista os tipos de atendimento especial cadastrados para reserva"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID_ATENDIMENTO_ESPECIAL, DESCRICAO
        FROM ATENDIMENTO_ESPECIAL_TIPOS
        WHERE ID_CONCURSO = ?
        ORDER BY DESCRICAO
    """, (id_concurso,))
    return cursor.fetchall()