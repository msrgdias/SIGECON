# views/integracao/importar_teleform.py
import flet as ft
import os
import csv
import re
import threading
import asyncio
import tempfile
from datetime import datetime


def extrair_id_concurso(titulo_concurso):
    """Extrai o ID do concurso do título"""
    if not titulo_concurso:
        return None
    
    if str(titulo_concurso).isdigit():
        return str(titulo_concurso)
    
    match = re.match(r'^(\d+)\s*[-–]\s*', str(titulo_concurso))
    if match:
        return match.group(1)
    
    match = re.search(r'\b(\d+)\b', str(titulo_concurso))
    if match:
        return match.group(1)
    
    return None


def buscar_proximo_id_resposta(conn):
    """Busca o próximo ID_RESPOSTA disponível"""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COALESCE(MAX(ID_RESPOSTA), 0) + 1 FROM CANDIDATO_RESPOSTAS")
        resultado = cursor.fetchone()
        return resultado[0] if resultado else 1
    except Exception as e:
        print(f"Erro ao buscar próximo ID_RESPOSTA: {e}")
        return 1


def limpar_valor_csv(valor):
    """Remove aspas e espaços extras de um valor CSV"""
    if not valor:
        return ""
    valor = valor.strip()
    if valor.startswith('"') and valor.endswith('"'):
        valor = valor[1:-1]
    if valor.startswith("'") and valor.endswith("'"):
        valor = valor[1:-1]
    return valor.strip()


def inserir_resposta(conn, dados):
    """Insere uma resposta na tabela CANDIDATO_RESPOSTAS"""
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO CANDIDATO_RESPOSTAS 
            (ID_RESPOSTA, ID_CADERNO, NUM_INSC, RESPOSTAS, FALTOSOS, ELIMINADO)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            dados['id_resposta'],
            dados['id_caderno'],
            dados['num_insc'],
            dados['respostas'],
            dados['faltosos'],
            dados['eliminado']
        ))
        conn.commit()
        return True
    except Exception as e:
        print(f"❌ Erro ao inserir resposta: {e}")
        conn.rollback()
        return False


def atualizar_dados_apos_importacao(conn, id_concurso):
    """Realiza as atualizações após a importação"""
    cursor = conn.cursor()
    resultados = []
    
    print("\n" + "="*60)
    print("📊 ATUALIZANDO DADOS APÓS IMPORTAÇÃO")
    print("="*60)
    
    try:
        # 1. Atualizar ID_CONCURSO, STATUS, SENSOR, ID_GABARITO
        print("\n1. Atualizando ID_CONCURSO, STATUS, SENSOR, ID_GABARITO...")
        cursor.execute("""
            UPDATE CANDIDATO_RESPOSTAS 
            SET ID_CONCURSO = ?, STATUS = 0, SENSOR = 0, ID_GABARITO = 0
            WHERE ID_CONCURSO IS NULL OR ID_CONCURSO = 0
        """, (id_concurso,))
        registros_atualizados = cursor.rowcount
        conn.commit()
        print(f"   ✅ {registros_atualizados} registros atualizados")
        resultados.append(f"Atualizados {registros_atualizados} registros com ID_CONCURSO")
        
        # 2. Buscar ID_INSC baseado no CARTÃO_INSC
        print("\n2. Buscando correspondência entre NUM_INSC e CARTÃO_INSC...")
        
        cursor.execute("""
            SELECT ID_INSC, CARTAO_INSC 
            FROM CANDIDATO_INSCRICAO 
            WHERE ID_CONCURSO = ?
        """, (id_concurso,))
        
        candidatos = cursor.fetchall()
        
        mapa_inscricoes = {}
        for row in candidatos:
            id_insc = row[0]
            cartao_insc = row[1]
            if cartao_insc:
                cartao_limpo = str(cartao_insc).lstrip('0')
                mapa_inscricoes[cartao_limpo] = id_insc
                mapa_inscricoes[str(cartao_insc)] = id_insc
        
        print(f"   📋 {len(mapa_inscricoes)} candidatos encontrados")
        
        cursor.execute("""
            SELECT ID_RESPOSTA, NUM_INSC 
            FROM CANDIDATO_RESPOSTAS 
            WHERE ID_INSC IS NULL OR ID_INSC = 0
        """)
        
        respostas_sem_insc = cursor.fetchall()
        print(f"   📋 {len(respostas_sem_insc)} respostas sem ID_INSC")
        
        atualizados = 0
        nao_encontrados = 0
        
        for row in respostas_sem_insc:
            id_resposta = row[0]
            num_insc = str(row[1]).lstrip('0') if row[1] else ""
            
            if num_insc in mapa_inscricoes:
                id_insc = mapa_inscricoes[num_insc]
                cursor.execute("""
                    UPDATE CANDIDATO_RESPOSTAS 
                    SET ID_INSC = ?
                    WHERE ID_RESPOSTA = ?
                """, (id_insc, id_resposta))
                atualizados += 1
            else:
                nao_encontrados += 1
        
        conn.commit()
        print(f"   ✅ {atualizados} respostas atualizadas com ID_INSC")
        print(f"   ⚠️ {nao_encontrados} respostas sem correspondência")
        resultados.append(f"Atualizados {atualizados} registros com ID_INSC")
        resultados.append(f"{nao_encontrados} registros sem correspondência")
        
        return True, resultados
        
    except Exception as e:
        print(f"❌ Erro na atualização: {e}")
        conn.rollback()
        return False, [f"Erro: {str(e)}"]


def validar_respostas(respostas):
    """Valida e limpa as respostas"""
    if not respostas:
        return ""
    respostas = respostas.upper()
    respostas_validas = re.sub(r'[^A-E_*]', '', respostas)
    return respostas_validas


def contem_letras_validas(respostas):
    """Verifica se a resposta contém pelo menos uma das letras A, B, C, D, E"""
    if not respostas:
        return False
    return bool(re.search(r'[A-E]', respostas))


def pluralizar(count, singular, plural):
    """Retorna a palavra no singular ou plural conforme a contagem"""
    return singular if count == 1 else plural


async def processar_arquivo_csv_async(conn, caminho_arquivo, id_concurso, update_progress):
    """Processa o arquivo CSV do TeleForm com atualização de progresso assíncrona"""
    
    if not os.path.exists(caminho_arquivo):
        return False, f"Arquivo não encontrado: {caminho_arquivo}", 0
    
    try:
        # Contar linhas
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            total_linhas = sum(1 for _ in f) - 1
        
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            cabecalho = next(reader)
            print(f"Cabeçalho encontrado: {cabecalho}")
            
            next_id = buscar_proximo_id_resposta(conn)
            
            total_processados = 0
            total_erros = 0
            erros = []
            
            for idx, row in enumerate(reader, 1):
                if not row or len(row) < 5:
                    erros.append(f"Linha {idx}: Formato inválido")
                    total_erros += 1
                    continue
                
                try:
                    num_insc = limpar_valor_csv(row[0]) if len(row) > 0 else ""
                    id_caderno = limpar_valor_csv(row[1]) if len(row) > 1 else ""
                    faltosos = limpar_valor_csv(row[2]) if len(row) > 2 else "0"
                    respostas = limpar_valor_csv(row[3]) if len(row) > 3 else ""
                    eliminado = limpar_valor_csv(row[4]) if len(row) > 4 else "0"
                    
                    if not num_insc:
                        erros.append(f"Linha {idx}: Número de inscrição não informado")
                        total_erros += 1
                        continue
                    
                    respostas = validar_respostas(respostas)
                    faltosos = "1" if faltosos in ["1", "S", "SIM", "TRUE", "True", "true"] else "0"
                    eliminado = "1" if eliminado in ["1", "S", "SIM", "TRUE", "True", "true"] else "0"
                    
                    dados = {
                        'id_resposta': next_id,
                        'id_caderno': id_caderno,
                        'num_insc': num_insc,
                        'respostas': respostas,
                        'faltosos': faltosos,
                        'eliminado': eliminado
                    }
                    
                    if inserir_resposta(conn, dados):
                        total_processados += 1
                        next_id += 1
                    else:
                        erros.append(f"Linha {idx}: Erro ao inserir")
                        total_erros += 1
                    
                    # Atualizar progresso a cada 10 linhas
                    if idx % 10 == 0:
                        percentual = (idx / total_linhas) * 100
                        await update_progress(percentual, f"Processando: {idx}/{total_linhas}")
                    
                except Exception as e:
                    erros.append(f"Linha {idx}: {str(e)}")
                    total_erros += 1
            
            conn.commit()
            
            mensagem = f"Processados: {total_processados} registros | Erros: {total_erros}"
            if erros:
                mensagem += f"\nPrimeiros erros: {erros[:3]}"
            
            return True, mensagem, total_processados
            
    except Exception as e:
        conn.rollback()
        return False, f"Erro ao processar arquivo: {str(e)}", 0


def limpar_todas_respostas(conn, id_concurso):
    """Remove todas as respostas do concurso"""
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM CANDIDATO_RESPOSTAS WHERE ID_CONCURSO = ?", (id_concurso,))
        registros = cursor.rowcount
        conn.commit()
        return registros
    except Exception as e:
        print(f"Erro ao limpar respostas: {e}")
        conn.rollback()
        return 0


def gerar_relatorio_txt(resultados, nome_concurso, id_concurso, conn=None):
    """Gera um arquivo TXT temporário com o relatório detalhado das verificações"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    nome_arquivo = f"verificacao_teleform_{timestamp}.txt"
    caminho_arquivo = os.path.join(tempfile.gettempdir(), nome_arquivo)
    
    # Buscar dados dos candidatos para os eliminados
    dados_eliminados = {}
    if conn and resultados['eliminados']['count'] > 0:
        try:
            cursor = conn.cursor()
            for row in resultados['eliminados']['data']:
                num_insc = row[1]
                if num_insc:
                    cursor.execute("""
                        SELECT CI.NOME, CI.CPF, C.CURSO
                        FROM CANDIDATO_INSCRICAO CI
                        INNER JOIN CURSOS C ON C.ID_CURSO = CI.ID_CURSO
                        WHERE CI.CARTAO_INSC = ? AND CI.ID_CONCURSO = ?
                    """, (num_insc, id_concurso))
                    resultado = cursor.fetchone()
                    if resultado:
                        dados_eliminados[num_insc] = {
                            'nome': resultado[0] or "N/A",
                            'cpf': resultado[1] or "N/A",
                            'curso': resultado[2] or "N/A"
                        }
        except Exception as e:
            print(f"Erro ao buscar dados dos eliminados: {e}")
    
    with open(caminho_arquivo, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("RELATÓRIO DE VERIFICAÇÃO DE DADOS - TELEFORM\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Concurso: {nome_concurso}\n")
        f.write(f"ID do Concurso: {id_concurso}\n")
        f.write(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        f.write("\n" + "=" * 80 + "\n\n")
        
        # 1. CARTÕES NÃO VINCULADOS
        f.write("1. CARTÕES NÃO VINCULADOS (ID_INSC = NULL/0)\n")
        f.write("-" * 60 + "\n")
        count = resultados['nao_vinculados']['count']
        f.write(f"Total: {count} registros\n\n")
        if count > 0:
            f.write("ID_RESPOSTA | NUM_INSC | ID_CADERNO | FALTOSOS | ELIMINADO\n")
            f.write("-" * 60 + "\n")
            for row in resultados['nao_vinculados']['data']:
                f.write(f"{row[0]} | {row[1]} | {row[2]} | {row[3]} | {row[4]}\n")
        f.write("\n" + "-" * 60 + "\n\n")
        
        # 2. REGISTROS DUPLICADOS
        f.write("2. REGISTROS DUPLICADOS\n")
        f.write("-" * 60 + "\n")
        count = resultados['duplicados']['count']
        f.write(f"Total: {count} grupos de registros duplicados\n\n")
        if count > 0:
            f.write("ID_INSC | NUM_INSC | QUANTIDADE\n")
            f.write("-" * 60 + "\n")
            for row in resultados['duplicados']['data']:
                f.write(f"{row[0]} | {row[1]} | {row[2]}\n")
        f.write("\n" + "-" * 60 + "\n\n")
        
        # 3. PRESENTE COM RESPOSTAS INVÁLIDAS
        f.write("3. PRESENTE COM RESPOSTAS INVÁLIDAS (FALTOSOS=1 com respostas sem A-E)\n")
        f.write("-" * 60 + "\n")
        count = resultados['presente_respostas_invalidas']['count']
        f.write(f"Total: {count} registros\n\n")
        if count > 0:
            f.write("ID_RESPOSTA | NUM_INSC | RESPOSTAS | FALTOSOS | ELIMINADO\n")
            f.write("-" * 60 + "\n")
            for row in resultados['presente_respostas_invalidas']['data']:
                respostas = row[2] if row[2] else "(vazio)"
                f.write(f"{row[0]} | {row[1]} | {respostas} | {row[3]} | {row[4]}\n")
        f.write("\n" + "-" * 60 + "\n\n")
        
        # 4. FALTOSO COM RESPOSTAS VÁLIDAS
        f.write("4. FALTOSO COM RESPOSTAS VÁLIDAS (FALTOSOS=0 com respostas contendo A-E)\n")
        f.write("-" * 60 + "\n")
        count = resultados['faltoso_respostas_validas']['count']
        f.write(f"Total: {count} registros\n\n")
        if count > 0:
            f.write("ID_RESPOSTA | NUM_INSC | RESPOSTAS | FALTOSOS | ELIMINADO\n")
            f.write("-" * 60 + "\n")
            for row in resultados['faltoso_respostas_validas']['data']:
                respostas = row[2] if row[2] else "(vazio)"
                f.write(f"{row[0]} | {row[1]} | {respostas} | {row[3]} | {row[4]}\n")
        f.write("\n" + "-" * 60 + "\n\n")
        
        # 5. CANDIDATOS ATIVOS SEM CARTÃO
        f.write("5. CANDIDATOS ATIVOS SEM CARTÃO IMPORTADO\n")
        f.write("-" * 60 + "\n")
        count = resultados['candidatos_sem_cartao']['count']
        f.write(f"Total: {count} candidatos\n\n")
        if count > 0:
            f.write("ID_INSC | CARTAO_INSC | NOME | CPF | CURSO\n")
            f.write("-" * 60 + "\n")
            for row in resultados['candidatos_sem_cartao']['data']:
                f.write(f"{row[0]} | {row[1]} | {row[2]} | {row[3]} | {row[4]}\n")
        f.write("\n" + "-" * 60 + "\n\n")
        
        # 6. RESPOSTAS COM CARACTERES INVÁLIDOS
        f.write("6. RESPOSTAS COM CARACTERES INVÁLIDOS (exceto A-E, _, *)\n")
        f.write("-" * 60 + "\n")
        count = resultados['respostas_invalidas']['count']
        f.write(f"Total: {count} registros\n\n")
        if count > 0:
            f.write("ID_RESPOSTA | NUM_INSC | RESPOSTAS | FALTOSOS\n")
            f.write("-" * 60 + "\n")
            for row in resultados['respostas_invalidas']['data']:
                respostas = row[2] if row[2] else "(vazio)"
                f.write(f"{row[0]} | {row[1]} | {respostas} | {row[3]}\n")
        f.write("\n" + "-" * 60 + "\n\n")
        
        # 7. CADERNOS INVÁLIDOS
        f.write("7. CADERNOS INVÁLIDOS (NULL, vazio ou '0')\n")
        f.write("-" * 60 + "\n")
        count = resultados['cadernos_invalidos']['count']
        f.write(f"Total: {count} registros\n\n")
        if count > 0:
            f.write("ID_RESPOSTA | NUM_INSC | ID_CADERNO\n")
            f.write("-" * 60 + "\n")
            for row in resultados['cadernos_invalidos']['data']:
                caderno = row[2] if row[2] else "(vazio)"
                f.write(f"{row[0]} | {row[1]} | {caderno}\n")
        f.write("\n" + "-" * 60 + "\n\n")
        
        # 8. REGISTROS ELIMINADOS (ELIMINADO=0) - COM NOME, CPF E CURSO
        f.write("8. REGISTROS ELIMINADOS (ELIMINADO=0)\n")
        f.write("-" * 60 + "\n")
        count = resultados['eliminados']['count']
        f.write(f"Total: {count} registros\n\n")
        if count > 0:
            f.write("ID_RESPOSTA | NUM_INSC | NOME | CPF | CURSO | FALTOSOS\n")
            f.write("-" * 60 + "\n")
            for row in resultados['eliminados']['data']:
                num_insc = row[1]
                dados = dados_eliminados.get(num_insc, {})
                nome = dados.get('nome', 'N/A')
                cpf = dados.get('cpf', 'N/A')
                curso = dados.get('curso', 'N/A')
                f.write(f"{row[0]} | {num_insc} | {nome} | {cpf} | {curso} | {row[3]}\n")
        f.write("\n" + "-" * 60 + "\n\n")
        
        # 9. ESTATÍSTICAS
        f.write("9. ESTATÍSTICAS GERAIS\n")
        f.write("-" * 60 + "\n")
        f.write(f"TOTAL DE REGISTROS: {resultados['estatisticas']['total']}\n")
        f.write(f"PRESENTES (FALTOSOS=1): {resultados['estatisticas']['presentes']}\n")
        f.write(f"FALTOSOS (FALTOSOS=0): {resultados['estatisticas']['faltosos']}\n")
        f.write(f"NÃO ELIMINADOS (ELIMINADO=1): {resultados['estatisticas']['nao_eliminados']}\n")
        f.write(f"ELIMINADOS (ELIMINADO=0): {resultados['estatisticas']['eliminados']}\n")
        f.write("\n" + "-" * 60 + "\n\n")
        
        # 10. RESUMO
        f.write("10. RESUMO DE INCONSISTÊNCIAS\n")
        f.write("-" * 60 + "\n")
        total_inconsistencias = (
            resultados['nao_vinculados']['count'] +
            resultados['duplicados']['count'] +
            resultados['presente_respostas_invalidas']['count'] +
            resultados['faltoso_respostas_validas']['count'] +
            resultados['candidatos_sem_cartao']['count'] +
            resultados['respostas_invalidas']['count'] +
            resultados['cadernos_invalidos']['count']
        )
        f.write(f"TOTAL DE INCONSISTÊNCIAS ENCONTRADAS: {total_inconsistencias}\n\n")
        
        if total_inconsistencias == 0:
            f.write("✅ TODAS AS VERIFICAÇÕES ESTÃO OK! NENHUMA INCONSISTÊNCIA ENCONTRADA.\n")
        else:
            f.write("⚠️ INCONSISTÊNCIAS ENCONTRADAS! VERIFIQUE OS DETALHES ACIMA.\n")
        
        f.write("\n" + "=" * 80 + "\n")
        f.write(f"Relatório gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        f.write("=" * 80 + "\n")
    
    return caminho_arquivo


def realizar_verificacoes(conn, id_concurso, update_progress=None):
    """
    Realiza todas as verificações de integridade dos dados
    """
    cursor = conn.cursor()
    resultados = {}
    
    print("\n" + "="*70)
    print("🔍 INICIANDO VERIFICAÇÕES DE INTEGRIDADE")
    print("="*70)
    
    # 1. VERIFICA CARTÕES NÃO VINCULADOS
    if update_progress:
        update_progress(10, "Verificando cartões não vinculados...")
    print("\n1. VERIFICANDO CARTÕES NÃO VINCULADOS...")
    cursor.execute("""
        SELECT ID_RESPOSTA, NUM_INSC, ID_CADERNO, FALTOSOS, ELIMINADO
        FROM CANDIDATO_RESPOSTAS 
        WHERE ID_INSC IS NULL OR ID_INSC = 0
        ORDER BY NUM_INSC
    """)
    cartoes_nao_vinculados = cursor.fetchall()
    resultados['nao_vinculados'] = {
        'count': len(cartoes_nao_vinculados),
        'data': cartoes_nao_vinculados
    }
    count = len(cartoes_nao_vinculados)
    print(f"   📋 {count} {pluralizar(count, 'registro', 'registros')} com ID_INSC = NULL/0")
    
    # 2. VERIFICA RESPOSTAS DUPLICADAS
    if update_progress:
        update_progress(20, "Verificando registros duplicados...")
    print("\n2. VERIFICANDO REGISTROS DUPLICADOS...")
    cursor.execute("""
        SELECT ID_INSC, NUM_INSC, COUNT(*) as QUANTIDADE
        FROM CANDIDATO_RESPOSTAS 
        WHERE ID_INSC IS NOT NULL AND ID_INSC != 0
        GROUP BY ID_INSC, NUM_INSC 
        HAVING COUNT(*) > 1 
        ORDER BY NUM_INSC
    """)
    duplicados = cursor.fetchall()
    resultados['duplicados'] = {
        'count': len(duplicados),
        'data': duplicados
    }
    count = len(duplicados)
    print(f"   📋 {count} {pluralizar(count, 'grupo', 'grupos')} de registros duplicados")
    
    # 3. VERIFICA PRESENTE COM RESPOSTAS INVÁLIDAS
    if update_progress:
        update_progress(30, "Verificando presentes com respostas inválidas...")
    print("\n3. VERIFICANDO PRESENTE COM RESPOSTAS INVÁLIDAS...")
    cursor.execute("""
        SELECT ID_RESPOSTA, NUM_INSC, RESPOSTAS, FALTOSOS, ELIMINADO
        FROM CANDIDATO_RESPOSTAS 
        WHERE FALTOSOS = '1'
        AND RESPOSTAS IS NOT NULL
        AND RESPOSTAS != ''
        ORDER BY NUM_INSC
    """)
    presente_raw = cursor.fetchall()
    
    presente_respostas_invalidas = []
    for row in presente_raw:
        respostas = row[2] if row[2] else ""
        if not contem_letras_validas(respostas):
            presente_respostas_invalidas.append(row)
    
    resultados['presente_respostas_invalidas'] = {
        'count': len(presente_respostas_invalidas),
        'data': presente_respostas_invalidas
    }
    count = len(presente_respostas_invalidas)
    print(f"   📋 {count} PRESENTE{pluralizar(count, '', 'S')} com resposta{pluralizar(count, '', 's')} INVÁLIDA{pluralizar(count, '', 'S')}")
    
    # 4. VERIFICA FALTOSO COM RESPOSTAS VÁLIDAS
    if update_progress:
        update_progress(40, "Verificando faltosos com respostas válidas...")
    print("\n4. VERIFICANDO FALTOSO COM RESPOSTAS VÁLIDAS...")
    cursor.execute("""
        SELECT ID_RESPOSTA, NUM_INSC, RESPOSTAS, FALTOSOS, ELIMINADO
        FROM CANDIDATO_RESPOSTAS 
        WHERE FALTOSOS = '0'
        AND RESPOSTAS IS NOT NULL
        AND RESPOSTAS != ''
        ORDER BY NUM_INSC
    """)
    faltoso_raw = cursor.fetchall()
    
    faltoso_respostas_validas = []
    for row in faltoso_raw:
        respostas = row[2] if row[2] else ""
        if contem_letras_validas(respostas):
            faltoso_respostas_validas.append(row)
    
    resultados['faltoso_respostas_validas'] = {
        'count': len(faltoso_respostas_validas),
        'data': faltoso_respostas_validas
    }
    count = len(faltoso_respostas_validas)
    print(f"   📋 {count} FALTOSO{pluralizar(count, '', 'S')} com resposta{pluralizar(count, '', 's')} VÁLIDA{pluralizar(count, '', 'S')}")
    
    # 5. VERIFICA CANDIDATOS ATIVOS SEM CARTÃO
    if update_progress:
        update_progress(50, "Verificando candidatos sem cartão...")
    print("\n5. VERIFICANDO CANDIDATOS SEM CARTÃO IMPORTADO...")
    cursor.execute("""
        SELECT 
            CI.ID_INSC, 
            CI.CARTAO_INSC, 
            CI.NOME,
            CI.CPF,
            C.CURSO
        FROM CANDIDATO_INSCRICAO CI
        INNER JOIN CURSOS C ON C.ID_CURSO = CI.ID_CURSO
        WHERE CI.ID_CONCURSO = ?
        AND CI.CARTAO_INSC IS NOT NULL
        AND CI.CARTAO_INSC != ''
        AND CI.LOCALDEPROVA >= 1
        AND CI.CARTAO_INSC NOT IN (
            SELECT NUM_INSC 
            FROM CANDIDATO_RESPOSTAS 
            WHERE ID_CONCURSO = ?
            AND NUM_INSC IS NOT NULL
        )
        ORDER BY CI.CARTAO_INSC
    """, (id_concurso, id_concurso))
    candidatos_sem_cartao = cursor.fetchall()
    resultados['candidatos_sem_cartao'] = {
        'count': len(candidatos_sem_cartao),
        'data': candidatos_sem_cartao
    }
    count = len(candidatos_sem_cartao)
    print(f"   📋 {count} candidato{pluralizar(count, '', 's')} ativo{pluralizar(count, '', 's')} sem cartão importado")
    
    # 6. VERIFICA RESPOSTAS INVÁLIDAS
    if update_progress:
        update_progress(60, "Verificando respostas com caracteres inválidos...")
    print("\n6. VERIFICANDO RESPOSTAS INVÁLIDAS...")
    cursor.execute("""
        SELECT ID_RESPOSTA, NUM_INSC, RESPOSTAS, FALTOSOS
        FROM CANDIDATO_RESPOSTAS 
        WHERE ID_CONCURSO = ?
        AND RESPOSTAS IS NOT NULL
        AND RESPOSTAS != ''
        ORDER BY NUM_INSC
    """, (id_concurso,))
    todas_respostas = cursor.fetchall()
    
    respostas_invalidas = []
    for row in todas_respostas:
        respostas = row[2] if row[2] else ""
        if re.search(r'[^A-E_*]', respostas):
            respostas_invalidas.append(row)
    
    resultados['respostas_invalidas'] = {
        'count': len(respostas_invalidas),
        'data': respostas_invalidas
    }
    count = len(respostas_invalidas)
    print(f"   📋 {count} registro{pluralizar(count, '', 's')} com caracteres inválido{pluralizar(count, '', 's')}")
    
    # 7. VERIFICA CADERNOS INVÁLIDOS
    if update_progress:
        update_progress(70, "Verificando cadernos inválidos...")
    print("\n7. VERIFICANDO CADERNOS INVÁLIDOS...")
    cursor.execute("""
        SELECT ID_RESPOSTA, NUM_INSC, ID_CADERNO
        FROM CANDIDATO_RESPOSTAS 
        WHERE ID_CONCURSO = ?
        ORDER BY NUM_INSC
    """, (id_concurso,))
    todos_registros = cursor.fetchall()
    
    cadernos_invalidos = []
    for row in todos_registros:
        id_caderno = row[2]
        
        if id_caderno is None:
            cadernos_invalidos.append(row)
        elif str(id_caderno).strip() == '':
            cadernos_invalidos.append(row)
        elif str(id_caderno).strip() == '0':
            cadernos_invalidos.append(row)
    
    resultados['cadernos_invalidos'] = {
        'count': len(cadernos_invalidos),
        'data': cadernos_invalidos
    }
    count = len(cadernos_invalidos)
    print(f"   📋 {count} registro{pluralizar(count, '', 's')} com caderno inválido")
    
    # 8. VERIFICA ELIMINADOS
    if update_progress:
        update_progress(80, "Verificando eliminados...")
    print("\n8. VERIFICANDO ELIMINADOS...")
    cursor.execute("""
        SELECT ID_RESPOSTA, NUM_INSC, ELIMINADO, FALTOSOS
        FROM CANDIDATO_RESPOSTAS 
        WHERE ID_CONCURSO = ?
        AND ELIMINADO = '0'
        ORDER BY NUM_INSC
    """, (id_concurso,))
    eliminados = cursor.fetchall()
    resultados['eliminados'] = {
        'count': len(eliminados),
        'data': eliminados
    }
    count = len(eliminados)
    print(f"   📋 {count} registro{pluralizar(count, '', 's')} com ELIMINADO=0")
    
    # 9. Estatísticas
    if update_progress:
        update_progress(90, "Calculando estatísticas...")
    print("\n9. RESUMO ESTATÍSTICO...")
    cursor.execute("""
        SELECT 
            COUNT(*) as TOTAL,
            COUNT(CASE WHEN FALTOSOS = '1' THEN 1 END) as PRESENTES,
            COUNT(CASE WHEN FALTOSOS = '0' THEN 1 END) as FALTOSOS,
            COUNT(CASE WHEN ELIMINADO = '1' THEN 1 END) as NAO_ELIMINADOS,
            COUNT(CASE WHEN ELIMINADO = '0' THEN 1 END) as ELIMINADOS
        FROM CANDIDATO_RESPOSTAS 
        WHERE ID_CONCURSO = ?
    """, (id_concurso,))
    estatisticas = cursor.fetchone()
    
    resultados['estatisticas'] = {
        'total': estatisticas[0] if estatisticas else 0,
        'presentes': estatisticas[1] if estatisticas else 0,
        'faltosos': estatisticas[2] if estatisticas else 0,
        'nao_eliminados': estatisticas[3] if estatisticas else 0,
        'eliminados': estatisticas[4] if estatisticas else 0
    }
    print(f"   📋 TOTAL: {resultados['estatisticas']['total']}")
    print(f"   📋 PRESENTES: {resultados['estatisticas']['presentes']}")
    print(f"   📋 FALTOSOS: {resultados['estatisticas']['faltosos']}")
    print(f"   📋 NÃO ELIMINADOS: {resultados['estatisticas']['nao_eliminados']}")
    print(f"   📋 ELIMINADOS: {resultados['estatisticas']['eliminados']}")
    
    if update_progress:
        update_progress(100, "Verificações concluídas!")
    
    print("\n" + "="*70)
    print("✅ VERIFICAÇÕES CONCLUÍDAS")
    print("="*70)
    
    return resultados


def importar_teleform_view(page: ft.Page, conn, set_content, titulo_concurso):
    
    id_concurso = extrair_id_concurso(titulo_concurso)
    
    if not id_concurso:
        print(f"⚠️ Não foi possível extrair ID de: '{titulo_concurso}'")
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CURSOS ORDER BY ID_CONCURSO")
            resultado = cursor.fetchone()
            if resultado:
                id_concurso = str(resultado[0])
            else:
                id_concurso = "182"
        except:
            id_concurso = "182"
    
    id_concurso_int = int(id_concurso)
    processando = False
    verificando = False
    
    progress_bar = ft.ProgressBar(width=500, height=8, visible=False, color=ft.Colors.BLUE_400, bgcolor=ft.Colors.GREY_800)
    progress_text = ft.Text("", size=12, color=ft.Colors.BLUE_400)
    progress_percent = ft.Text("0%", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
    
    progress_container = ft.Container(
        content=ft.Column([
            ft.Row([progress_bar, progress_percent], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            progress_text,
        ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        visible=False,
        padding=20,
        bgcolor="#2A2A3E",
        border_radius=10,
    )
    
    txt_arquivo_path = ft.Text("", size=12, color=ft.Colors.GREY_500)
    
    def fechar_overlay(overlay):
        if overlay in page.overlay:
            page.overlay.remove(overlay)
            page.update()
    
    def mostrar_mensagem_aviso(mensagem):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), 
                       ft.Text("ATENÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                   bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def mostrar_mensagem_sucesso(mensagem):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=500,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=32, color=ft.Colors.GREEN_400), 
                       ft.Text("SUCESSO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                   bgcolor=ft.Colors.GREEN_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def pluralizar_relatorio(count, singular, plural):
        return singular if count == 1 else plural
    
    def mostrar_resultados_verificacao(resultados, nome_concurso, id_concurso):
        # Gerar arquivo TXT na pasta temporária
        caminho_txt = gerar_relatorio_txt(resultados, nome_concurso, id_concurso, conn)
        
        mensagem = f"✅ Relatório de verificação gerado com sucesso!\n\nO arquivo será aberto automaticamente."
        mostrar_mensagem_sucesso(mensagem)
        
        # Abrir o arquivo
        try:
            os.startfile(caminho_txt)
        except:
            pass
    
    def executar_verificacoes(e):
        nonlocal verificando
        
        if verificando:
            mostrar_mensagem_aviso("Verificação já em andamento!")
            return
        
        # Buscar nome do concurso
        nome_concurso = titulo_concurso
        if ' - ' in titulo_concurso:
            nome_concurso = titulo_concurso.split(' - ')[1]
        
        verificando = True
        progress_container.visible = True
        progress_bar.value = 0
        progress_percent.value = "0%"
        progress_text.value = "🔍 Realizando verificações..."
        page.update()
        
        async def verificar_async():
            nonlocal verificando
            try:
                def update_progress(percent, message):
                    progress_bar.value = percent / 100
                    progress_percent.value = f"{percent:.0f}%"
                    progress_text.value = message
                    page.update()
                
                # Executar em thread separada para não bloquear a UI
                loop = asyncio.get_running_loop()
                resultados = await loop.run_in_executor(
                    None, 
                    lambda: realizar_verificacoes(conn, id_concurso_int, update_progress)
                )
                
                progress_container.visible = False
                verificando = False
                mostrar_resultados_verificacao(resultados, nome_concurso, id_concurso_int)
                page.update()
                
            except Exception as ex:
                progress_container.visible = False
                verificando = False
                mostrar_mensagem_aviso(f"Erro na verificação: {str(ex)}")
                page.update()
        
        asyncio.create_task(verificar_async())
    
    def mostrar_confirmacao_limpeza(acao):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), 
                       ft.Text("CONFIRMAR LIMPEZA", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Tem certeza que deseja remover TODAS as respostas?", size=13, color=ft.Colors.WHITE),
                ft.Text("Esta ação não pode ser desfeita.", size=11, color=ft.Colors.GREY_400),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), 
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), 
                                     expand=True),
                    ft.FilledButton("LIMPAR", on_click=lambda ev: [fechar_overlay(overlay_container), acao()], 
                                   bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, 
                                   style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def limpar_respostas():
        def limpar():
            total = limpar_todas_respostas(conn, id_concurso_int)
            mostrar_mensagem_sucesso(f"{total} respostas removidas!")
        
        mostrar_confirmacao_limpeza(limpar)
    
    from tkinter import filedialog
    import tkinter as tk
    
    def escolher_arquivo_tkinter():
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        
        caminho = filedialog.askopenfilename(
            title="Selecione o arquivo CSV do TeleForm",
            filetypes=[("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")]
        )
        
        root.destroy()
        
        if caminho:
            txt_arquivo_path.value = caminho
            txt_arquivo_path.update()
            mostrar_mensagem_sucesso(f"Arquivo: {os.path.basename(caminho)}")
    
    def escolher_arquivo(e):
        threading.Thread(target=escolher_arquivo_tkinter, daemon=True).start()
    
    def executar_importacao(e):
        nonlocal processando
        
        if processando:
            mostrar_mensagem_aviso("Processamento já em andamento!")
            return
        
        caminho = txt_arquivo_path.value
        if not caminho or not os.path.exists(caminho):
            mostrar_mensagem_aviso("Selecione um arquivo CSV válido!")
            return
        
        processando = True
        progress_container.visible = True
        progress_bar.value = 0
        progress_percent.value = "0%"
        progress_text.value = "⏳ Importando respostas..."
        page.update()
        
        async def importar_async():
            nonlocal processando
            try:
                async def update_progress(percent, message):
                    progress_bar.value = percent / 100
                    progress_percent.value = f"{percent:.0f}%"
                    progress_text.value = message
                    page.update()
                
                loop = asyncio.get_running_loop()
                sucesso, mensagem, total = await processar_arquivo_csv_async(
                    conn, caminho, id_concurso_int, update_progress
                )
                
                if sucesso and total > 0:
                    progress_text.value = "⏳ Atualizando dados complementares..."
                    page.update()
                    
                    atualizou, resultados = atualizar_dados_apos_importacao(conn, id_concurso_int)
                    
                    if atualizou:
                        mensagem += f"\n\n✅ Atualizações realizadas:\n" + "\n".join(resultados)
                
                progress_container.visible = False
                processando = False
                
                if sucesso:
                    mostrar_mensagem_sucesso(f"✅ Importação concluída!\n{mensagem}")
                else:
                    mostrar_mensagem_aviso(f"❌ Erro na importação!\n{mensagem}")
                page.update()
                
            except Exception as ex:
                progress_container.visible = False
                processando = False
                mostrar_mensagem_aviso(f"Erro: {str(ex)}")
                page.update()
        
        asyncio.create_task(importar_async())
    
    titulo_tela = ft.Text("IMPORTAÇÃO TELEFORM", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    instrucoes_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("INSTRUÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "📋 FORMATO CSV: BAR_CODE, PROVA, FALTOSO, RESPOSTAS, ELIMINADO\n\n"
                    "✅ REGRAS:\n"
                    "   • FALTOSOS=1 = PRESENTE | FALTOSOS=0 = FALTOSO\n"
                    "   • ELIMINADO=1 = NÃO ELIMINADO | ELIMINADO=0 = ELIMINADO\n"
                    "   • Caracteres válidos: A, B, C, D, E, _, *\n\n"
                    "⚠️ Após importação: atualiza ID_CONCURSO, STATUS, SENSOR, ID_GABARITO",
                    size=12,
                    color=ft.Colors.GREY_400,
                ),
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=700,
        ),
    )
    
    import_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.CLOUD_UPLOAD, size=20, color=ft.Colors.GREEN_400), 
                       ft.Text("IMPORTAR", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.OutlinedButton("SELECIONAR", icon=ft.Icons.FOLDER_OPEN, on_click=escolher_arquivo),
                    ft.FilledButton("IMPORTAR", icon=ft.Icons.UPLOAD, bgcolor=ft.Colors.GREEN_400, 
                                   color=ft.Colors.WHITE, on_click=executar_importacao),
                    ft.OutlinedButton("LIMPAR", icon=ft.Icons.DELETE, on_click=lambda e: limpar_respostas(),
                                     style=ft.ButtonStyle(color=ft.Colors.RED_400, side=ft.BorderSide(1, ft.Colors.RED_400))),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15, wrap=True),
                ft.Divider(color=ft.Colors.GREY_800),
                txt_arquivo_path,
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=700,
        ),
    )
    
    verificacao_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.SEARCH, size=20, color=ft.Colors.PURPLE_400), 
                       ft.Text("VERIFICAÇÃO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "Verificações realizadas:\n"
                    "• PRESENTE com respostas INVÁLIDAS\n"
                    "• FALTOSO com respostas VÁLIDAS\n"
                    "• Cartões não vinculados\n"
                    "• Registros duplicados\n"
                    "• Caracteres inválidos nas respostas\n\n"
                    "📌 O resultado será salvo em um arquivo TXT",
                    size=12,
                    color=ft.Colors.GREY_400,
                ),
                ft.Container(height=10),
                ft.Row([
                    ft.FilledButton("VERIFICAR", icon=ft.Icons.SEARCH, 
                                   bgcolor=ft.Colors.PURPLE_400, color=ft.Colors.WHITE,
                                   on_click=executar_verificacoes, width=200),
                ], alignment=ft.MainAxisAlignment.CENTER),
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=700,
        ),
    )
    
    progress_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.HOURGLASS_EMPTY, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("PROCESSAMENTO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                progress_container,
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=700,
        ),
        visible=True,
    )
    
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.CLOUD_UPLOAD, size=40, color=ft.Colors.CYAN_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400),
            ft.Container(height=20),
            instrucoes_card,
            ft.Container(height=20),
            import_card,
            ft.Container(height=20),
            verificacao_card,
            ft.Container(height=20),
            progress_card,
            ft.Container(height=30),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    
    return ft.Container(
        content=conteudo_principal,
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )