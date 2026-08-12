# services/calculo_notas_service.py
import traceback


def calcular_notas_concurso(conn, id_concurso, callback_progresso=None):
    """
    Calcula as notas dos candidatos com callback de progresso
    REGRAS:
    - faltosos = 1 = PRESENTE (compareceu)
    - faltosos = 0 = AUSENTE (não compareceu)
    - eliminado = 1 = NÃO ELIMINADO
    - eliminado = 0 = ELIMINADO
    - Se o gabarito tiver 'N' (questão anulada), conta como acerto para todos
    """
    cursor = conn.cursor()
    
    try:
        query = """
            SELECT 
                C_R.id_concurso,
                C_R.id_insc,
                C_R.id_resposta,
                C_R.id_caderno AS ID_GABARITO,
                C_R.num_insc,
                C_R.respostas,
                C_R.faltosos,
                C_R.eliminado,
                C_I.id_curso,
                C_G.gabarito,
                C_P.ID_CONCURSO_PROVA AS ID_CADERNO_PROVA,
                C_P.prova,
                C_P.quant_questoes,
                C_P.questao_inicial,
                C_P.questao_final,
                C_P.peso
            FROM candidato_respostas AS C_R
            INNER JOIN CANDIDATO_INSCRICAO AS C_I ON C_I.cartao_insc = C_R.num_insc
            INNER JOIN concurso_gabarito AS C_G ON C_G.id_gabarito = C_I.id_curso
            INNER JOIN CADERNO_PROVA AS C_P ON C_I.id_curso = C_P.id_caderno
            INNER JOIN cursos AS C ON C.id_curso = C_I.id_curso
            WHERE C_R.id_concurso = ? 
            AND (C.OBJETIVA IN ('True', 'true', 'SIM', 'Sim', 'sim', '1', 'S', 'T')
                 OR C.OBJETIVA = 'True')
            ORDER BY C_R.num_insc, C_P.id_caderno_prova
        """
        
        cursor.execute(query, (id_concurso,))
        dados = cursor.fetchall()
        
        if not dados:
            return False, "Nenhum candidato com respostas encontrado!", 0
        
        total_registros = len(dados)
        print(f"📝 Encontrados {total_registros} registros para processar")
        
        if callback_progresso:
            callback_progresso(0, f"Iniciando processamento de {total_registros} registros")
        
        total_calculados = 0
        stats = {
            'presentes': 0,
            'ausentes': 0,
            'eliminados': 0,
            'nao_eliminados': 0
        }
        
        for idx, row in enumerate(dados):
            id_concurso_row = row[0]
            id_insc = row[1]
            id_resposta = row[2]
            id_gabarito = row[3]
            num_insc = row[4]
            respostas = row[5] or ""
            faltosos = row[6] or "1"
            eliminado = row[7] or "1"
            id_curso = row[8]
            gabarito = row[9] or ""
            id_caderno_prova = row[10]
            nome_prova = row[11] or "PROVA OBJETIVA"
            quant_questoes = row[12] or 0
            questao_inicial = row[13] or 1
            questao_final = row[14] or quant_questoes
            peso = row[15] or 1.0
            
            if not gabarito:
                print(f"⚠️ Gabarito não encontrado para candidato {num_insc}")
                continue
            
            # Atualizar estatísticas
            if faltosos == "1":
                stats['presentes'] += 1
            else:
                stats['ausentes'] += 1
            
            if eliminado == "1":
                stats['nao_eliminados'] += 1
            else:
                stats['eliminados'] += 1
            
            # Calcular nota
            quant_acertos = 0
            nota_compara = 0
            
            inicio = questao_inicial - 1
            fim = min(questao_final, len(respostas), len(gabarito))
            
            total_questoes_secao = questao_final - questao_inicial + 1
            
            # Só corrige a prova se o candidato estiver PRESENTE e NÃO ELIMINADO
            if faltosos == "1" and eliminado == "1":
                for i in range(inicio, fim):
                    r = respostas[i].upper() if i < len(respostas) else ''
                    g = gabarito[i].upper() if i < len(gabarito) else ''
                    
                    if g == 'N':
                        quant_acertos += 1
                    elif r == g:
                        quant_acertos += 1
                    else:
                        nota_compara += 1
                
                questoes_respondidas = fim - inicio
                questoes_nao_respondidas = total_questoes_secao - questoes_respondidas
                if questoes_nao_respondidas > 0:
                    nota_compara += questoes_nao_respondidas
                
            else:
                quant_acertos = 0
                nota_compara = total_questoes_secao
            
            # Calcular nota
            nota = (quant_acertos * peso) / total_questoes_secao if total_questoes_secao > 0 else 0
            
            # Verificar se já existe registro
            cursor.execute("""
                SELECT ID_DESEMPENHO FROM CANDIDATO_DESEMPENHO
                WHERE ID_CONCURSO = ? AND ID_INSC = ? AND ID_PROVA = ?
            """, (id_concurso, id_insc, id_caderno_prova))
            
            existente = cursor.fetchone()
            
            if existente:
                cursor.execute("""
                    UPDATE CANDIDATO_DESEMPENHO 
                    SET QUANT_QUEST_ACERT = ?, 
                        NOTA = ?, 
                        NOTA_COMPARA = ?
                    WHERE ID_DESEMPENHO = ?
                """, (quant_acertos, nota, nota_compara, existente[0]))
            else:
                cursor.execute("SELECT COALESCE(MAX(ID_DESEMPENHO), 0) + 1 FROM CANDIDATO_DESEMPENHO")
                id_desempenho = cursor.fetchone()[0]
                cursor.execute("""
                    INSERT INTO CANDIDATO_DESEMPENHO 
                    (ID_DESEMPENHO, ID_CONCURSO, ID_INSC, ID_RESPOSTA, ID_GABARITO, 
                     ID_PROVA, PROVA, QUANT_QUEST_ACERT, NOTA, NOTA_COMPARA)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (id_desempenho, id_concurso, id_insc, id_resposta, id_curso,
                      id_caderno_prova, nome_prova, quant_acertos, nota, nota_compara))
            
            total_calculados += 1
            
            # Atualizar progresso a cada 50 registros
            if (idx + 1) % 50 == 0 and callback_progresso:
                percentual = (idx + 1) / total_registros * 100
                callback_progresso(percentual, f"Processando registro {idx + 1} de {total_registros}")
            
            if total_calculados % 100 == 0:
                conn.commit()
        
        conn.commit()
        
        # Resumo final
        print("\n" + "="*60)
        print("📊 RESUMO DO PROCESSAMENTO")
        print("="*60)
        print(f"   Total de registros: {total_calculados}")
        print(f"   PRESENTES (faltosos=1): {stats['presentes']}")
        print(f"   AUSENTES (faltosos=0): {stats['ausentes']}")
        print(f"   NÃO ELIMINADOS (eliminado=1): {stats['nao_eliminados']}")
        print(f"   ELIMINADOS (eliminado=0): {stats['eliminados']}")
        print("="*60)
        
        if callback_progresso:
            callback_progresso(100, "Cálculo concluído!")
        
        return True, f"Cálculo concluído! {total_calculados} registros processados.", total_calculados
        
    except Exception as e:
        print(f"❌ Erro ao calcular notas: {e}")
        traceback.print_exc()
        conn.rollback()
        return False, f"Erro: {str(e)}", 0


def limpar_calculo_notas(conn, id_concurso):
    """Remove todos os cálculos de notas do concurso"""
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM CANDIDATO_DESEMPENHO WHERE ID_CONCURSO = ?", (id_concurso,))
        registros = cursor.rowcount
        conn.commit()
        print(f"✅ Limpos {registros} registros de CANDIDATO_DESEMPENHO")
        return True, f"{registros} registros removidos."
    except Exception as e:
        print(f"❌ Erro ao limpar cálculos: {e}")
        conn.rollback()
        return False, f"Erro: {str(e)}"


def verificar_existencia_calculo(conn, id_concurso):
    """Verifica se já existem cálculos para o concurso"""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM CANDIDATO_DESEMPENHO WHERE ID_CONCURSO = ?", (id_concurso,))
        count = cursor.fetchone()[0]
        return count > 0
    except Exception as e:
        print(f"Erro ao verificar existência: {e}")
        return False


def obter_resumo_calculo(conn, id_concurso):
    """Obtém resumo dos cálculos realizados"""
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                COUNT(DISTINCT ID_INSC) as TOTAL_CANDIDATOS,
                COUNT(DISTINCT ID_PROVA) as TOTAL_PROVAS,
                COUNT(*) as TOTAL_REGISTROS,
                COALESCE(AVG(NOTA), 0) as MEDIA_GERAL
            FROM CANDIDATO_DESEMPENHO
            WHERE ID_CONCURSO = ?
        """, (id_concurso,))
        
        resultado = cursor.fetchone()
        return {
            'total_candidatos': resultado[0] or 0,
            'total_provas': resultado[1] or 0,
            'total_registros': resultado[2] or 0,
            'media_geral': resultado[3] or 0
        }
    except Exception as e:
        print(f"Erro ao obter resumo: {e}")
        return {
            'total_candidatos': 0,
            'total_provas': 0,
            'total_registros': 0,
            'media_geral': 0
        }


def recalcular_nota_individual(conn, id_insc, id_prova, novo_gabarito):
    """
    Recalcula a nota de um candidato específico após editar o gabarito
    """
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                C_I.id_curso,
                C_G.gabarito,
                CP.quant_questoes,
                CP.peso,
                CP.prova,
                CP.questao_inicial,
                CP.questao_final
            FROM CANDIDATO_INSCRICAO C_I
            INNER JOIN CONCURSO_GABARITO C_G ON C_G.id_gabarito = C_I.id_curso
            INNER JOIN CADERNO_PROVA CP ON CP.id_caderno_prova = ?
            WHERE C_I.id_insc = ?
        """, (id_prova, id_insc))
        
        dados = cursor.fetchone()
        if not dados:
            return False, "Dados não encontrados", 0, 0, 0
        
        gabarito_oficial = dados[1] or ""
        total_questoes = dados[2] or 0
        peso = dados[3] or 1.0
        nome_prova = dados[4] or "PROVA OBJETIVA"
        questao_inicial = dados[5] or 1
        questao_final = dados[6] or total_questoes
        
        quant_acertos = 0
        nota_compara = 0
        
        inicio = questao_inicial - 1
        fim = min(questao_final, len(novo_gabarito), len(gabarito_oficial))
        total_questoes_secao = questao_final - questao_inicial + 1
        
        for i in range(inicio, fim):
            r = novo_gabarito[i].upper() if i < len(novo_gabarito) else ''
            g = gabarito_oficial[i].upper() if i < len(gabarito_oficial) else ''
            
            if g == 'N':
                quant_acertos += 1
            elif r == g:
                quant_acertos += 1
            else:
                nota_compara += 1
        
        questoes_respondidas = fim - inicio
        questoes_nao_respondidas = total_questoes_secao - questoes_respondidas
        if questoes_nao_respondidas > 0:
            nota_compara += questoes_nao_respondidas
        
        nota = (quant_acertos * peso) / total_questoes_secao if total_questoes_secao > 0 else 0
        
        return True, "Nota recalculada", quant_acertos, nota, nota_compara
        
    except Exception as e:
        print(f"❌ Erro ao recalcular nota: {e}")
        traceback.print_exc()
        return False, str(e), 0, 0, 0


def obter_detalhes_calculo(conn, id_concurso):
    """
    Obtém detalhes dos cálculos para exibição em relatório
    """
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                CD.ID_DESEMPENHO,
                CD.ID_INSC,
                CI.NOME,
                CD.ID_PROVA,
                CD.PROVA,
                CD.QUANT_QUEST_ACERT,
                CD.NOTA,
                CD.NOTA_COMPARA,
                C.CURSO
            FROM CANDIDATO_DESEMPENHO CD
            INNER JOIN CANDIDATO_INSCRICAO CI ON CI.ID_INSC = CD.ID_INSC
            INNER JOIN CURSOS C ON C.ID_CURSO = CI.ID_CURSO
            WHERE CD.ID_CONCURSO = ?
            ORDER BY CI.NOME, CD.PROVA
        """, (id_concurso,))
        
        resultados = cursor.fetchall()
        
        detalhes = []
        for row in resultados:
            detalhes.append({
                'id_desempenho': row[0],
                'id_insc': row[1],
                'nome': row[2],
                'id_prova': row[3],
                'prova': row[4],
                'acertos': row[5],
                'nota': row[6],
                'erros': row[7],
                'curso': row[8]
            })
        
        return detalhes
        
    except Exception as e:
        print(f"Erro ao obter detalhes: {e}")
        return []


def verificar_dados_para_calculo(conn, id_concurso):
    """
    Verifica se todas as tabelas necessárias possuem dados para o cálculo
    """
    cursor = conn.cursor()
    resultado = {
        'candidato_respostas': False,
        'candidato_inscricao': False,
        'concurso_gabarito': False,
        'caderno_prova': False,
        'cursos': False,
        'mensagens': []
    }
    
    try:
        # 1. Verificar candidato_respostas
        cursor.execute("""
            SELECT COUNT(*) FROM CANDIDATO_RESPOSTAS 
            WHERE ID_CONCURSO = ? AND NUM_INSC IS NOT NULL
        """, (id_concurso,))
        count = cursor.fetchone()[0]
        resultado['candidato_respostas'] = count > 0
        if count == 0:
            resultado['mensagens'].append("❌ Nenhum registro encontrado na tabela CANDIDATO_RESPOSTAS")
        else:
            resultado['mensagens'].append(f"✅ CANDIDATO_RESPOSTAS: {count} registros")
        
        # 2. Verificar CANDIDATO_INSCRICAO
        cursor.execute("""
            SELECT COUNT(*) FROM CANDIDATO_INSCRICAO 
            WHERE ID_CONCURSO = ?
        """, (id_concurso,))
        count = cursor.fetchone()[0]
        resultado['candidato_inscricao'] = count > 0
        if count == 0:
            resultado['mensagens'].append("❌ Nenhum registro encontrado na tabela CANDIDATO_INSCRICAO")
        else:
            resultado['mensagens'].append(f"✅ CANDIDATO_INSCRICAO: {count} registros")
        
        # 3. Verificar concurso_gabarito
        cursor.execute("""
            SELECT COUNT(*) FROM CONCURSO_GABARITO CG
            INNER JOIN CURSOS C ON C.ID_CURSO = CG.ID_GABARITO
            WHERE C.ID_CONCURSO = ?
        """, (id_concurso,))
        count = cursor.fetchone()[0]
        resultado['concurso_gabarito'] = count > 0
        if count == 0:
            resultado['mensagens'].append("❌ Nenhum gabarito cadastrado para os cursos deste concurso")
        else:
            resultado['mensagens'].append(f"✅ CONCURSO_GABARITO: {count} registros")
        
        # 4. Verificar CADERNO_PROVA
        cursor.execute("""
            SELECT COUNT(*) FROM CADERNO_PROVA CP
            INNER JOIN CURSOS C ON C.ID_CURSO = CP.ID_CADERNO
            WHERE C.ID_CONCURSO = ?
        """, (id_concurso,))
        count = cursor.fetchone()[0]
        resultado['caderno_prova'] = count > 0
        if count == 0:
            resultado['mensagens'].append("❌ Nenhum caderno de prova cadastrado para os cursos deste concurso")
        else:
            resultado['mensagens'].append(f"✅ CADERNO_PROVA: {count} registros")
        
        # 5. Verificar CURSOS com OBJETIVA = True/SIM
        cursor.execute("""
            SELECT COUNT(*) FROM CURSOS 
            WHERE ID_CONCURSO = ? 
            AND (OBJETIVA IN ('True', 'true', 'SIM', 'Sim', 'sim', '1', 'S', 'T')
                 OR OBJETIVA = 'True')
        """, (id_concurso,))
        count = cursor.fetchone()[0]
        resultado['cursos'] = count > 0
        if count == 0:
            resultado['mensagens'].append("❌ Nenhum curso com prova objetiva cadastrado")
        else:
            resultado['mensagens'].append(f"✅ CURSOS (objetiva): {count} registros")
        
        return resultado
        
    except Exception as e:
        print(f"Erro ao verificar dados: {e}")
        resultado['mensagens'].append(f"❌ Erro na verificação: {str(e)}")
        return resultado


def obter_estatisticas_pre_calculo(conn, id_concurso):
    """
    Obtém estatísticas antes do cálculo para mostrar ao usuário
    """
    cursor = conn.cursor()
    estatisticas = {}
    
    try:
        # Total de respostas
        cursor.execute("""
            SELECT COUNT(*) FROM CANDIDATO_RESPOSTAS 
            WHERE ID_CONCURSO = ?
        """, (id_concurso,))
        estatisticas['total_respostas'] = cursor.fetchone()[0] or 0
        
        # Total de candidatos
        cursor.execute("""
            SELECT COUNT(*) FROM CANDIDATO_INSCRICAO 
            WHERE ID_CONCURSO = ?
        """, (id_concurso,))
        estatisticas['total_candidatos'] = cursor.fetchone()[0] or 0
        
        # Total de cursos com prova objetiva
        cursor.execute("""
            SELECT COUNT(*) FROM CURSOS 
            WHERE ID_CONCURSO = ? 
            AND (OBJETIVA IN ('True', 'true', 'SIM', 'Sim', 'sim', '1', 'S', 'T')
                 OR OBJETIVA = 'True')
        """, (id_concurso,))
        estatisticas['total_cursos_objetiva'] = cursor.fetchone()[0] or 0
        
        return estatisticas
        
    except Exception as e:
        print(f"Erro ao obter estatísticas: {e}")
        return {
            'total_respostas': 0,
            'total_candidatos': 0,
            'total_cursos_objetiva': 0
        }


# =========================================================
# NOVA FUNÇÃO: RECALCULAR NOTAS DE UM CANDIDATO ESPECÍFICO
# =========================================================
def recalcular_notas_candidato(conn, id_concurso, id_insc):
    """
    Recalcula as notas de um candidato específico após edição de gabarito.
    Baseado na estrutura de calcular_notas_concurso para garantir consistência.
    
    Args:
        conn: Conexão com o banco de dados
        id_concurso: ID do concurso
        id_insc: ID da inscrição do candidato
    
    Returns:
        tuple: (sucesso, mensagem, dados_candidato)
    """
    cursor = conn.cursor()
    
    try:
        # 1. Buscar dados do candidato (mesma estrutura da query principal)
        query = """
            SELECT 
                C_R.id_concurso,
                C_R.id_insc,
                C_R.id_resposta,
                C_R.id_caderno AS ID_GABARITO,
                C_R.num_insc,
                C_R.respostas,
                C_R.faltosos,
                C_R.eliminado,
                C_I.id_curso,
                C_G.gabarito,
                C_P.ID_CONCURSO_PROVA AS ID_CADERNO_PROVA,
                C_P.prova,
                C_P.quant_questoes,
                C_P.questao_inicial,
                C_P.questao_final,
                C_P.peso
            FROM candidato_respostas AS C_R
            INNER JOIN CANDIDATO_INSCRICAO AS C_I ON C_I.cartao_insc = C_R.num_insc
            INNER JOIN concurso_gabarito AS C_G ON C_G.id_gabarito = C_I.id_curso
            INNER JOIN CADERNO_PROVA AS C_P ON C_I.id_curso = C_P.id_caderno
            INNER JOIN cursos AS C ON C.id_curso = C_I.id_curso
            WHERE C_R.id_concurso = ? 
            AND C_R.id_insc = ?
            AND (C.OBJETIVA IN ('True', 'true', 'SIM', 'Sim', 'sim', '1', 'S', 'T')
                 OR C.OBJETIVA = 'True')
            ORDER BY C_R.num_insc, C_P.id_caderno_prova
        """
        
        cursor.execute(query, (id_concurso, id_insc))
        dados = cursor.fetchall()
        
        if not dados:
            return False, "Candidato não encontrado ou sem respostas registradas", None
        
        # 2. Processar cada prova do candidato (mesma lógica de calcular_notas_concurso)
        notas_materias = []
        nota_total = 0
        resultados_por_prova = []
        total_calculados = 0
        
        for row in dados:
            id_concurso_row = row[0]
            id_insc_row = row[1]
            id_resposta = row[2]
            id_gabarito = row[3]
            num_insc = row[4]
            respostas = row[5] or ""
            faltosos = row[6] or "1"
            eliminado = row[7] or "1"
            id_curso = row[8]
            gabarito = row[9] or ""
            id_caderno_prova = row[10]
            nome_prova = row[11] or "PROVA OBJETIVA"
            quant_questoes = row[12] or 0
            questao_inicial = row[13] or 1
            questao_final = row[14] or quant_questoes
            peso = row[15] or 1.0
            
            if not gabarito:
                continue
            
            # Calcular nota (mesma lógica de calcular_notas_concurso)
            quant_acertos = 0
            nota_compara = 0
            
            inicio = questao_inicial - 1
            fim = min(questao_final, len(respostas), len(gabarito))
            
            total_questoes_secao = questao_final - questao_inicial + 1
            
            # Só corrige a prova se o candidato estiver PRESENTE e NÃO ELIMINADO
            if faltosos == "1" and eliminado == "1":
                for i in range(inicio, fim):
                    r = respostas[i].upper() if i < len(respostas) else ''
                    g = gabarito[i].upper() if i < len(gabarito) else ''
                    
                    if g == 'N':
                        quant_acertos += 1
                    elif r == g:
                        quant_acertos += 1
                    else:
                        nota_compara += 1
                
                questoes_respondidas = fim - inicio
                questoes_nao_respondidas = total_questoes_secao - questoes_respondidas
                if questoes_nao_respondidas > 0:
                    nota_compara += questoes_nao_respondidas
                
            else:
                quant_acertos = 0
                nota_compara = total_questoes_secao
            
            # Calcular nota
            nota = (quant_acertos * peso) / total_questoes_secao if total_questoes_secao > 0 else 0
            
            # Verificar se já existe registro (mesmo padrão de calcular_notas_concurso)
            cursor.execute("""
                SELECT ID_DESEMPENHO FROM CANDIDATO_DESEMPENHO
                WHERE ID_CONCURSO = ? AND ID_INSC = ? AND ID_PROVA = ?
            """, (id_concurso_row, id_insc_row, id_caderno_prova))
            
            existente = cursor.fetchone()
            
            if existente:
                cursor.execute("""
                    UPDATE CANDIDATO_DESEMPENHO 
                    SET QUANT_QUEST_ACERT = ?, 
                        NOTA = ?, 
                        NOTA_COMPARA = ?
                    WHERE ID_DESEMPENHO = ?
                """, (quant_acertos, nota, nota_compara, existente[0]))
            else:
                cursor.execute("SELECT COALESCE(MAX(ID_DESEMPENHO), 0) + 1 FROM CANDIDATO_DESEMPENHO")
                id_desempenho = cursor.fetchone()[0]
                cursor.execute("""
                    INSERT INTO CANDIDATO_DESEMPENHO 
                    (ID_DESEMPENHO, ID_CONCURSO, ID_INSC, ID_RESPOSTA, ID_GABARITO, 
                     ID_PROVA, PROVA, QUANT_QUEST_ACERT, NOTA, NOTA_COMPARA)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (id_desempenho, id_concurso_row, id_insc_row, id_resposta, id_curso,
                      id_caderno_prova, nome_prova, quant_acertos, nota, nota_compara))
            
            total_calculados += 1
            nota_total += nota
            
            # Armazenar dados para retorno
            notas_materias.append({
                'nome_prova': nome_prova,
                'acertos': quant_acertos,
                'nota': nota,
                'erros': nota_compara,
                'total_questoes': total_questoes_secao,
                'peso': peso
            })
            
            resultados_por_prova.append({
                'id_prova': id_caderno_prova,
                'acertos': quant_acertos,
                'nota': nota,
                'nota_compara': nota_compara
            })
        
        conn.commit()
        
        print(f"✅ Notas recalculadas para candidato {id_insc}: {total_calculados} provas processadas, Nota Total: {nota_total:.2f}")
        
        return True, f"Notas recalculadas! {total_calculados} provas processadas.", {
            'nota_total': nota_total,
            'notas_materias': notas_materias,
            'resultados_por_prova': resultados_por_prova,
            'total_provas': total_calculados
        }
        
    except Exception as e:
        print(f"❌ Erro ao recalcular notas do candidato: {e}")
        traceback.print_exc()
        conn.rollback()
        return False, f"Erro ao recalcular: {str(e)}", None