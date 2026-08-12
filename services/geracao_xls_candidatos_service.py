# services/geracao_xls_candidatos_service.py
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


def formatar_data(data):
    """Formata data para exibição DD/MM/YYYY"""
    if not data:
        return "-"
    if hasattr(data, 'strftime'):
        return data.strftime("%d/%m/%Y")
    return str(data)


def auto_adjust_column_width(worksheet, max_width=80, min_width=12):
    """
    Ajusta automaticamente a largura das colunas com base no conteúdo
    """
    for col in worksheet.columns:
        max_length = 0
        column_letter = get_column_letter(col[0].column)
        
        for cell in col:
            try:
                if cell.value:
                    # Calcular o comprimento do texto
                    length = len(str(cell.value))
                    if length > max_length:
                        max_length = length
            except:
                pass
        
        # Adicionar um pequeno padding e limitar a largura
        adjusted_width = min(max(max_length + 3, min_width), max_width)
        worksheet.column_dimensions[column_letter].width = adjusted_width


def gerar_xls_dados_candidatos(conn, titulo_concurso_recebido, caminho_arquivo):
    """
    Gera arquivo XLS com todos os dados dos candidatos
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
            pass
        
        if not nome_concurso:
            nome_concurso = extrair_nome_concurso(titulo_concurso_recebido)
        
        print(f"📌 ID Concurso: {id_concurso}")
        print(f"📌 Nome Concurso: {nome_concurso}")
        
        # =========================================================
        # CONSULTA COM TODOS OS DADOS DOS CANDIDATOS
        # =========================================================
        query = """
            SELECT 
                ci.ID_INSC,
                ci.ID_CONCURSO,
                ci.NOME,
                ci.SEXO,
                ci.DATANASC,
                ci.RG_NUMERO,
                ci.RG_ORGAO,
                ci.RG_UF,
                ci.ENDERECO,
                ci.NUMERO,
                ci.COMPLEMENTO,
                ci.BAIRRO,
                ci.CIDADE,
                ci.UF,
                ci.CEP,
                ci.TELEFONE,
                ci.CELULAR,
                ci.ID_CURSO,
                ci.STATUS,
                ci.CPF,
                ci.NOME_PAI,
                ci.NOME_MAE,
                ci.DEFICIENCIA,
                ci.EMAIL,
                c.CURSO AS CARGO
            FROM CANDIDATO_INSCRICAO ci
            LEFT JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
            WHERE ci.ID_CONCURSO = ?
            ORDER BY ci.NOME
        """
        
        cursor.execute(query, (id_concurso,))
        resultados = cursor.fetchall()
        
        print(f"📊 Total de registros: {len(resultados)}")
        
        if not resultados:
            return False, "Nenhum candidato encontrado para este concurso"
        
        # =========================================================
        # CRIAR PLANILHA EXCEL
        # =========================================================
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Dados Candidatos"
        
        # =========================================================
        # DEFINIR CABEÇALHOS
        # =========================================================
        headers = [
            'ID_INSC',
            'ID_CONCURSO',
            'NOME',
            'SEXO',
            'DATA NASC.',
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
            'ID_CURSO',
            'STATUS',
            'CPF',
            'NOME DO PAI',
            'NOME DA MÃE',
            'DEFICIÊNCIA',
            'EMAIL',
            'CARGO'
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
        # ESCREVER DADOS
        # =========================================================
        for row_idx, row_data in enumerate(resultados, 2):
            # Mapear sexo
            sexo = row_data[3] if row_data[3] else "-"
            if sexo == "M":
                sexo = "Masculino"
            elif sexo == "F":
                sexo = "Feminino"
            
            row_values = [
                valor_ou_traco(row_data[0]),          # ID_INSC
                valor_ou_traco(row_data[1]),          # ID_CONCURSO
                valor_ou_traco(row_data[2]),          # NOME
                sexo,                                 # SEXO
                formatar_data(row_data[4]),           # DATANASC
                valor_ou_traco(row_data[5]),          # RG_NUMERO
                valor_ou_traco(row_data[6]),          # RG_ORGAO
                valor_ou_traco(row_data[7]),          # RG_UF
                valor_ou_traco(row_data[8]),          # ENDERECO
                valor_ou_traco(row_data[9]),          # NUMERO
                valor_ou_traco(row_data[10]),         # COMPLEMENTO
                valor_ou_traco(row_data[11]),         # BAIRRO
                valor_ou_traco(row_data[12]),         # CIDADE
                valor_ou_traco(row_data[13]),         # UF
                formatar_cep(row_data[14]),           # CEP
                formatar_telefone(row_data[15]),      # TELEFONE
                formatar_telefone(row_data[16]),      # CELULAR
                valor_ou_traco(row_data[17]),         # ID_CURSO
                valor_ou_traco(row_data[18]),         # STATUS
                formatar_cpf(row_data[19]),           # CPF
                valor_ou_traco(row_data[20]),         # NOME_PAI
                valor_ou_traco(row_data[21]),         # NOME_MAE
                valor_ou_traco(row_data[22]),         # DEFICIENCIA
                valor_ou_traco(row_data[23]),         # EMAIL
                valor_ou_traco(row_data[24]),         # CARGO
            ]
            
            for col_idx, value in enumerate(row_values, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                
                # Alinhamento
                if col_idx in [1, 2, 4, 18, 19, 20]:  # Colunas numéricas/centralizadas
                    cell.alignment = cell_alignment_center
                else:
                    cell.alignment = cell_alignment
                
                cell.border = border
        
        # =========================================================
        # AJUSTAR LARGURA DAS COLUNAS AUTOMATICAMENTE
        # =========================================================
        # Primeiro, ajustar todas as colunas automaticamente
        auto_adjust_column_width(ws, max_width=80, min_width=12)
        
        # =========================================================
        # AJUSTE ESPECÍFICO PARA A COLUNA CARGO (ÚLTIMA COLUNA)
        # =========================================================
        # Encontrar a coluna CARGO (última coluna)
        cargo_column_letter = get_column_letter(len(headers))
        
        # Verificar o maior texto na coluna CARGO
        max_cargo_length = 0
        for row in range(1, ws.max_row + 1):
            cell = ws.cell(row=row, column=len(headers))
            if cell.value:
                length = len(str(cell.value))
                if length > max_cargo_length:
                    max_cargo_length = length
        
        # Ajustar a largura da coluna CARGO para caber todo o texto
        # Adicionar um padding extra e não limitar tanto
        cargo_width = min(max_cargo_length + 5, 255)  # Máximo de 100 caracteres
        ws.column_dimensions[cargo_column_letter].width = cargo_width
        
        print(f"📏 Largura da coluna CARGO ajustada para: {cargo_width}")
        
        # =========================================================
        # CONGELAR PAINEL
        # =========================================================
        ws.freeze_panes = 'A2'
        
        # =========================================================
        # ADICIONAR INFORMAÇÕES DO CONCURSO NO RODAPÉ
        # =========================================================
        info_row = ws.max_row + 2
        ws.cell(row=info_row, column=1, value=f"Concurso: {nome_concurso} - ID: {id_concurso}")
        ws.cell(row=info_row, column=1).font = Font(size=9, italic=True, color="666666")
        ws.cell(row=info_row, column=1).alignment = Alignment(horizontal="left")
        
        ws.cell(row=info_row + 1, column=1, value=f"Data de geração: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        ws.cell(row=info_row + 1, column=1).font = Font(size=9, italic=True, color="666666")
        ws.cell(row=info_row + 1, column=1).alignment = Alignment(horizontal="left")
        
        # =========================================================
        # SALVAR ARQUIVO
        # =========================================================
        wb.save(caminho_arquivo)
        print(f"✅ XLS gerado com sucesso: {caminho_arquivo}")
        return True, f"Arquivo XLS gerado com {len(resultados)} registros"
        
    except Exception as e:
        print(f"❌ Erro ao gerar XLS: {e}")
        import traceback
        traceback.print_exc()
        return False, f"Erro ao gerar XLS: {str(e)[:100]}"