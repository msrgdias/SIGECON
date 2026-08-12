# services/geracao_arquivo_xls_service.py
import os
import re
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter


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


def formatar_cpf(cpf):
    """Formata o CPF para o padrão XXX.***.***-XX"""
    if not cpf:
        return "-"
    cpf_limpo = str(cpf).replace(".", "").replace("-", "").replace(" ", "")
    if len(cpf_limpo) == 11:
        return f"{cpf_limpo[:3]}.{cpf_limpo[3:6]}.{cpf_limpo[6:9]}-{cpf_limpo[9:]}"
    return cpf_limpo


def formatar_telefone(telefone):
    """Formata telefone para exibição"""
    if not telefone:
        return "-"
    telefone_limpo = str(telefone).replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if len(telefone_limpo) == 11:
        return f"({telefone_limpo[:2]}) {telefone_limpo[2:7]}-{telefone_limpo[7:]}"
    elif len(telefone_limpo) == 10:
        return f"({telefone_limpo[:2]}) {telefone_limpo[2:6]}-{telefone_limpo[6:]}"
    return telefone_limpo


def formatar_cep(cep):
    """Formata CEP para exibição"""
    if not cep:
        return "-"
    cep_limpo = str(cep).replace("-", "").replace(".", "").replace(" ", "")
    if len(cep_limpo) == 8:
        return f"{cep_limpo[:5]}-{cep_limpo[5:]}"
    return cep_limpo


def valor_ou_traco(valor):
    """Retorna '-' se valor for None ou vazio, senão retorna o valor"""
    if valor is None:
        return "-"
    if isinstance(valor, str) and valor.strip() == "":
        return "-"
    return valor


def formatar_nota(valor):
    """Formata nota para exibição com 2 casas decimais"""
    if valor is None:
        return "-"
    try:
        return f"{float(valor):.2f}".replace('.', ',')
    except (ValueError, TypeError):
        return "-"


def buscar_ponto_corte(conn, id_concurso):
    """Busca o PONTO_CORTE do concurso"""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT PONTO_CORTE FROM CONCURSO WHERE ID_CONCURSO = ?", (id_concurso,))
        resultado = cursor.fetchone()
        if resultado and resultado[0] is not None:
            return int(resultado[0])
        return 50  # Valor padrão
    except Exception as e:
        print(f"⚠️ Erro ao buscar PONTO_CORTE: {e}")
        return 50


def gerar_xls_dados_pessoais(conn, titulo_concurso_recebido, caminho_arquivo):
    """
    Gera arquivo XLS com todos os dados dos candidatos incluindo dados pessoais
    Filtra apenas candidatos com notaobjetiva >= PONTO_CORTE
    """
    try:
        cursor = conn.cursor()
        
        # Extrair ID do concurso
        id_concurso = extrair_id_concurso(titulo_concurso_recebido)
        
        if not id_concurso:
            print(f"❌ ERRO: Não foi possível extrair o ID do concurso do título: '{titulo_concurso_recebido}'")
            return False, "ID do concurso não encontrado"
        
        # Buscar PONTO_CORTE
        ponto_corte = buscar_ponto_corte(conn, id_concurso)
        print(f"📌 PONTO_CORTE: {ponto_corte}")
        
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
        # CONSULTA COM FILTRO PONTO_CORTE
        # =========================================================
        query = """
            SELECT
                CI.cartao_insc AS INSCRICAO,
                CI.nome,
                CI.DATANASC,
                CI.cpf,
                CI.RG_NUMERO,
                CI.RG_ORGAO,
                CI.RG_UF,
                CI.ENDERECO,
                CI.NUMERO,
                CI.COMPLEMENTO,
                CI.BAIRRO,
                CI.CIDADE,
                CI.UF,
                CI.CEP,
                CI.TELEFONE,
                CI.CELULAR,
                CI.EMAIL,
                CI.SEXO,
                CI.NOME_MAE,
                CI.NOME_PAI,
                C.curso || ' ' || COALESCE(LC.obs, '') AS CARGO,
                LC.notaobjetiva AS PROVA_OBJETIVA,
                LC.notapratica AS PROVA_PRATICA,
                LC.notatitulos AS PROVA_TITULOS,
                LC.media_geral AS NOTA_FINAL,
                LC.posicao AS CLASSIFICACAO,
                LC.status AS STATUS,
                LC.OBS
            FROM
                candidato_inscricao CI
            INNER JOIN
                cursos C ON CI.id_curso = C.id_curso
            INNER JOIN
                listagem_candidatos LC ON LC.id_insc = CI.id_insc
            WHERE
                C.id_concurso = ?
                AND LC.id_concurso = ?
                AND LC.notaobjetiva >= ?
            ORDER BY
                C.CURSO,
                CASE 
                    WHEN LC.OBS = 'PCD' THEN 1 
                    ELSE 0 
                END,
                LC.POSICAO
        """
        
        cursor.execute(query, (id_concurso, id_concurso, ponto_corte))
        resultados = cursor.fetchall()
        
        print(f"📊 Total de registros com nota >= {ponto_corte}: {len(resultados)}")
        
        if not resultados:
            return False, f"Nenhum candidato com nota >= {ponto_corte} encontrado"
        
        # =========================================================
        # CRIAR PLANILHA EXCEL
        # =========================================================
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Dados Pessoais"
        
        # =========================================================
        # DEFINIR CABEÇALHOS
        # =========================================================
        headers = [
            'INSCRIÇÃO',
            'NOME',
            'DATA NASC.',
            'CPF',
            'RG NÚMERO',
            'RG ÓRGÃO',
            'RG UF',
            'ENDEREÇO',
            'NÚMERO',
            'COMPLEMENTO',
            'BAIRRO',
            'CIDADE',
            'UF',
            'CEP',
            'TELEFONE',
            'CELULAR',
            'EMAIL',
            'SEXO',
            'NOME DA MÃE',
            'NOME DO PAI',
            'CARGO',
            'PROVA OBJETIVA',
            'PROVA PRÁTICA',
            'PROVA TÍTULOS',
            'NOTA FINAL',
            'CLASSIFICAÇÃO',
            'STATUS'
        ]
        
        # =========================================================
        # ESTILOS
        # =========================================================
        header_font = Font(bold=True, color="FFFFFF", size=10)
        header_fill = PatternFill(start_color="1E1E2E", end_color="1E1E2E", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        cell_alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        cell_alignment_center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        border = Border(
            left=Side(style='thin', color='CCCCCC'),
            right=Side(style='thin', color='CCCCCC'),
            top=Side(style='thin', color='CCCCCC'),
            bottom=Side(style='thin', color='CCCCCC')
        )
        
        # =========================================================
        # ESCREVER CABEÇALHOS
        # =========================================================
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # =========================================================
        # ESCREVER DADOS - TRATANDO NULL COMO '-'
        # =========================================================
        for row_idx, row_data in enumerate(resultados, 2):
            # Data de nascimento
            data_nasc = row_data[2]
            if data_nasc:
                if hasattr(data_nasc, 'strftime'):
                    data_nasc_str = data_nasc.strftime("%d/%m/%Y")
                else:
                    data_nasc_str = str(data_nasc)
            else:
                data_nasc_str = "-"
            
            # CPF formatado
            cpf_formatado = formatar_cpf(row_data[3])
            
            # Telefone e Celular formatados
            telefone = formatar_telefone(row_data[14])
            celular = formatar_telefone(row_data[15])
            
            # CEP formatado
            cep = formatar_cep(row_data[13])
            
            # Mapear sexo
            sexo = row_data[17] if row_data[17] else "-"
            if sexo == "M":
                sexo = "Masculino"
            elif sexo == "F":
                sexo = "Feminino"
            
            # OBS (PCD)
            obs = row_data[27] if len(row_data) > 27 and row_data[27] else ""
            
            row_values = [
                valor_ou_traco(row_data[0]),          # INSCRIÇÃO
                valor_ou_traco(row_data[1]),          # NOME
                data_nasc_str,                        # DATA NASC.
                cpf_formatado,                        # CPF
                valor_ou_traco(row_data[4]),          # RG NÚMERO
                valor_ou_traco(row_data[5]),          # RG ÓRGÃO
                valor_ou_traco(row_data[6]),          # RG UF
                valor_ou_traco(row_data[7]),          # ENDEREÇO
                valor_ou_traco(row_data[8]),          # NÚMERO
                valor_ou_traco(row_data[9]),          # COMPLEMENTO
                valor_ou_traco(row_data[10]),         # BAIRRO
                valor_ou_traco(row_data[11]),         # CIDADE
                valor_ou_traco(row_data[12]),         # UF
                cep,                                  # CEP
                telefone,                             # TELEFONE
                celular,                              # CELULAR
                valor_ou_traco(row_data[16]),         # EMAIL
                sexo,                                 # SEXO
                valor_ou_traco(row_data[18]),         # NOME DA MÃE
                valor_ou_traco(row_data[19]),         # NOME DO PAI
                valor_ou_traco(row_data[20]),         # CARGO
                formatar_nota(row_data[21]),          # PROVA OBJETIVA
                formatar_nota(row_data[22]),          # PROVA PRÁTICA
                formatar_nota(row_data[23]),          # PROVA TÍTULOS
                formatar_nota(row_data[24]),          # NOTA FINAL
                valor_ou_traco(row_data[25]),         # CLASSIFICAÇÃO
                valor_ou_traco(row_data[26]),         # STATUS
            ]
            
            for col_idx, value in enumerate(row_values, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                
                # Alinhamento
                if col_idx in [1, 3, 4, 22, 23, 24, 25, 26]:  # Colunas numéricas/centralizadas
                    cell.alignment = cell_alignment_center
                else:
                    cell.alignment = cell_alignment
                
                cell.border = border
                
                # Cor para PCD
                if obs == "PCD":
                    cell.fill = PatternFill(start_color="E6F3FF", end_color="E6F3FF", fill_type="solid")
        
        # =========================================================
        # AJUSTAR LARGURA DAS COLUNAS
        # =========================================================
        column_widths = {
            'A': 12,   # INSCRIÇÃO
            'B': 35,   # NOME
            'C': 14,   # DATA NASC.
            'D': 16,   # CPF
            'E': 14,   # RG NÚMERO
            'F': 18,   # RG ÓRGÃO
            'G': 10,   # RG UF
            'H': 40,   # ENDEREÇO
            'I': 10,   # NÚMERO
            'J': 20,   # COMPLEMENTO
            'K': 25,   # BAIRRO
            'L': 25,   # CIDADE
            'M': 8,    # UF
            'N': 14,   # CEP
            'O': 16,   # TELEFONE
            'P': 16,   # CELULAR
            'Q': 35,   # EMAIL
            'R': 12,   # SEXO
            'S': 30,   # NOME DA MÃE
            'T': 30,   # NOME DO PAI
            'U': 40,   # CARGO
            'V': 16,   # PROVA OBJETIVA
            'W': 16,   # PROVA PRÁTICA
            'X': 16,   # PROVA TÍTULOS
            'Y': 16,   # NOTA FINAL
            'Z': 16,   # CLASSIFICAÇÃO
            'AA': 18,  # STATUS
        }
        
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width
        
        # =========================================================
        # CONGELAR PAINEL
        # =========================================================
        ws.freeze_panes = 'A2'
        
        # =========================================================
        # ADICIONAR INFORMAÇÕES DO FILTRO
        # =========================================================
        # Adicionar uma linha com informações do filtro
        info_row = ws.max_row + 2
        ws.cell(row=info_row, column=1, value=f"* Filtro: Apenas candidatos com PROVA OBJETIVA >= {ponto_corte}")
        ws.cell(row=info_row, column=1).font = Font(size=9, italic=True, color="666666")
        ws.cell(row=info_row, column=1).alignment = Alignment(horizontal="left")
        
        # =========================================================
        # SALVAR ARQUIVO
        # =========================================================
        wb.save(caminho_arquivo)
        print(f"✅ XLS gerado com sucesso: {caminho_arquivo}")
        return True, f"Arquivo XLS gerado com {len(resultados)} registros (nota >= {ponto_corte})"
        
    except Exception as e:
        print(f"❌ Erro ao gerar XLS: {e}")
        import traceback
        traceback.print_exc()
        return False, f"Erro ao gerar XLS: {str(e)[:100]}"