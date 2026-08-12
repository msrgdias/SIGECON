import fdb
from datetime import datetime, date
import traceback
import time
import unicodedata


def normalizar_texto(texto):
    """
    Normaliza o texto removendo acentos e convertendo para maiúsculo
    """
    if not texto:
        return ""
    texto = unicodedata.normalize('NFKD', texto.upper())
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    return texto.strip()


def obter_nota_corte(conn, id_concurso):
    """
    Obtém a nota de corte do concurso da tabela CONCURSO
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT PONTO_CORTE 
        FROM CONCURSO 
        WHERE ID_CONCURSO = ?
    """, (id_concurso,))
    
    resultado = cursor.fetchone()
    if resultado and resultado[0] is not None:
        return float(resultado[0])
    else:
        # Valor padrão caso não tenha nota de corte configurada
        return 50.0


def listar_niveis_do_concurso(conn, id_concurso):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT cp.NIVEL
        FROM CONCURSO_PROVA cp
        WHERE cp.ID_CONCURSO = ? AND cp.NIVEL IS NOT NULL AND cp.NIVEL != ''
        ORDER BY cp.NIVEL
    """, (id_concurso,))
    return [row[0] for row in cursor.fetchall()]


def listar_provas_do_concurso(conn, id_concurso, nivel=None):
    cursor = conn.cursor()
    if nivel:
        cursor.execute("""
            SELECT cp.ID_CONCURSO_PROVA, cp.PROVA, cp.TIPO
            FROM CONCURSO_PROVA cp
            WHERE cp.ID_CONCURSO = ? AND cp.NIVEL = ?
            ORDER BY cp.PROVA
        """, (id_concurso, nivel))
    else:
        cursor.execute("""
            SELECT cp.ID_CONCURSO_PROVA, cp.PROVA, cp.TIPO
            FROM CONCURSO_PROVA cp
            WHERE cp.ID_CONCURSO = ?
            ORDER BY cp.NIVEL, cp.PROVA
        """, (id_concurso,))
    return cursor.fetchall()


def obter_criterios_por_nivel(conn, id_concurso, nivel):
    """Obtém os critérios de desempate para um nível específico"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID_CRITERIO, ORDEM, ID_PROVA, CRITERIO
        FROM CONCURSO_CRITERIO_DESEMPATE
        WHERE ID_CONCURSO = ? AND NIVEL = ?
        ORDER BY ORDEM
    """, (id_concurso, nivel))
    return cursor.fetchall()


def salvar_criterios(conn, id_concurso, nivel, criterios):
    cursor = conn.cursor()
    
    cursor.execute("""
        DELETE FROM CONCURSO_CRITERIO_DESEMPATE 
        WHERE ID_CONCURSO = ? AND NIVEL = ?
    """, (id_concurso, nivel))
    
    cursor.execute("SELECT COALESCE(MAX(ID_CRITERIO), 0) + 1 FROM CONCURSO_CRITERIO_DESEMPATE")
    next_id = cursor.fetchone()[0]
    
    for ordem, (id_prova, criterio) in enumerate(criterios, 1):
        cursor.execute("""
            INSERT INTO CONCURSO_CRITERIO_DESEMPATE 
            (ID_CRITERIO, ID_CONCURSO, NIVEL, ORDEM, ID_PROVA, CRITERIO)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (next_id, id_concurso, nivel, ordem, id_prova, criterio))
        next_id += 1
    
    conn.commit()
    return True


def limpar_todos_criterios(conn, id_concurso):
    cursor = conn.cursor()
    cursor.execute("DELETE FROM CONCURSO_CRITERIO_DESEMPATE WHERE ID_CONCURSO = ?", (id_concurso,))
    registros = cursor.rowcount
    conn.commit()
    return True, f"{registros} registros removidos."


def listar_niveis_com_criterios(conn, id_concurso):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT ccd.NIVEL
        FROM CONCURSO_CRITERIO_DESEMPATE ccd
        WHERE ccd.ID_CONCURSO = ?
        ORDER BY ccd.NIVEL
    """, (id_concurso,))
    return [row[0] for row in cursor.fetchall()]


def obter_nota_prova_candidato_por_id_prova(conn, id_insc, id_prova):
    """
    Obtém a nota do candidato em uma prova específica pelo ID_PROVA
    Esta é a forma CORRETA e mais confiável
    """
    if not id_prova or id_prova == 0:
        return 0
    
    cursor = conn.cursor()
    cursor.execute("""
        SELECT cd.NOTA
        FROM CANDIDATO_DESEMPENHO cd
        WHERE cd.ID_INSC = ? AND cd.ID_PROVA = ?
    """, (id_insc, id_prova))
    resultado = cursor.fetchone()
    return resultado[0] if resultado and resultado[0] else 0


def obter_idade_candidato(conn, id_insc):
    """Calcula a idade do candidato com base na data de nascimento"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DATANASC
        FROM CANDIDATO_INSCRICAO
        WHERE ID_INSC = ?
    """, (id_insc,))
    resultado = cursor.fetchone()
    if resultado and resultado[0]:
        data_nasc = resultado[0]
        hoje = date.today()
        idade = hoje.year - data_nasc.year
        if hoje.month < data_nasc.month or (hoje.month == data_nasc.month and hoje.day < data_nasc.day):
            idade -= 1
        return idade
    return 0


def obter_notas_pratica_titulos(conn, id_insc):
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT cd.NOTA
        FROM CANDIDATO_DESEMPENHO cd
        INNER JOIN CADERNO_PROVA cp ON cd.ID_PROVA = cp.ID_CADERNO_PROVA
        WHERE cd.ID_INSC = ? AND cp.TIPO = 'PRATICA'
    """, (id_insc,))
    resultado_pratica = cursor.fetchone()
    nota_pratica = resultado_pratica[0] if resultado_pratica and resultado_pratica[0] else 0
    
    cursor.execute("""
        SELECT cd.NOTA
        FROM CANDIDATO_DESEMPENHO cd
        INNER JOIN CADERNO_PROVA cp ON cd.ID_PROVA = cp.ID_CADERNO_PROVA
        WHERE cd.ID_INSC = ? AND cp.TIPO = 'TITULOS'
    """, (id_insc,))
    resultado_titulos = cursor.fetchone()
    nota_titulos = resultado_titulos[0] if resultado_titulos and resultado_titulos[0] else 0
    
    return nota_pratica, nota_titulos


def listar_candidatos_pcd(conn, id_concurso):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT d.ID_INSC, d.ID_CURSO, ci.NOME
        FROM DEFICIENCIA d
        INNER JOIN CANDIDATO_INSCRICAO ci ON d.ID_INSC = ci.ID_INSC
        WHERE d.ID_CONCURSO = ? AND d.STATUS = 'SIM'
    """, (id_concurso,))
    return cursor.fetchall()


def aplicar_criterios_desempate(conn, id_concurso, nivel, lista_candidatos):
    """
    Aplica os critérios de desempate na ordenação dos candidatos
    CORRIGIDO: Agora usa ID_PROVA em vez do nome da prova
    """
    criterios = obter_criterios_por_nivel(conn, id_concurso, nivel)
    
    print(f"\n{'='*60}")
    print(f"APLICANDO CRITÉRIOS PARA NÍVEL: {nivel}")
    print(f"{'='*60}")
    
    if not criterios:
        print("Nenhum critério encontrado - ordenando apenas por nota geral")
        return sorted(lista_candidatos, key=lambda x: x['nota_geral'], reverse=True)
    
    # Mostrar critérios carregados
    print("Critérios de desempate (ordem):")
    for crit in criterios:
        print(f"  Ordem {crit[1]}: ID_PROVA={crit[2]} - {crit[3]}")
    
    candidatos_com_criterios = []
    
    for candidato in lista_candidatos:
        id_insc = candidato['id_insc']
        id_curso = candidato['id_curso']
        nota_geral = candidato['nota_geral']
        
        criterios_valores = []
        
        for crit in criterios:
            id_prova = crit[2]      # ID_PROVA (pode ser 0 para critérios especiais)
            criterio_nome = crit[3]  # Nome do critério (apenas para referência)
            
            if id_prova > 0:
                # CORREÇÃO: Buscar a nota usando o ID_PROVA diretamente
                nota = obter_nota_prova_candidato_por_id_prova(conn, id_insc, id_prova)
                # Quanto maior a nota, melhor (usamos negativo para ordenar decrescente)
                criterios_valores.append(-nota)
                
            else:
                # Critério especial (ID_PROVA = 0)
                if "IDADE >= 60" in criterio_nome or "IDADE >=" in criterio_nome:
                    idade = obter_idade_candidato(conn, id_insc)
                    # Candidatos com 60+ anos devem vir primeiro
                    # Usamos 0 para quem tem 60+, 1 para quem não tem
                    criterios_valores.append(0 if idade >= 60 else 1)
                elif "MAIOR IDADE" in criterio_nome or "DESEMPATE PELA MAIOR IDADE" in criterio_nome:
                    idade = obter_idade_candidato(conn, id_insc)
                    # Quanto maior a idade, melhor (usamos negativo)
                    criterios_valores.append(-idade)
                else:
                    criterios_valores.append(0)
        
        candidatos_com_criterios.append({
            'id_insc': id_insc,
            'id_curso': id_curso,
            'nota_geral': nota_geral,
            'criterios': criterios_valores
        })
    
    # Função de ordenação: primeiro nota geral, depois cada critério na ordem definida
    def chave_ordenacao(c):
        chave = [-c['nota_geral']]  # Maior nota primeiro
        chave.extend(c['criterios'])  # Adiciona os critérios na ordem
        return tuple(chave)
    
    candidatos_com_criterios.sort(key=chave_ordenacao)
    
    # Mostrar resultado para debug
    print(f"\nResultado da ordenação para candidatos com nota 38-40:")
    for i, c in enumerate(candidatos_com_criterios):
        if c['nota_geral'] >= 38 and c['nota_geral'] <= 40:
            print(f"  Pos {i+1}: Nota:{c['nota_geral']:.1f} - Critérios:{c['criterios'][:3]}")
    
    return candidatos_com_criterios


def gerar_classificacao(conn, id_concurso, media_corte=0, callback_progresso=None):
    """
    Gera a classificação dos candidatos considerando:
    - Nota geral
    - Critérios de desempate por nível (usando ID_PROVA)
    - Cotas para PCD
    - Vagas normais
    
    Regras:
    - APENAS quando PRATICA = 'False' E TITULOS = 'False':
        * Candidatos com nota >= media_corte e dentro das vagas: APROVADO
        * Candidatos com nota >= media_corte e fora das vagas: CLASSIFICADO
    - Qualquer outra combinação (PRATICA = 'True' ou TITULOS = 'True'):
        * Candidatos com nota >= media_corte: CLASSIFICADO (independente da posição)
    - Candidatos com nota < media_corte: ELIMINADO (PRESENTE)
    - Candidatos com nota = 0: ELIMINADO (AUSENTE)
    """
    cursor = conn.cursor()
    
    try:
        print(f"\n{'#'*60}")
        print(f"INICIANDO CLASSIFICAÇÃO - CONCURSO: {id_concurso}")
        print(f"Média de corte: {media_corte}")
        print(f"{'#'*60}")
        
        # Limpar classificações anteriores
        cursor.execute("DELETE FROM LISTAGEM_CANDIDATOS WHERE ID_CONCURSO = ?", (id_concurso,))
        
        # Buscar informações dos cursos
        cursor.execute("""
            SELECT 
                c.ID_CURSO,
                c.CURSO,
                c.NIVEL,
                c.NUMERO_VAGAS,
                c.COTA_INCLUSAO,
                c.PRATICA,
                c.TITULOS
            FROM CURSOS c
            WHERE c.ID_CONCURSO = ?
            ORDER BY c.NIVEL, c.CURSO
        """, (id_concurso,))
        
        cursos_info = cursor.fetchall()
        
        if not cursos_info:
            return False, "Nenhum curso encontrado!", 0
        
        print(f"Cursos encontrados: {len(cursos_info)}")
        
        # Buscar candidatos PCD
        candidatos_pcd = listar_candidatos_pcd(conn, id_concurso)
        pcd_dict = {(c[0], c[1]): True for c in candidatos_pcd}
        print(f"Candidatos PCD encontrados: {len(candidatos_pcd)}")
        
        # Buscar notas dos candidatos
        query = """
            SELECT 
                CI.id_concurso,
                CD.id_insc,
                CI.id_curso,
                c.CURSO,
                c.NIVEL,
                SUM(CD.nota) as MEDIA_GERAL
            FROM candidato_desempenho as CD
            INNER JOIN candidato_inscricao as CI ON CI.id_insc = CD.id_insc
            INNER JOIN cursos c ON c.id_curso = CI.id_curso
            WHERE CI.id_concurso = ?
            GROUP BY CI.id_concurso, CD.id_insc, CI.id_curso, c.CURSO, c.NIVEL
        """
        
        cursor.execute(query, (id_concurso,))
        resultados = cursor.fetchall()
        
        if not resultados:
            return False, "Nenhum candidato com notas calculadas encontrado!", 0
        
        print(f"Total de registros de candidatos: {len(resultados)}")
        
        # Agrupar candidatos por curso
        candidatos_por_curso = {}
        for row in resultados:
            id_insc = row[1]
            id_curso = row[2]
            nome_curso = row[3]
            nivel = row[4] or "OUTROS"
            media_geral = row[5] or 0
            
            if id_curso not in candidatos_por_curso:
                candidatos_por_curso[id_curso] = {
                    'id_curso': id_curso,
                    'nome_curso': nome_curso,
                    'nivel': nivel,
                    'candidatos': []
                }
            
            candidatos_por_curso[id_curso]['candidatos'].append({
                'id_insc': id_insc,
                'id_curso': id_curso,
                'nota_geral': media_geral
            })
        
        # Buscar próximo ID para LISTAGEM_CANDIDATOS
        cursor.execute("SELECT COALESCE(MAX(ID_LISTAGEM_CANDIDATOS), 0) + 1 FROM LISTAGEM_CANDIDATOS")
        id_listagem = cursor.fetchone()[0]
        
        total_processados = 0
        total_candidatos = sum(len(curso['candidatos']) for curso in candidatos_por_curso.values())
        
        for curso_id, curso_data in candidatos_por_curso.items():
            print(f"\n--- Processando curso: {curso_data['nome_curso']} (Nível: {curso_data['nivel']}) ---")
            
            # Buscar informações do curso atual
            curso_info = None
            for c in cursos_info:
                if c[0] == curso_id:
                    curso_info = c
                    break
            
            if not curso_info:
                continue
            
            id_curso = curso_info[0]
            nome_curso = curso_info[1]
            nivel = curso_info[2] or "OUTROS"
            num_vagas = curso_info[3] or 0
            cota_inclusao = curso_info[4] or 0
            pratica = curso_info[5] or "False"
            titulos = curso_info[6] or "False"
            
            # Verificar se é APENAS prova objetiva (sem prática e sem títulos)
            # Converte string para booleano para comparação segura
            pratica_bool = pratica in ['SIM', 'True', 'true', '1', 1, True]
            titulos_bool = titulos in ['SIM', 'True', 'true', '1', 1, True]
            
            apenas_objetiva = (not pratica_bool) and (not titulos_bool)
            
            print(f"  Vagas: {num_vagas}, Cota PCD: {cota_inclusao}")
            print(f"  Prática: {pratica} ({pratica_bool}), Títulos: {titulos} ({titulos_bool})")
            print(f"  Apenas prova objetiva: {apenas_objetiva}")
            
            candidatos = curso_data['candidatos']
            
            # Separar candidatos PCD e não PCD
            candidatos_pcd_lista = []
            candidatos_comuns_lista = []
            
            for c in candidatos:
                if (c['id_insc'], id_curso) in pcd_dict:
                    candidatos_pcd_lista.append(c)
                else:
                    candidatos_comuns_lista.append(c)
            
            print(f"  Candidatos totais: {len(candidatos)}")
            print(f"  Candidatos PCD: {len(candidatos_pcd_lista)}")
            print(f"  Candidatos Comuns: {len(candidatos_comuns_lista)}")
            
            # Aplicar critérios de desempate em cada lista
            candidatos_pcd_ordenados = aplicar_criterios_desempate(conn, id_concurso, nivel, candidatos_pcd_lista)
            candidatos_comuns_ordenados = aplicar_criterios_desempate(conn, id_concurso, nivel, candidatos_comuns_lista)
            
            # Processar candidatos PCD (vagas reservadas)
            posicao_pcd = 1
            for candidato in candidatos_pcd_ordenados:
                id_insc = candidato['id_insc']
                nota_geral = candidato['nota_geral']
                
                # Definir STATUS e SITUACAO para PCD
                if nota_geral == 0:
                    status = "ELIMINADO"
                    situacao = "AUSENTE"
                elif nota_geral < media_corte:
                    status = "ELIMINADO"
                    situacao = "ELIMINADO"
                else:
                    if apenas_objetiva:
                        # Apenas prova objetiva: verificar vagas
                        if posicao_pcd <= cota_inclusao:
                            status = "APROVADO"
                            situacao = "APROVADO"
                        else:
                            status = "CLASSIFICADO"
                            situacao = "CLASSIFICADO"
                    else:
                        # Tem prova prática ou títulos: apenas CLASSIFICADO
                        status = "CLASSIFICADO"
                        situacao = "CLASSIFICADO"
                
                cursor.execute("""
                    INSERT INTO LISTAGEM_CANDIDATOS 
                    (ID_LISTAGEM_CANDIDATOS, ID_CONCURSO, ID_LISTAGEM, ID_INSC, ID_CURSO, 
                     ENTRADA, COTA, STATUS, MEDIA_GERAL, SITUACAO, POSICAO, SEQUENCIAL, NOTAOBJETIVA, OBS)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (id_listagem, id_concurso, 1, id_insc, id_curso,
                      1, 'U', status, nota_geral, situacao, posicao_pcd, posicao_pcd, nota_geral, 'PCD'))
                
                id_listagem += 1
                total_processados += 1
                posicao_pcd += 1
                
                if callback_progresso and total_processados % 10 == 0:
                    callback_progresso((total_processados / total_candidatos) * 100, f"Processando PCD: {nome_curso}")
                    time.sleep(0.01)
            
            # Processar candidatos comuns (vagas normais)
            posicao_comum = 1
            for candidato in candidatos_comuns_ordenados:
                id_insc = candidato['id_insc']
                nota_geral = candidato['nota_geral']
                
                # Definir STATUS e SITUACAO para ampla concorrência
                if nota_geral == 0:
                    status = "ELIMINADO"
                    situacao = "AUSENTE"
                elif nota_geral < media_corte:
                    status = "ELIMINADO"
                    situacao = "ELIMINADO"
                else:
                    if apenas_objetiva:
                        # Apenas prova objetiva: verificar vagas
                        if posicao_comum <= num_vagas:
                            status = "APROVADO"
                            situacao = "APROVADO"
                        else:
                            status = "CLASSIFICADO"
                            situacao = "CLASSIFICADO"
                    else:
                        # Tem prova prática ou títulos: apenas CLASSIFICADO
                        status = "CLASSIFICADO"
                        situacao = "CLASSIFICADO"
                
                cursor.execute("""
                    INSERT INTO LISTAGEM_CANDIDATOS 
                    (ID_LISTAGEM_CANDIDATOS, ID_CONCURSO, ID_LISTAGEM, ID_INSC, ID_CURSO, 
                     ENTRADA, COTA, STATUS, MEDIA_GERAL, SITUACAO, POSICAO, SEQUENCIAL, NOTAOBJETIVA)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (id_listagem, id_concurso, 1, id_insc, id_curso,
                      1, 'U', status, nota_geral, situacao, posicao_comum, posicao_comum, nota_geral))
                
                id_listagem += 1
                total_processados += 1
                posicao_comum += 1
                
                if callback_progresso and total_processados % 10 == 0:
                    callback_progresso((total_processados / total_candidatos) * 100, f"Processando: {nome_curso}")
                    time.sleep(0.01)
        
        conn.commit()
        
        if callback_progresso:
            callback_progresso(100, "Classificação concluída!")
        
        print(f"\n{'#'*60}")
        print(f"CLASSIFICAÇÃO CONCLUÍDA - {total_processados} candidatos processados")
        print(f"{'#'*60}")
        
        return True, f"Classificação concluída! {total_processados} candidatos processados.", total_processados
        
    except Exception as e:
        print(f"Erro ao gerar classificação: {e}")
        traceback.print_exc()
        conn.rollback()
        return False, f"Erro: {str(e)}", 0


def limpar_classificacao(conn, id_concurso):
    """Remove todos os registros de classificação do concurso e limpa os campos PROVA_PRATICA e PROVA_TITULO"""
    cursor = conn.cursor()
    
    # Primeiro, atualizar os campos PROVA_PRATICA e PROVA_TITULO na tabela CANDIDATO_INSCRICAO
    cursor.execute("""
        UPDATE CANDIDATO_INSCRICAO 
        SET PROVA_PRATICA = 'F', PROVA_TITULO = 'F'
        WHERE ID_CONCURSO = ?
    """, (id_concurso,))
    
    registros_atualizados = cursor.rowcount
    print(f"DEBUG - Registros atualizados em CANDIDATO_INSCRICAO: {registros_atualizados}")
    
    # Depois, remover os registros da tabela LISTAGEM_CANDIDATOS
    cursor.execute("DELETE FROM LISTAGEM_CANDIDATOS WHERE ID_CONCURSO = ?", (id_concurso,))
    registros_removidos = cursor.rowcount
    
    conn.commit()
    
    return True, f"{registros_removidos} registros removidos da classificação e {registros_atualizados} candidatos tiveram as marcações de prova prática/títulos removidas."


def verificar_existencia_classificacao(conn, id_concurso):
    """Verifica se já existe classificação para o concurso"""
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM LISTAGEM_CANDIDATOS WHERE ID_CONCURSO = ?", (id_concurso,))
    return cursor.fetchone()[0] > 0


def obter_resumo_classificacao(conn, id_concurso):
    """Retorna um resumo estatístico da classificação"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            COUNT(DISTINCT ID_INSC) as TOTAL_CANDIDATOS,
            COUNT(DISTINCT ID_CURSO) as TOTAL_CURSOS,
            COUNT(*) as TOTAL_REGISTROS,
            SUM(CASE WHEN SITUACAO = 'APROVADO' THEN 1 ELSE 0 END) as APROVADOS,
            SUM(CASE WHEN STATUS = 'CLASSIFICADO' AND SITUACAO != 'APROVADO' THEN 1 ELSE 0 END) as CLASSIFICADOS,
            SUM(CASE WHEN STATUS = 'ELIMINADO' AND SITUACAO = 'ELIMINADO' THEN 1 ELSE 0 END) as PRESENTES,
            SUM(CASE WHEN STATUS = 'ELIMINADO' AND SITUACAO = 'AUSENTE' THEN 1 ELSE 0 END) as AUSENTES,
            SUM(CASE WHEN OBS = 'PCD' THEN 1 ELSE 0 END) as TOTAL_PCD
        FROM LISTAGEM_CANDIDATOS
        WHERE ID_CONCURSO = ?
    """, (id_concurso,))
    
    resultado = cursor.fetchone()
    return {
        'total_candidatos': resultado[0] or 0,
        'total_cursos': resultado[1] or 0,
        'total_registros': resultado[2] or 0,
        'aprovados': resultado[3] or 0,
        'classificados': resultado[4] or 0,
        'presentes': resultado[5] or 0,
        'ausentes': resultado[6] or 0,
        'total_pcd': resultado[7] or 0
    }


# =========================================================
# NOVA FUNÇÃO: RECALCULAR CLASSIFICAÇÃO DO CARGO DO CANDIDATO
# =========================================================
def recalcular_classificacao_cargo(conn, id_concurso, id_insc, callback_progresso=None):
    """
    Recalcula a classificação de TODOS os candidatos do mesmo cargo/curso
    do candidato que teve o gabarito editado.
    Baseado na estrutura de gerar_classificacao para garantir consistência.
    
    Args:
        conn: Conexão com o banco de dados
        id_concurso: ID do concurso
        id_insc: ID da inscrição do candidato (para identificar o cargo)
        callback_progresso: Função de callback para progresso
    
    Returns:
        tuple: (sucesso, mensagem, total_processados)
    """
    cursor = conn.cursor()
    
    try:
        print(f"\n{'#'*60}")
        print(f"RECALCULANDO CLASSIFICAÇÃO DO CARGO - CONCURSO: {id_concurso}")
        print(f"ID_INSC: {id_insc}")
        print(f"{'#'*60}")
        
        # 1. Buscar o curso do candidato
        cursor.execute("""
            SELECT ID_CURSO
            FROM CANDIDATO_INSCRICAO
            WHERE ID_INSC = ? AND ID_CONCURSO = ?
        """, (id_insc, id_concurso))
        
        resultado_curso = cursor.fetchone()
        if not resultado_curso:
            return False, "Candidato não encontrado no concurso", 0
        
        id_curso = resultado_curso[0]
        
        # 2. Buscar informações do curso (mesma estrutura de gerar_classificacao)
        cursor.execute("""
            SELECT 
                c.ID_CURSO,
                c.CURSO,
                c.NIVEL,
                c.NUMERO_VAGAS,
                c.COTA_INCLUSAO,
                c.PRATICA,
                c.TITULOS
            FROM CURSOS c
            WHERE c.ID_CURSO = ?
        """, (id_curso,))
        
        curso_info = cursor.fetchone()
        if not curso_info:
            return False, "Curso não encontrado", 0
        
        id_curso = curso_info[0]
        nome_curso = curso_info[1]
        nivel = curso_info[2] or "OUTROS"
        num_vagas = curso_info[3] or 0
        cota_inclusao = curso_info[4] or 0
        pratica = curso_info[5] or "False"
        titulos = curso_info[6] or "False"
        
        # Verificar se é APENAS prova objetiva (mesma lógica de gerar_classificacao)
        pratica_bool = pratica in ['SIM', 'True', 'true', '1', 1, True]
        titulos_bool = titulos in ['SIM', 'True', 'true', '1', 1, True]
        apenas_objetiva = (not pratica_bool) and (not titulos_bool)
        
        print(f"Curso: {nome_curso} (Nível: {nivel})")
        print(f"Vagas: {num_vagas}, Cota PCD: {cota_inclusao}")
        print(f"Prática: {pratica} ({pratica_bool}), Títulos: {titulos} ({titulos_bool})")
        print(f"Apenas prova objetiva: {apenas_objetiva}")
        
        # 3. Buscar nota de corte
        media_corte = obter_nota_corte(conn, id_concurso)
        print(f"Média de corte: {media_corte}")
        
        # 4. Buscar notas dos candidatos do curso (mesma query de gerar_classificacao)
        query = """
            SELECT 
                CI.id_concurso,
                CD.id_insc,
                CI.id_curso,
                c.CURSO,
                c.NIVEL,
                SUM(CD.nota) as MEDIA_GERAL
            FROM candidato_desempenho as CD
            INNER JOIN candidato_inscricao as CI ON CI.id_insc = CD.id_insc
            INNER JOIN cursos c ON c.id_curso = CI.id_curso
            WHERE CI.id_concurso = ? AND CI.id_curso = ?
            GROUP BY CI.id_concurso, CD.id_insc, CI.id_curso, c.CURSO, c.NIVEL
        """
        
        cursor.execute(query, (id_concurso, id_curso))
        resultados = cursor.fetchall()
        
        if not resultados:
            return False, "Nenhum candidato com notas calculadas encontrado para este curso!", 0
        
        print(f"Total de candidatos no curso: {len(resultados)}")
        
        # 5. Buscar candidatos PCD (mesma lógica de gerar_classificacao)
        candidatos_pcd = listar_candidatos_pcd(conn, id_concurso)
        pcd_dict = {(c[0], c[1]): True for c in candidatos_pcd}
        
        # 6. Montar lista de candidatos (mesma estrutura de gerar_classificacao)
        candidatos = []
        for row in resultados:
            id_insc_candidato = row[1]
            nota_geral = row[5] or 0
            
            candidatos.append({
                'id_insc': id_insc_candidato,
                'id_curso': id_curso,
                'nota_geral': nota_geral
            })
        
        # 7. Separar PCD e não PCD (mesma lógica de gerar_classificacao)
        candidatos_pcd_lista = []
        candidatos_comuns_lista = []
        
        for c in candidatos:
            if (c['id_insc'], id_curso) in pcd_dict:
                candidatos_pcd_lista.append(c)
            else:
                candidatos_comuns_lista.append(c)
        
        print(f"Candidatos PCD: {len(candidatos_pcd_lista)}")
        print(f"Candidatos Comuns: {len(candidatos_comuns_lista)}")
        
        # 8. Aplicar critérios de desempate (mesma lógica de gerar_classificacao)
        candidatos_pcd_ordenados = aplicar_criterios_desempate(conn, id_concurso, nivel, candidatos_pcd_lista)
        candidatos_comuns_ordenados = aplicar_criterios_desempate(conn, id_concurso, nivel, candidatos_comuns_lista)
        
        # 9. Remover registros antigos do curso na LISTAGEM_CANDIDATOS
        cursor.execute("""
            DELETE FROM LISTAGEM_CANDIDATOS
            WHERE ID_CONCURSO = ? AND ID_CURSO = ?
        """, (id_concurso, id_curso))
        
        # 10. Buscar próximo ID para LISTAGEM_CANDIDATOS
        cursor.execute("SELECT COALESCE(MAX(ID_LISTAGEM_CANDIDATOS), 0) + 1 FROM LISTAGEM_CANDIDATOS")
        id_listagem = cursor.fetchone()[0]
        
        total_processados = 0
        
        # 11. Processar candidatos PCD (mesma lógica de gerar_classificacao)
        posicao_pcd = 1
        for candidato in candidatos_pcd_ordenados:
            id_insc_candidato = candidato['id_insc']
            nota_geral = candidato['nota_geral']
            
            # Definir STATUS e SITUACAO para PCD (mesma lógica de gerar_classificacao)
            if nota_geral == 0:
                status = "ELIMINADO"
                situacao = "AUSENTE"
            elif nota_geral < media_corte:
                status = "ELIMINADO"
                situacao = "ELIMINADO"
            else:
                if apenas_objetiva:
                    if posicao_pcd <= cota_inclusao:
                        status = "APROVADO"
                        situacao = "APROVADO"
                    else:
                        status = "CLASSIFICADO"
                        situacao = "CLASSIFICADO"
                else:
                    status = "CLASSIFICADO"
                    situacao = "CLASSIFICADO"
            
            # Inserir na LISTAGEM_CANDIDATOS (mesma estrutura de gerar_classificacao)
            cursor.execute("""
                INSERT INTO LISTAGEM_CANDIDATOS 
                (ID_LISTAGEM_CANDIDATOS, ID_CONCURSO, ID_LISTAGEM, ID_INSC, ID_CURSO, 
                 ENTRADA, COTA, STATUS, MEDIA_GERAL, SITUACAO, POSICAO, SEQUENCIAL, NOTAOBJETIVA, OBS)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (id_listagem, id_concurso, 1, id_insc_candidato, id_curso,
                  1, 'U', status, nota_geral, situacao, posicao_pcd, posicao_pcd, nota_geral, 'PCD'))
            
            id_listagem += 1
            total_processados += 1
            posicao_pcd += 1
        
        # 12. Processar candidatos comuns (mesma lógica de gerar_classificacao)
        posicao_comum = 1
        for candidato in candidatos_comuns_ordenados:
            id_insc_candidato = candidato['id_insc']
            nota_geral = candidato['nota_geral']
            
            # Definir STATUS e SITUACAO para ampla concorrência (mesma lógica de gerar_classificacao)
            if nota_geral == 0:
                status = "ELIMINADO"
                situacao = "AUSENTE"
            elif nota_geral < media_corte:
                status = "ELIMINADO"
                situacao = "ELIMINADO"
            else:
                if apenas_objetiva:
                    if posicao_comum <= num_vagas:
                        status = "APROVADO"
                        situacao = "APROVADO"
                    else:
                        status = "CLASSIFICADO"
                        situacao = "CLASSIFICADO"
                else:
                    status = "CLASSIFICADO"
                    situacao = "CLASSIFICADO"
            
            # Inserir na LISTAGEM_CANDIDATOS (mesma estrutura de gerar_classificacao)
            cursor.execute("""
                INSERT INTO LISTAGEM_CANDIDATOS 
                (ID_LISTAGEM_CANDIDATOS, ID_CONCURSO, ID_LISTAGEM, ID_INSC, ID_CURSO, 
                 ENTRADA, COTA, STATUS, MEDIA_GERAL, SITUACAO, POSICAO, SEQUENCIAL, NOTAOBJETIVA)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (id_listagem, id_concurso, 1, id_insc_candidato, id_curso,
                  1, 'U', status, nota_geral, situacao, posicao_comum, posicao_comum, nota_geral))
            
            id_listagem += 1
            total_processados += 1
            posicao_comum += 1
        
        conn.commit()
        
        print(f"\n{'#'*60}")
        print(f"CLASSIFICAÇÃO DO CARGO RECALCULADA - {total_processados} candidatos processados")
        print(f"{'#'*60}")
        
        return True, f"Classificação do cargo '{nome_curso}' recalculada! {total_processados} candidatos processados.", total_processados
        
    except Exception as e:
        print(f"Erro ao recalcular classificação do cargo: {e}")
        traceback.print_exc()
        conn.rollback()
        return False, f"Erro: {str(e)}", 0