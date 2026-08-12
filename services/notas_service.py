# services/notas_service.py
import re

def extrair_id_concurso(titulo_concurso):
    """Extrai o ID do concurso do título"""
    if not titulo_concurso:
        return None
    
    if str(titulo_concurso).isdigit():
        return int(titulo_concurso)
    
    match = re.match(r'^(\d+)\s*[-–]\s*', str(titulo_concurso))
    if match:
        return int(match.group(1))
    
    return None


def is_valor_verdadeiro(valor):
    """Verifica se o valor representa verdadeiro (True, T, SIM, 1, S)"""
    if valor is None:
        return False
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)):
        return valor == 1
    valor_str = str(valor).upper().strip()
    return valor_str in ('TRUE', 'T', 'SIM', 'S', '1', 'YES', 'Y')


def buscar_cargos_por_tipo_nota(conn, id_concurso, tipo_nota):
    """
    Busca cargos que têm o tipo de nota selecionado
    """
    cursor = conn.cursor()
    
    print(f"=== BUSCANDO CARGOS PARA TIPO: {tipo_nota} ===")
    print(f"ID do concurso: {id_concurso}")
    
    if tipo_nota == "PRATICA":
        query = """
            SELECT ID_CURSO, CURSO, NIVEL, NUMERO_VAGAS, COTA_INCLUSAO
            FROM CURSOS
            WHERE ID_CONCURSO = ? 
            AND UPPER(TRIM(PRATICA)) IN ('T', 'TRUE', 'S', 'SIM', '1', 'Y', 'YES')
            ORDER BY NIVEL, CURSO
        """
        cursor.execute(query, (id_concurso,))
    elif tipo_nota == "TITULOS":
        query = """
            SELECT ID_CURSO, CURSO, NIVEL, NUMERO_VAGAS, COTA_INCLUSAO
            FROM CURSOS
            WHERE ID_CONCURSO = ? 
            AND UPPER(TRIM(TITULOS)) IN ('T', 'TRUE', 'S', 'SIM', '1', 'Y', 'YES')
            ORDER BY NIVEL, CURSO
        """
        cursor.execute(query, (id_concurso,))
    else:  # AMBOS
        query = """
            SELECT ID_CURSO, CURSO, NIVEL, NUMERO_VAGAS, COTA_INCLUSAO
            FROM CURSOS
            WHERE ID_CONCURSO = ? 
            AND (
                UPPER(TRIM(PRATICA)) IN ('T', 'TRUE', 'S', 'SIM', '1', 'Y', 'YES')
                OR UPPER(TRIM(TITULOS)) IN ('T', 'TRUE', 'S', 'SIM', '1', 'Y', 'YES')
            )
            ORDER BY NIVEL, CURSO
        """
        cursor.execute(query, (id_concurso,))
    
    resultados = cursor.fetchall()
    
    cargos = []
    for row in resultados:
        cargo = {
            'id_curso': row[0],
            'curso': row[1],
            'nivel': row[2] or "N/A",
            'num_vagas': row[3] if len(row) > 3 else 0,
            'cota_inclusao': row[4] if len(row) > 4 else 0
        }
        cargos.append(cargo)
        print(f"DEBUG - Cargo encontrado: {cargo['curso']} (ID: {cargo['id_curso']}, Vagas: {cargo['num_vagas']})")
    
    print(f"DEBUG - Total cargos para {tipo_nota}: {len(cargos)}")
    return cargos


def buscar_candidatos_para_digitacao(conn, id_concurso, id_curso, tipo_nota):
    """
    Busca candidatos que precisam ter notas digitadas
    """
    cursor = conn.cursor()
    
    print(f"DEBUG - Buscando candidatos para cargo ID {id_curso}, tipo {tipo_nota}")
    
    if tipo_nota == "PRATICA":
        query = """
            SELECT 
                ci.ID_INSC,
                ci.NOME,
                ci.CPF,
                COALESCE(lc.NOTAOBJETIVA, 0) as NOTAOBJETIVA,
                COALESCE(lc.NOTAPRATICA, 0) as NOTAPRATICA,
                lc.SEQUENCIAL,
                lc.OBS
            FROM CANDIDATO_INSCRICAO ci
            LEFT JOIN LISTAGEM_CANDIDATOS lc ON lc.ID_INSC = ci.ID_INSC AND lc.ID_CONCURSO = ci.ID_CONCURSO
            WHERE ci.ID_CONCURSO = ? 
            AND ci.ID_CURSO = ?
            AND UPPER(TRIM(ci.PROVA_PRATICA)) IN ('T', 'TRUE', 'S', 'SIM', '1', 'Y', 'YES')
            ORDER BY lc.SEQUENCIAL
        """
        cursor.execute(query, (id_concurso, id_curso))
        
        resultados = cursor.fetchall()
        candidatos = []
        for row in resultados:
            candidato = {
                'id_insc': row[0],
                'nome': row[1],
                'cpf': row[2],
                'nota_objetiva': float(row[3]) if row[3] else 0,
                'nota_atual': float(row[4]) if row[4] else 0,
                'sequencial': row[5] if row[5] else 0,
                'pcd': row[6] == 'PCD' if row[6] else False
            }
            candidatos.append(candidato)
            print(f"DEBUG - Candidato encontrado: {candidato['nome']} - Sequencial: {candidato['sequencial']}")
            
    elif tipo_nota == "TITULOS":
        query = """
            SELECT 
                ci.ID_INSC,
                ci.NOME,
                ci.CPF,
                COALESCE(lc.NOTAOBJETIVA, 0) as NOTAOBJETIVA,
                COALESCE(lc.NOTATITULOS, 0) as NOTATITULOS,
                lc.SEQUENCIAL,
                lc.OBS
            FROM CANDIDATO_INSCRICAO ci
            LEFT JOIN LISTAGEM_CANDIDATOS lc ON lc.ID_INSC = ci.ID_INSC AND lc.ID_CONCURSO = ci.ID_CONCURSO
            WHERE ci.ID_CONCURSO = ? 
            AND ci.ID_CURSO = ?
            AND UPPER(TRIM(ci.PROVA_TITULO)) IN ('T', 'TRUE', 'S', 'SIM', '1', 'Y', 'YES')
            ORDER BY lc.SEQUENCIAL
        """
        cursor.execute(query, (id_concurso, id_curso))
        
        resultados = cursor.fetchall()
        candidatos = []
        for row in resultados:
            candidato = {
                'id_insc': row[0],
                'nome': row[1],
                'cpf': row[2],
                'nota_objetiva': float(row[3]) if row[3] else 0,
                'nota_atual': float(row[4]) if row[4] else 0,
                'sequencial': row[5] if row[5] else 0,
                'pcd': row[6] == 'PCD' if row[6] else False
            }
            candidatos.append(candidato)
            print(f"DEBUG - Candidato encontrado: {candidato['nome']} - Sequencial: {candidato['sequencial']}")
            
    else:  # AMBOS
        query = """
            SELECT 
                ci.ID_INSC,
                ci.NOME,
                ci.CPF,
                COALESCE(lc.NOTAOBJETIVA, 0) as NOTAOBJETIVA,
                COALESCE(lc.NOTAPRATICA, 0) as NOTAPRATICA,
                COALESCE(lc.NOTATITULOS, 0) as NOTATITULOS,
                ci.PROVA_PRATICA,
                ci.PROVA_TITULO,
                lc.SEQUENCIAL,
                lc.OBS
            FROM CANDIDATO_INSCRICAO ci
            LEFT JOIN LISTAGEM_CANDIDATOS lc ON lc.ID_INSC = ci.ID_INSC AND lc.ID_CONCURSO = ci.ID_CONCURSO
            WHERE ci.ID_CONCURSO = ? 
            AND ci.ID_CURSO = ?
            AND (
                UPPER(TRIM(ci.PROVA_PRATICA)) IN ('T', 'TRUE', 'S', 'SIM', '1', 'Y', 'YES')
                OR UPPER(TRIM(ci.PROVA_TITULO)) IN ('T', 'TRUE', 'S', 'SIM', '1', 'Y', 'YES')
            )
            ORDER BY lc.SEQUENCIAL
        """
        cursor.execute(query, (id_concurso, id_curso))
        
        resultados = cursor.fetchall()
        candidatos = []
        for row in resultados:
            candidato = {
                'id_insc': row[0],
                'nome': row[1],
                'cpf': row[2],
                'nota_objetiva': float(row[3]) if row[3] else 0,
                'nota_pratica': float(row[4]) if row[4] else 0,
                'nota_titulos': float(row[5]) if row[5] else 0,
                'tem_pratica': is_valor_verdadeiro(row[6]),
                'tem_titulos': is_valor_verdadeiro(row[7]),
                'sequencial': row[8] if row[8] else 0,
                'pcd': row[9] == 'PCD' if row[9] else False
            }
            candidatos.append(candidato)
            print(f"DEBUG - Candidato encontrado: {candidato['nome']} - Sequencial: {candidato['sequencial']}")
    
    print(f"DEBUG - Total candidatos encontrados: {len(candidatos)}")
    return candidatos


def salvar_nota_pratica(conn, id_insc, valor):
    """Salva a nota prática no banco"""
    try:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE LISTAGEM_CANDIDATOS 
            SET NOTAPRATICA = ?
            WHERE ID_INSC = ?
        """, (valor, id_insc))
        conn.commit()
        print(f"✅ DB - Nota Prática salva para inscrição {id_insc}: {valor}")
        return True
    except Exception as e:
        print(f"❌ DB - Erro ao salvar nota prática: {e}")
        conn.rollback()
        return False


def salvar_nota_titulos(conn, id_insc, valor):
    """Salva a nota de títulos no banco"""
    try:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE LISTAGEM_CANDIDATOS 
            SET NOTATITULOS = ?
            WHERE ID_INSC = ?
        """, (valor, id_insc))
        conn.commit()
        print(f"✅ DB - Nota Títulos salva para inscrição {id_insc}: {valor}")
        return True
    except Exception as e:
        print(f"❌ DB - Erro ao salvar nota títulos: {e}")
        conn.rollback()
        return False


def salvar_eliminado(conn, id_insc, eliminado):
    """
    Salva o status de eliminado no banco
    Usando o campo STATUS da tabela LISTAGEM_CANDIDATOS
    """
    try:
        cursor = conn.cursor()
        
        if eliminado:
            cursor.execute("""
                UPDATE LISTAGEM_CANDIDATOS 
                SET STATUS = ?, SITUACAO = ?
                WHERE ID_INSC = ?
            """, ('ELIMINADO', 'ELIMINADO', id_insc))
        else:
            cursor.execute("""
                UPDATE LISTAGEM_CANDIDATOS 
                SET STATUS = NULL, SITUACAO = NULL
                WHERE ID_INSC = ?
            """, (id_insc,))
        
        conn.commit()
        print(f"✅ DB - Eliminado salvo para inscrição {id_insc}: {eliminado}")
        return True
    except Exception as e:
        print(f"❌ DB - Erro ao salvar eliminado: {e}")
        conn.rollback()
        return False


def recalcular_posicoes(conn, id_concurso, id_curso, tipo_nota=None):
    """
    Recalcula as posições dos candidatos com base na MEDIA_GERAL
    Critérios de desempate por tipo de nota:
    
    PRATICA:
    1. Maior média geral
    2. Maior nota prática (se houver)
    3. Menor sequencial
    
    TITULOS:
    1. Maior média geral
    2. Menor sequencial
    """
    print(f"\n{'='*60}")
    print(f"📊 RECÁLCULO DE CLASSIFICAÇÃO")
    print(f"   ID Concurso: {id_concurso}")
    print(f"   ID Curso: {id_curso}")
    print(f"   Tipo Nota: {tipo_nota if tipo_nota else 'GERAL'}")
    print(f"{'='*60}")
    
    cursor = conn.cursor()
    
    # Buscar informações do cargo
    cursor.execute("""
        SELECT NUMERO_VAGAS, COTA_INCLUSAO
        FROM CURSOS
        WHERE ID_CURSO = ? AND ID_CONCURSO = ?
    """, (id_curso, id_concurso))
    
    cargo_info = cursor.fetchone()
    
    if not cargo_info:
        print(f"❌ ERRO: Cargo não encontrado!")
        return 0
    
    num_vagas_ampla = cargo_info[0] if cargo_info[0] else 0
    num_vagas_pcd = cargo_info[1] if cargo_info[1] else 0
    
    print(f"   Vagas Ampla: {num_vagas_ampla}")
    print(f"   Vagas PCD: {num_vagas_pcd}")
    
    # Buscar todos os candidatos com todas as notas
    cursor.execute("""
        SELECT 
            lc.ID_INSC,
            COALESCE(lc.NOTAOBJETIVA, 0) + COALESCE(lc.NOTAPRATICA, 0) + COALESCE(lc.NOTATITULOS, 0) as MEDIA_GERAL,
            COALESCE(lc.NOTAOBJETIVA, 0) as NOTA_OBJETIVA,
            COALESCE(lc.NOTAPRATICA, 0) as NOTA_PRATICA,
            COALESCE(lc.NOTATITULOS, 0) as NOTA_TITULOS,
            ci.NOME,
            lc.SEQUENCIAL,
            lc.STATUS,
            lc.OBS
        FROM LISTAGEM_CANDIDATOS lc
        INNER JOIN CANDIDATO_INSCRICAO ci ON ci.ID_INSC = lc.ID_INSC
        WHERE lc.ID_CONCURSO = ? AND ci.ID_CURSO = ?
    """, (id_concurso, id_curso))
    
    candidatos = cursor.fetchall()
    
    if not candidatos:
        print("❌ Nenhum candidato encontrado!")
        return 0
    
    print(f"   Total de candidatos: {len(candidatos)}")
    
    # Separar candidatos
    nao_eliminados_ampla = []
    nao_eliminados_pcd = []
    eliminados = []
    
    for row in candidatos:
        id_insc = row[0]
        media_geral = float(row[1]) if row[1] else 0
        nota_objetiva = float(row[2]) if row[2] else 0
        nota_pratica = float(row[3]) if row[3] else 0
        nota_titulos = float(row[4]) if row[4] else 0
        nome = row[5]
        sequencial = row[6] if row[6] else 0
        status = row[7] if row[7] else ""
        pcd = row[8] == 'PCD' if row[8] else False
        
        candidato = {
            'id_insc': id_insc,
            'media_geral': media_geral,
            'nota_objetiva': nota_objetiva,
            'nota_pratica': nota_pratica,
            'nota_titulos': nota_titulos,
            'nome': nome,
            'sequencial': sequencial,
            'status': status,
            'pcd': pcd
        }
        
        if status == 'ELIMINADO':
            eliminados.append(candidato)
        else:
            if pcd:
                nao_eliminados_pcd.append(candidato)
            else:
                nao_eliminados_ampla.append(candidato)
    
    # =========================================================
    # CRITÉRIOS DE DESEMPATE POR TIPO DE NOTA
    # =========================================================
    def ordenar_candidatos_pratica(lista):
        """
        Ordena candidatos para PROVA PRÁTICA:
        1. Maior média geral
        2. Maior nota prática (se houver)
        3. Menor sequencial
        """
        return sorted(lista, key=lambda x: (
            -x['media_geral'],      # 1º: maior média
            -x['nota_pratica'],     # 2º: maior nota prática
            x['sequencial']         # 3º: menor sequencial
        ))
    
    def ordenar_candidatos_titulos(lista):
        """
        Ordena candidatos para PROVA DE TÍTULOS:
        1. Maior média geral
        2. Menor sequencial
        """
        return sorted(lista, key=lambda x: (
            -x['media_geral'],      # 1º: maior média
            x['sequencial']         # 2º: menor sequencial
        ))
    
    # Aplicar ordenação conforme o tipo
    if tipo_nota == "PRATICA":
        print("   📌 Usando critérios para PROVA PRÁTICA:")
        print("      1. Maior média geral")
        print("      2. Maior nota prática")
        print("      3. Menor sequencial")
        nao_eliminados_ampla = ordenar_candidatos_pratica(nao_eliminados_ampla)
        nao_eliminados_pcd = ordenar_candidatos_pratica(nao_eliminados_pcd)
    elif tipo_nota == "TITULOS":
        print("   📌 Usando critérios para PROVA DE TÍTULOS:")
        print("      1. Maior média geral")
        print("      2. Menor sequencial")
        nao_eliminados_ampla = ordenar_candidatos_titulos(nao_eliminados_ampla)
        nao_eliminados_pcd = ordenar_candidatos_titulos(nao_eliminados_pcd)
    else:  # AMBOS ou GERAL
        print("   📌 Usando critérios padrão:")
        print("      1. Maior média geral")
        print("      2. Maior nota prática")
        print("      3. Maior nota títulos")
        print("      4. Menor sequencial")
        nao_eliminados_ampla = sorted(nao_eliminados_ampla, key=lambda x: (
            -x['media_geral'],
            -x['nota_pratica'],
            -x['nota_titulos'],
            x['sequencial']
        ))
        nao_eliminados_pcd = sorted(nao_eliminados_pcd, key=lambda x: (
            -x['media_geral'],
            -x['nota_pratica'],
            -x['nota_titulos'],
            x['sequencial']
        ))
    
    print(f"\n   Não eliminados Ampla: {len(nao_eliminados_ampla)}")
    print(f"   Não eliminados PCD: {len(nao_eliminados_pcd)}")
    print(f"   Eliminados: {len(eliminados)}")
    
    # Separar aprovados
    aprovados_ampla = nao_eliminados_ampla[:num_vagas_ampla]
    aprovados_pcd = nao_eliminados_pcd[:num_vagas_pcd]
    
    print(f"   Aprovados Ampla: {len(aprovados_ampla)}")
    print(f"   Aprovados PCD: {len(aprovados_pcd)}")
    
    # Combinar ordenados
    todos_ordenados = aprovados_ampla + aprovados_pcd + nao_eliminados_ampla[num_vagas_ampla:] + nao_eliminados_pcd[num_vagas_pcd:] + eliminados
    
    print(f"\n   Ordem final:")
    for posicao, candidato in enumerate(todos_ordenados, 1):
        if candidato in aprovados_ampla or candidato in aprovados_pcd:
            status = "APROVADO"
        elif candidato in eliminados:
            status = "ELIMINADO"
        else:
            status = "CLASSIFICADO"
        
        # Mostrar informações de desempate
        detalhes = f"Média: {candidato['media_geral']:.2f}"
        if tipo_nota == "PRATICA" and candidato['nota_pratica'] > 0:
            detalhes += f" | Prática: {candidato['nota_pratica']:.2f}"
        if tipo_nota == "AMBOS" and candidato['nota_pratica'] > 0:
            detalhes += f" | Prática: {candidato['nota_pratica']:.2f}"
        if tipo_nota == "AMBOS" and candidato['nota_titulos'] > 0:
            detalhes += f" | Títulos: {candidato['nota_titulos']:.2f}"
        
        print(f"   {posicao}. {candidato['nome'][:40]} - {detalhes} - {status}")
    
    # Atualizar banco
    for posicao, candidato in enumerate(todos_ordenados, 1):
        if candidato in aprovados_ampla or candidato in aprovados_pcd:
            cursor.execute("""
                UPDATE LISTAGEM_CANDIDATOS 
                SET POSICAO = ?, MEDIA_GERAL = ?, STATUS = ?
                WHERE ID_CONCURSO = ? AND ID_INSC = ?
            """, (posicao, candidato['media_geral'], 'APROVADO', id_concurso, candidato['id_insc']))
        elif candidato in eliminados:
            cursor.execute("""
                UPDATE LISTAGEM_CANDIDATOS 
                SET POSICAO = ?, MEDIA_GERAL = ?
                WHERE ID_CONCURSO = ? AND ID_INSC = ?
            """, (posicao, candidato['media_geral'], id_concurso, candidato['id_insc']))
        else:
            cursor.execute("""
                UPDATE LISTAGEM_CANDIDATOS 
                SET POSICAO = ?, MEDIA_GERAL = ?, STATUS = ?
                WHERE ID_CONCURSO = ? AND ID_INSC = ?
            """, (posicao, candidato['media_geral'], 'CLASSIFICADO', id_concurso, candidato['id_insc']))
    
    conn.commit()
    
    print(f"\n✅ RECÁLCULO CONCLUÍDO!")
    print(f"   Total processado: {len(todos_ordenados)}")
    print(f"{'='*60}\n")
    
    return len(todos_ordenados)