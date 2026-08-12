from datetime import datetime, date
import traceback
import unicodedata


def normalizar_texto(texto):
    if not texto:
        return ""
    texto = unicodedata.normalize('NFKD', texto.upper())
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    return texto.strip()


def buscar_candidato_por_inscricao(conn, id_concurso, numero_inscricao):
    """Busca candidato pelo número de inscrição (CARTAO_INSC)"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ci.ID_INSC,
            ci.NOME,
            ci.CPF,
            ci.DATANASC,
            c.ID_CURSO,
            c.CURSO as NOME_CARGO,
            c.NIVEL,
            lc.POSICAO,
            lc.SITUACAO,
            lc.MEDIA_GERAL as NOTA_TOTAL
        FROM CANDIDATO_INSCRICAO ci
        INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        LEFT JOIN LISTAGEM_CANDIDATOS lc ON lc.ID_INSC = ci.ID_INSC AND lc.ID_CONCURSO = ci.ID_CONCURSO
        WHERE ci.ID_CONCURSO = ? AND ci.CARTAO_INSC = ?
    """, (id_concurso, numero_inscricao))
    return cursor.fetchone()


def buscar_candidato_por_cpf(conn, id_concurso, cpf):
    """Busca candidato pelo CPF"""
    cursor = conn.cursor()
    cpf_limpo = cpf.replace('.', '').replace('-', '').replace(' ', '')
    
    cursor.execute("""
        SELECT 
            ci.ID_INSC,
            ci.NOME,
            ci.CPF,
            ci.DATANASC,
            c.ID_CURSO,
            c.CURSO as NOME_CARGO,
            c.NIVEL,
            lc.POSICAO,
            lc.SITUACAO,
            lc.MEDIA_GERAL as NOTA_TOTAL
        FROM CANDIDATO_INSCRICAO ci
        INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        LEFT JOIN LISTAGEM_CANDIDATOS lc ON lc.ID_INSC = ci.ID_INSC AND lc.ID_CONCURSO = ci.ID_CONCURSO
        WHERE ci.ID_CONCURSO = ? AND REPLACE(REPLACE(ci.CPF, '.', ''), '-', '') = ?
    """, (id_concurso, cpf_limpo))
    return cursor.fetchone()


def buscar_notas_candidato(conn, id_insc):
    """Busca todas as notas do candidato por prova/matéria"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            cp.PROVA as NOME_PROVA,
            cd.ID_PROVA,
            COALESCE(cd.QUANT_QUEST_ACERT, 0) as ACERTOS,
            COALESCE(cd.NOTA, 0) as NOTA_OBTIDA,
            COALESCE(cd.NOTA_COMPARA, 0) as QUANT_ERROS,
            cr.RESPOSTAS as RESPOSTAS_CANDIDATO,
            cp.QUESTAO as TOTAL_QUESTOES,
            cp.PESO
        FROM CANDIDATO_DESEMPENHO cd
        INNER JOIN CONCURSO_PROVA cp ON cd.ID_PROVA = cp.ID_CONCURSO_PROVA
        LEFT JOIN CANDIDATO_RESPOSTAS cr ON cr.ID_INSC = cd.ID_INSC
        WHERE cd.ID_INSC = ?
        ORDER BY ID_PROVA
    """, (id_insc,))
    
    resultados = cursor.fetchall()
    
    print(f"\n📊 NOTAS DO CANDIDATO (ID_INSC: {id_insc})")
    print(f"{'='*60}")
    
    notas_formatadas = []
    for row in resultados:
        nome_prova = row[0]
        id_prova = row[1]
        acertos = row[2] if row[2] else 0
        nota = row[3] if row[3] else 0
        erros = row[4] if row[4] else 0
        respostas = row[5] if row[5] else ""
        questao_str = row[6] if row[6] else "0"
        peso = row[7] if row[7] else 0
        
        # Extrair o número total de questões do campo QUESTAO (ex: "1 a 40" -> 40)
        try:
            if isinstance(questao_str, str) and 'a' in questao_str:
                # Formato "1 a 40" - pegar o último número
                partes = questao_str.split('a')
                if len(partes) > 1:
                    total_questoes = int(partes[-1].strip())
                else:
                    total_questoes = int(questao_str)
            else:
                total_questoes = int(questao_str)
        except (ValueError, TypeError):
            total_questoes = 0
        
        try:
            peso = float(peso)
        except (ValueError, TypeError):
            peso = 0
        
        try:
            acertos = int(acertos)
        except (ValueError, TypeError):
            acertos = 0
        
        try:
            nota = float(nota)
        except (ValueError, TypeError):
            nota = 0
        
        try:
            erros = int(erros)
        except (ValueError, TypeError):
            erros = 0
        
        percentual = (acertos / total_questoes * 100) if total_questoes > 0 else 0
        
        print(f"\n  📚 Matéria: {nome_prova}")
        print(f"     ID Prova: {id_prova}")
        print(f"     Questões: {questao_str} -> {total_questoes} questões")
        print(f"     Acertos: {acertos}/{total_questoes} ({percentual:.1f}%)")
        print(f"     Nota: {nota:.2f}")
        print(f"     Erros: {erros}")
        print(f"     Peso: {peso}")
        
        notas_formatadas.append((
            nome_prova,
            id_prova,
            acertos,
            nota,
            erros,
            respostas,
            total_questoes,
            peso
        ))
    
    return notas_formatadas


def buscar_gabarito_oficial(conn, id_curso):
    """Busca o gabarito oficial usando ID_GABARITO = ID_CURSO"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT GABARITO
        FROM CONCURSO_GABARITO
        WHERE ID_GABARITO = ?
    """, (id_curso,))
    resultado = cursor.fetchone()
    return resultado[0] if resultado else ""


def buscar_peso_prova(conn, id_prova, id_curso):
    """
    Busca o peso e total de questões de uma prova
    """
    cursor = conn.cursor()
    
    # Buscar o nível do cargo
    cursor.execute("""
        SELECT NIVEL
        FROM CURSOS
        WHERE ID_CURSO = ?
    """, (id_curso,))
    resultado_nivel = cursor.fetchone()
    nivel = resultado_nivel[0] if resultado_nivel else None
    
    # Buscar dados da prova na tabela CONCURSO_PROVA
    cursor.execute("""
        SELECT PESO, QUESTAO
        FROM CONCURSO_PROVA
        WHERE ID_CONCURSO_PROVA = ? AND NIVEL = ?
    """, (id_prova, nivel))
    resultado = cursor.fetchone()
    
    if resultado:
        peso = float(resultado[0]) if resultado[0] else 0
        questao_str = resultado[1] if resultado[1] else "0"
        
        # Extrair o número total de questões do campo QUESTAO
        try:
            if isinstance(questao_str, str) and 'a' in questao_str:
                partes = questao_str.split('a')
                if len(partes) > 1:
                    total_questoes = int(partes[-1].strip())
                else:
                    total_questoes = int(questao_str)
            else:
                total_questoes = int(questao_str)
        except (ValueError, TypeError):
            total_questoes = 0
        
        return peso, total_questoes
    
    # Fallback: buscar da CADERNO_PROVA se não encontrar
    cursor.execute("""
        SELECT PESO, QUANT_QUESTOES
        FROM CADERNO_PROVA
        WHERE ID_CADERNO_PROVA = ?
    """, (id_prova,))
    fallback = cursor.fetchone()
    if fallback:
        peso = float(fallback[0]) if fallback[0] else 0
        total_questoes = int(fallback[1]) if fallback[1] else 0
        return peso, total_questoes
    
    return 0, 0


def atualizar_gabarito_candidato(conn, id_insc, id_prova, novo_gabarito):
    """
    Atualiza o gabarito do candidato e recalcula a nota para uma prova específica
    CORRIGIDO: Respeita a regra do 'N' (questão anulada)
    """
    try:
        cursor = conn.cursor()
        
        # Buscar ID_CURSO do candidato
        cursor.execute("""
            SELECT ID_CURSO
            FROM CANDIDATO_INSCRICAO
            WHERE ID_INSC = ?
        """, (id_insc,))
        resultado_curso = cursor.fetchone()
        id_curso = resultado_curso[0] if resultado_curso else None
        
        if not id_curso:
            print(f"❌ ID_CURSO não encontrado para ID_INSC: {id_insc}")
            return False, 0, 0, 0
        
        # Buscar gabarito oficial
        cursor.execute("""
            SELECT GABARITO
            FROM CONCURSO_GABARITO
            WHERE ID_GABARITO = ?
        """, (id_curso,))
        resultado_oficial = cursor.fetchone()
        gabarito_oficial = resultado_oficial[0] if resultado_oficial else ""
        
        if not gabarito_oficial:
            print(f"❌ Gabarito oficial não encontrado para ID_CURSO: {id_curso}")
            return False, 0, 0, 0
        
        # Buscar dados da prova (peso e total de questões)
        peso, total_questoes = buscar_peso_prova(conn, id_prova, id_curso)
        
        if total_questoes == 0:
            print(f"❌ Total de questões = 0 para ID_PROVA: {id_prova}")
            return False, 0, 0, 0
        
        # Buscar FALTOSOS do candidato
        cursor.execute("""
            SELECT FALTOSOS
            FROM CANDIDATO_RESPOSTAS
            WHERE ID_INSC = ?
        """, (id_insc,))
        resultado_faltosos = cursor.fetchone()
        faltosos = resultado_faltosos[0] if resultado_faltosos else "1"
        
        # Buscar nome da prova
        cursor.execute("""
            SELECT PROVA
            FROM CADERNO_PROVA
            WHERE ID_CADERNO_PROVA = ?
        """, (id_prova,))
        resultado_nome = cursor.fetchone()
        nome_prova = resultado_nome[0] if resultado_nome else "PROVA OBJETIVA"
        
        print(f"\n📊 Dados para cálculo:")
        print(f"  ID_INSC: {id_insc}")
        print(f"  ID_PROVA: {id_prova}")
        print(f"  Prova: {nome_prova}")
        print(f"  Total Questões: {total_questoes}")
        print(f"  Peso: {peso}")
        print(f"  FALTOSOS: {faltosos} (1=presente, 0=ausente)")
        
        # Converter para os tipos corretos
        total_questoes = int(total_questoes)
        peso = float(peso)
        
        # Recalcular acertos e erros
        quant_acertos = 0
        nota_compara = 0
        
        if faltosos == "1":  # Candidato presente
            for i in range(min(len(novo_gabarito), total_questoes, len(gabarito_oficial))):
                r = novo_gabarito[i].upper() if i < len(novo_gabarito) else ''
                g = gabarito_oficial[i].upper() if i < len(gabarito_oficial) else ''
                
                # REGRA: Se o gabarito for 'N' (questão anulada), conta como acerto
                if g == 'N':
                    quant_acertos += 1
                elif r == g:
                    quant_acertos += 1
                else:
                    nota_compara += 1
            
            # Questões não respondidas contam como erro
            questoes_nao_respondidas = total_questoes - min(len(novo_gabarito), total_questoes)
            if questoes_nao_respondidas > 0:
                nota_compara += questoes_nao_respondidas
        else:
            # Candidato ausente
            quant_acertos = 0
            nota_compara = total_questoes
        
        # Calcular nota (acertos * peso) / total_questoes
        nota = (quant_acertos * peso) / total_questoes if total_questoes > 0 else 0
        
        print(f"\n📈 Resultado do cálculo:")
        print(f"  Acertos: {quant_acertos}/{total_questoes}")
        print(f"  Erros: {nota_compara}")
        print(f"  Nota: {nota:.2f}")
        
        # =========================================================
        # 1. ATUALIZAR CANDIDATO_DESEMPENHO
        # =========================================================
        cursor.execute("""
            SELECT ID_DESEMPENHO FROM CANDIDATO_DESEMPENHO
            WHERE ID_INSC = ? AND ID_PROVA = ?
        """, (id_insc, id_prova))
        existente = cursor.fetchone()
        
        if existente:
            cursor.execute("""
                UPDATE CANDIDATO_DESEMPENHO
                SET QUANT_QUEST_ACERT = ?,
                    NOTA_COMPARA = ?,
                    NOTA = ?
                WHERE ID_INSC = ? AND ID_PROVA = ?
            """, (quant_acertos, nota_compara, nota, id_insc, id_prova))
            print(f"✅ CANDIDATO_DESEMPENHO atualizado")
        else:
            cursor.execute("SELECT COALESCE(MAX(ID_DESEMPENHO), 0) + 1 FROM CANDIDATO_DESEMPENHO")
            id_desempenho = cursor.fetchone()[0]
            cursor.execute("""
                INSERT INTO CANDIDATO_DESEMPENHO 
                (ID_DESEMPENHO, ID_CONCURSO, ID_INSC, ID_RESPOSTA, ID_GABARITO, 
                 ID_PROVA, PROVA, QUANT_QUEST_ACERT, NOTA, NOTA_COMPARA)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (id_desempenho, None, id_insc, None, id_curso,
                  id_prova, nome_prova, quant_acertos, nota, nota_compara))
            print(f"✅ CANDIDATO_DESEMPENHO inserido")
        
        # =========================================================
        # 2. ATUALIZAR CANDIDATO_RESPOSTAS
        # =========================================================
        cursor.execute("""
            SELECT ID_RESPOSTA FROM CANDIDATO_RESPOSTAS
            WHERE ID_INSC = ?
        """, (id_insc,))
        existe_resposta = cursor.fetchone()
        
        if existe_resposta:
            cursor.execute("""
                UPDATE CANDIDATO_RESPOSTAS
                SET RESPOSTAS = ?, 
                    FALTOSOS = '1',
                    STATUS = 'EDITADO'
                WHERE ID_INSC = ?
            """, (novo_gabarito, id_insc))
            print(f"✅ CANDIDATO_RESPOSTAS atualizado (ID_INSC: {id_insc})")
        else:
            cursor.execute("SELECT COALESCE(MAX(ID_RESPOSTA), 0) + 1 FROM CANDIDATO_RESPOSTAS")
            next_id = cursor.fetchone()[0]
            cursor.execute("""
                INSERT INTO CANDIDATO_RESPOSTAS 
                (ID_RESPOSTA, ID_CONCURSO, ID_GABARITO, ID_CADERNO, ID_INSC, RESPOSTAS, STATUS, FALTOSOS)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (next_id, None, id_curso, id_prova, id_insc, novo_gabarito, 'EDITADO', '1'))
            print(f"✅ CANDIDATO_RESPOSTAS inserido")
        
        conn.commit()
        
        return True, quant_acertos, nota_compara, nota
    except Exception as e:
        print(f"❌ Erro ao atualizar gabarito: {e}")
        traceback.print_exc()
        conn.rollback()
        return False, 0, 0, 0


def recalcular_nota_total_candidato(conn, id_insc):
    """Recalcula a nota total do candidato somando todas as provas"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT SUM(NOTA)
        FROM CANDIDATO_DESEMPENHO
        WHERE ID_INSC = ?
    """, (id_insc,))
    resultado = cursor.fetchone()
    return resultado[0] if resultado[0] else 0


def atualizar_listagem_candidato(conn, id_insc, id_concurso, nova_nota_total):
    """Atualiza a LISTAGEM_CANDIDATOS com a nova nota total"""
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE LISTAGEM_CANDIDATOS
        SET MEDIA_GERAL = ?, NOTAOBJETIVA = ?
        WHERE ID_INSC = ? AND ID_CONCURSO = ?
    """, (nova_nota_total, nova_nota_total, id_insc, id_concurso))
    conn.commit()


def recalcular_classificacao_curso(conn, id_concurso, id_curso):
    """Recalcula a classificação de um curso específico apenas"""
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT ID_INSC, MEDIA_GERAL
            FROM LISTAGEM_CANDIDATOS
            WHERE ID_CONCURSO = ? AND ID_CURSO = ?
            ORDER BY MEDIA_GERAL DESC, ID_INSC
        """, (id_concurso, id_curso))
        
        candidatos = cursor.fetchall()
        
        print(f"Recalculando classificação do curso ID {id_curso} - {len(candidatos)} candidatos")
        
        for posicao, (id_insc, nota) in enumerate(candidatos, 1):
            cursor.execute("""
                UPDATE LISTAGEM_CANDIDATOS
                SET POSICAO = ?, SEQUENCIAL = ?
                WHERE ID_INSC = ? AND ID_CONCURSO = ?
            """, (posicao, posicao, id_insc, id_concurso))
            if posicao <= 10:  # Mostrar apenas os primeiros 10
                print(f"  Candidato {id_insc}: Nota {nota:.2f} -> Posição {posicao}")
        
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro ao recalcular classificação: {e}")
        traceback.print_exc()
        conn.rollback()
        return False


def buscar_nova_posicao(conn, id_insc, id_concurso):
    """Busca a nova posição e situação do candidato após reclassificação"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT POSICAO, SITUACAO, MEDIA_GERAL
        FROM LISTAGEM_CANDIDATOS
        WHERE ID_INSC = ? AND ID_CONCURSO = ?
    """, (id_insc, id_concurso))
    return cursor.fetchone()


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