def listar_cargos_db(conn):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID_CURSO, CURSO, NUMERO_VAGAS, COTA_INCLUSAO, 
               OBJETIVA, PRATICA, TITULOS, NIVEL, CURSOTCE
        FROM CURSOS 
        ORDER BY ID_CURSO
    """)
    resultados = cursor.fetchall()
    
    # Converter os campos para booleano
    cargos = []
    for row in resultados:
        cargo = list(row)
        # Converter OBJETIVA, PRATICA, TITULOS para booleano
        def to_bool(valor):
            if valor is None:
                return False
            if isinstance(valor, bool):
                return valor
            if isinstance(valor, str):
                return valor.upper() in ['SIM', 'S', 'TRUE', '1', 'T']
            if isinstance(valor, int):
                return valor == 1
            return False
        
        cargo[4] = to_bool(cargo[4])  # OBJETIVA
        cargo[5] = to_bool(cargo[5])  # PRATICA
        cargo[6] = to_bool(cargo[6])  # TITULOS
        cargos.append(tuple(cargo))
    
    return cargos


def atualizar_cargo(conn, id_curso, curso, numero_vagas, cota_inclusao, 
                    objetiva, pratica, titulos, nivel, cursotce=""):
    try:
        cursor = conn.cursor()
        
        # Converter booleanos para string 'SIM'/'NÃO' para o banco
        def to_sim_nao(valor):
            return 'SIM' if valor else 'NÃO'
        
        objetiva_str = to_sim_nao(objetiva)
        pratica_str = to_sim_nao(pratica)
        titulos_str = to_sim_nao(titulos)
        
        print(f"=== ATUALIZANDO CARGO ===")
        print(f"ID: {id_curso}")
        print(f"Curso: {curso}")
        print(f"CURSOTCE: {cursotce}")
        print(f"Objetiva: {objetiva_str}, Pratica: {pratica_str}, Titulos: {titulos_str}")
        
        cursor.execute("""
            UPDATE CURSOS 
            SET CURSO = ?, NUMERO_VAGAS = ?, COTA_INCLUSAO = ?, 
                OBJETIVA = ?, PRATICA = ?, TITULOS = ?, NIVEL = ?, CURSOTCE = ?
            WHERE ID_CURSO = ?
        """, (curso, numero_vagas, cota_inclusao, objetiva_str, pratica_str, titulos_str, nivel, cursotce, id_curso))
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro ao atualizar cargo: {e}")
        return False