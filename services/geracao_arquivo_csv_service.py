# services/geracao_arquivo_csv_service.py
import csv
import os
from datetime import datetime
import re


def extrair_id_concurso(titulo_concurso):
    """Extrai o ID do concurso do título"""
    if not titulo_concurso:
        return None
    
    if str(titulo_concurso).isdigit():
        return str(titulo_concurso)
    
    match = re.match(r'^(\d+)\s*[-–]\s*', str(titulo_concurso))
    if match:
        return match.group(1)
    
    return None


def extrair_nome_concurso(titulo_concurso):
    """Extrai o nome do concurso do título"""
    if not titulo_concurso:
        return "Concurso"
    
    match = re.match(r'^\d+\s*[-–]\s*(.+)$', str(titulo_concurso))
    if match:
        return match.group(1)
    
    return str(titulo_concurso)


def gerar_csv_tce(conn, titulo_concurso_recebido, caminho_arquivo):
    """
    Gera arquivo CSV com os dados para o TCE
    
    Estrutura das colunas:
    - NOTA FASE 1 = Nota Objetiva (LC.notaobjetiva)
    - NOTA FASE 2 = Nota Prática (LC.notapratica)
    - NOTA FASE 3 = Nota Títulos (LC.notatitulos)
    """
    try:
        cursor = conn.cursor()
        
        # Extrair ID do concurso
        id_concurso = extrair_id_concurso(titulo_concurso_recebido)
        
        if not id_concurso:
            print(f"❌ ERRO: Não foi possível extrair o ID do concurso do título: '{titulo_concurso_recebido}'")
            return False, "ID do concurso não encontrado"
        
        # Buscar a descrição do concurso no banco
        nome_concurso = None
        try:
            cursor.execute("SELECT DESCRICAO FROM CONCURSO WHERE ID_CONCURSO = ?", (id_concurso,))
            resultado = cursor.fetchone()
            if resultado:
                nome_concurso = resultado[0]
        except:
            try:
                cursor.execute("SELECT NOME_CONCURSO FROM CONCURSO WHERE ID_CONCURSO = ?", (id_concurso,))
                resultado = cursor.fetchone()
                if resultado:
                    nome_concurso = resultado[0]
            except:
                pass
        
        if not nome_concurso:
            nome_concurso = extrair_nome_concurso(titulo_concurso_recebido)
        
        print(f"📌 ID Concurso: {id_concurso}")
        print(f"📌 Nome Concurso: {nome_concurso}")
        
        # =========================================================
        # CONSULTA PARA O CSV DO TCE
        # =========================================================
        query = """
            SELECT
                CI.cartao_insc AS INSCRICAO,
                CI.nome,
                EXTRACT(DAY FROM CI.DATANASC) || '/' ||
                EXTRACT(MONTH FROM CI.DATANASC) || '/' ||
                EXTRACT(YEAR FROM CI.DATANASC) AS DATA_NASC,
                CI.cpf,
                C.curso || ' ' || COALESCE(LC.obs, '') AS CARGO,
                C.cursotce AS CODIGO_CARGO,
                LC.notaobjetiva AS NOTA_FASE_1,
                LC.notapratica AS NOTA_FASE_2,
                LC.notatitulos AS NOTA_FASE_3,
                '-' AS NOTA_FASE_4,
                '-' AS NOTA_FASE_5,
                LC.media_geral AS NOTA_FINAL,
                LC.posicao AS CLASSIFICACAO,
                LC.status AS STATUS
            FROM
                candidato_inscricao CI
            INNER JOIN
                cursos C ON CI.id_curso = C.id_curso
            INNER JOIN
                listagem_candidatos LC ON LC.id_insc = CI.id_insc
            WHERE
                C.id_concurso = ?
                AND LC.id_concurso = ?
            ORDER BY
                C.CURSO, 
                COALESCE(LC.OBS, ''), 
                LC.POSICAO
        """
        
        cursor.execute(query, (id_concurso, id_concurso))
        resultados = cursor.fetchall()
        
        print(f"📊 Total de registros: {len(resultados)}")
        
        if not resultados:
            return False, "Nenhum dado encontrado para gerar o arquivo CSV"
        
        # =========================================================
        # GERAR ARQUIVO CSV
        # =========================================================
        with open(caminho_arquivo, 'w', newline='', encoding='utf-8-sig') as csvfile:
            # Definir cabeçalhos
            fieldnames = [
                'INSCRICAO',
                'NOME',
                'DATA NASC.',
                'CPF',
                'CARGO',
                'CÓDIGO CARGO',
                'NOTA FASE 1',
                'NOTA FASE 2',
                'NOTA FASE 3',
                'NOTA FASE 4',
                'NOTA FASE 5',
                'NOTA FINAL',
                'CLASSIFICAÇÃO',
                'STATUS'
            ]
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames, delimiter=';')
            writer.writeheader()
            
            for row in resultados:
                # CPF como texto
                cpf = row[3] if row[3] else ""
                cpf_limpo = str(cpf).replace(".", "").replace("-", "").replace(" ", "")
                cpf_texto = f'="{cpf_limpo}"'
                
                # Notas
                nota_fase_1 = f"{float(row[6]):.2f}".replace('.', ',') if row[6] is not None else "0,00"
                nota_fase_2 = f"{float(row[7]):.2f}".replace('.', ',') if row[7] is not None else "0,00"
                nota_fase_3 = f"{float(row[8]):.2f}".replace('.', ',') if row[8] is not None else "0,00"
                nota_final = f"{float(row[11]):.2f}".replace('.', ',') if row[11] is not None else "0,00"
                
                # Status
                status = row[13] if len(row) > 13 and row[13] else ""
                
                writer.writerow({
                    'INSCRICAO': row[0] or "",
                    'NOME': row[1] or "",
                    'DATA NASC.': row[2] or "",
                    'CPF': cpf_texto,
                    'CARGO': row[4] or "",
                    'CÓDIGO CARGO': row[5] or "",
                    'NOTA FASE 1': nota_fase_1,
                    'NOTA FASE 2': nota_fase_2,
                    'NOTA FASE 3': nota_fase_3,
                    'NOTA FASE 4': "-",
                    'NOTA FASE 5': "-",
                    'NOTA FINAL': nota_final,
                    'CLASSIFICAÇÃO': row[12] or "",
                    'STATUS': status
                })
        
        print(f"✅ CSV gerado com sucesso: {caminho_arquivo}")
        return True, f"Arquivo CSV gerado com {len(resultados)} registros"
        
    except Exception as e:
        print(f"❌ Erro ao gerar CSV: {e}")
        import traceback
        traceback.print_exc()
        return False, f"Erro ao gerar CSV: {str(e)[:100]}"