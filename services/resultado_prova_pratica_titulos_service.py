# services/resultado_prova_pratica_titulos_service.py
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
import os
import re


class PaginatedDocTemplate(SimpleDocTemplate):
    def __init__(self, filename, **kw):
        SimpleDocTemplate.__init__(self, filename, **kw)

    def afterFlowable(self, flowable):
        self.canv.saveState()
        self.canv.setFont('Helvetica', 8)
        self.canv.drawRightString(
            self.width + self.leftMargin - 10,
            self.bottomMargin - 10,
            f"Página {self.canv.getPageNumber()}"
        )
        self.canv.restoreState()


def formatar_cpf(cpf):
    """Formata o CPF para o padrão XXX.***.***-XX"""
    if not cpf or cpf == "Não informado" or str(cpf).strip() == "":
        return "***.***.***-**"
    cpf_limpo = str(cpf).replace(".", "").replace("-", "").replace(" ", "")
    if len(cpf_limpo) == 11:
        return f"{cpf_limpo[:3]}.{cpf_limpo[3:6]}.{cpf_limpo[6:9]}-{cpf_limpo[9:]}"
    return "***.***.***-**"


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


def gerar_pdf_resultado_prova_pratica_titulos(conn, titulo_concurso_recebido, caminho_arquivo, data_relatorio, tipo_relacao, tipo_prova):
    """
    Gera PDF com resultado da prova prática ou prova de títulos
    tipo_prova: "PRATICA" ou "TITULOS"
    """
    try:
        cursor = conn.cursor()
        
        # Extrair ID do concurso
        id_concurso = extrair_id_concurso(titulo_concurso_recebido)
        
        if not id_concurso:
            print(f"❌ ERRO: Não foi possível extrair o ID do concurso do título: '{titulo_concurso_recebido}'")
            return False
        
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
        
        print(f"DEBUG - ID Concurso: {id_concurso}")
        print(f"DEBUG - Nome Concurso: {nome_concurso}")
        
        # =========================================================
        # CONSULTA COM MESMO PADRÃO DO notas_service.py
        # Usando UPPER(TRIM()) para aceitar todos os formatos
        # =========================================================
        if tipo_prova == "PRATICA":
            query = """
                SELECT 
                    lc.POSICAO,
                    ci.NOME,
                    ci.CPF,
                    lc.STATUS,
                    lc.NOTAOBJETIVA,
                    lc.NOTAPRATICA,
                    c.CURSO as NOME_CARGO,
                    lc.OBS,
                    lc.MEDIA_GERAL
                FROM LISTAGEM_CANDIDATOS lc
                INNER JOIN CANDIDATO_INSCRICAO ci ON lc.ID_INSC = ci.ID_INSC
                INNER JOIN CURSOS c ON lc.ID_CURSO = c.ID_CURSO
                WHERE lc.ID_CONCURSO = ? 
                AND UPPER(TRIM(ci.PROVA_PRATICA)) IN ('T', 'TRUE', 'S', 'SIM', '1', 'Y', 'YES')
                AND (lc.STATUS IS NULL OR lc.STATUS <> 'ELIMINADO')
                ORDER BY c.CURSO, lc.POSICAO
            """
            titulo_secao = f"RESULTADO DA PROVA PRÁTICA - {tipo_relacao}"
            coluna_nota = "NOTA PRÁTICA"
        else:
            query = """
                SELECT 
                    lc.POSICAO,
                    ci.NOME,
                    ci.CPF,
                    lc.STATUS,
                    lc.NOTAOBJETIVA,
                    lc.NOTATITULOS,
                    c.CURSO as NOME_CARGO,
                    lc.OBS,
                    lc.MEDIA_GERAL
                FROM LISTAGEM_CANDIDATOS lc
                INNER JOIN CANDIDATO_INSCRICAO ci ON lc.ID_INSC = ci.ID_INSC
                INNER JOIN CURSOS c ON lc.ID_CURSO = c.ID_CURSO
                WHERE lc.ID_CONCURSO = ? 
                AND UPPER(TRIM(ci.PROVA_TITULO)) IN ('T', 'TRUE', 'S', 'SIM', '1', 'Y', 'YES')
                AND (lc.STATUS IS NULL OR lc.STATUS <> 'ELIMINADO')
                ORDER BY c.CURSO, lc.POSICAO
            """
            titulo_secao = f"RESULTADO DA PROVA DE TÍTULOS - {tipo_relacao}"
            coluna_nota = "NOTA TÍTULOS"
        
        cursor.execute(query, (id_concurso,))
        resultados = cursor.fetchall()
        
        print(f"DEBUG - Total de resultados: {len(resultados)}")
        
        if not resultados:
            return False
        
        # Agrupar por cargo
        cargos = {}
        for row in resultados:
            cargo = row[6]  # NOME_CARGO
            if cargo not in cargos:
                cargos[cargo] = []
            cargos[cargo].append(row)
        
        print(f"DEBUG - Cargos encontrados: {len(cargos)}")
        
        # Separar PCD
        cargos_pcd = {}
        for cargo, candidatos in cargos.items():
            pcd_list = []
            for row in candidatos:
                obs = row[7] if len(row) > 7 and row[7] else ""
                if obs == "PCD":
                    pcd_list.append(row)
            if pcd_list:
                cargos_pcd[cargo] = pcd_list
            
            # Remover PCD da lista principal
            cargos[cargo] = [row for row in candidatos if row[7] != "PCD"]
        
        # Remover cargos vazios
        cargos = {k: v for k, v in cargos.items() if v}
        
        print(f"DEBUG - Cargos comuns: {len(cargos)}")
        print(f"DEBUG - Cargos PCD: {len(cargos_pcd)}")
        
        # Criar PDF em modo paisagem
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            pagesize=landscape(A4),
            topMargin=1.5*cm,
            bottomMargin=1.5*cm,
            leftMargin=1.5*cm,
            rightMargin=1.5*cm
        )
        
        styles = getSampleStyleSheet()
        
        # Estilos
        estilo_titulo = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            alignment=1,
            spaceAfter=5,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica-Bold',
        )
        
        estilo_subtitulo = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontSize=10,
            alignment=1,
            spaceAfter=3,
            textColor=colors.HexColor('#666666'),
        )
        
        estilo_cargo_titulo = ParagraphStyle(
            'CargoTitle',
            parent=styles['Heading2'],
            fontSize=14,
            alignment=1,
            spaceAfter=10,
            textColor=colors.HexColor('#0F3460'),
            fontName='Helvetica-Bold',
        )
        
        estilo_cargo_pcd_titulo = ParagraphStyle(
            'CargoPCDTitle',
            parent=styles['Heading2'],
            fontSize=14,
            alignment=1,
            spaceAfter=10,
            textColor=colors.HexColor('#800080'),
            fontName='Helvetica-Bold',
        )
        
        estilo_cabecalho = ParagraphStyle(
            'Cabecalho',
            parent=styles['Normal'],
            fontSize=9,
            alignment=1,
            textColor=colors.HexColor('#FFFFFF'),
            fontName='Helvetica-Bold',
        )
        
        estilo_celula = ParagraphStyle(
            'Celula',
            parent=styles['Normal'],
            fontSize=8,
            alignment=1,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica',
        )
        
        estilo_celula_esquerda = ParagraphStyle(
            'CelulaEsquerda',
            parent=styles['Normal'],
            fontSize=8,
            alignment=0,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica',
        )
        
        estilo_rodape = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            alignment=1,
            textColor=colors.HexColor('#999999'),
        )
        
        # Carregar imagem (logo)
        imagem_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images", "apice.png")
        if not os.path.exists(imagem_path):
            imagem_path = os.path.join(os.getcwd(), "assets", "images", "apice.png")
        
        # Função para criar cabeçalho completo da página
        def criar_cabecalho_completo():
            elementos_cabecalho = []
            
            # Logo
            if os.path.exists(imagem_path):
                try:
                    img = Image(imagem_path, width=1.8*cm, height=1.5*cm)
                    img.hAlign = 'CENTER'
                    elementos_cabecalho.append(img)
                    elementos_cabecalho.append(Spacer(1, 3))
                except:
                    pass
            
            # Título do concurso (descrição do banco)
            elementos_cabecalho.append(Paragraph(nome_concurso, estilo_titulo))
            elementos_cabecalho.append(Paragraph(titulo_secao, estilo_subtitulo))
            elementos_cabecalho.append(Spacer(1, 15))
            
            return elementos_cabecalho
        
        # Função para criar tabela de candidatos por cargo
        def criar_tabela_cargo(cargo, candidatos, estilo_cargo, is_pcd=False):
            elementos_cargo = []
            
            # Título do cargo
            if is_pcd:
                elementos_cargo.append(Paragraph(f"{cargo} - PCD", estilo_cargo))
            else:
                elementos_cargo.append(Paragraph(cargo, estilo_cargo))
            elementos_cargo.append(Spacer(1, 5))
            
            # Cabeçalho da tabela
            dados_tabela = [
                [
                    Paragraph("Nº", estilo_cabecalho),
                    Paragraph("NOME", estilo_cabecalho),
                    Paragraph("CPF", estilo_cabecalho),
                    Paragraph("STATUS", estilo_cabecalho),
                    Paragraph("NOTA\nOBJETIVA", estilo_cabecalho),
                    Paragraph(coluna_nota, estilo_cabecalho),
                    Paragraph("NOTA\nFINAL", estilo_cabecalho),
                ]
            ]
            
            for row in candidatos:
                posicao = row[0] or 0
                nome = row[1] or "-"
                cpf = row[2] or "-"
                status = row[3] or "-"
                nota_objetiva = row[4] or 0
                nota_especifica = row[5] or 0
                media_geral = row[8] if len(row) > 8 else 0
                
                # Formatar CPF
                cpf_formatado = formatar_cpf(cpf)
                
                # Formatar notas
                nota_objetiva_formatada = f"{nota_objetiva:.2f}".replace('.', ',')
                nota_especifica_formatada = f"{nota_especifica:.2f}".replace('.', ',')
                media_formatada = f"{media_geral:.2f}".replace('.', ',')
                
                # Definir status a ser exibido
                if status == "APROVADO":
                    status_texto = "APROVADO"
                    cor_status = colors.HexColor('#00CC00')
                elif status == "CLASSIFICADO":
                    status_texto = "CLASSIFICADO"
                    cor_status = colors.HexColor('#0066CC')
                elif status == "ELIMINADO":
                    status_texto = "ELIMINADO"
                    cor_status = colors.HexColor('#FF0000')
                else:
                    status_texto = "CLASSIFICADO"
                    cor_status = colors.HexColor('#0066CC')
                
                estilo_status = ParagraphStyle(
                    'StatusStyle',
                    parent=styles['Normal'],
                    fontSize=8,
                    alignment=1,
                    textColor=cor_status,
                    fontName='Helvetica-Bold',
                )
                
                dados_tabela.append([
                    Paragraph(str(posicao), estilo_celula),
                    Paragraph(nome[:60], estilo_celula_esquerda),
                    Paragraph(cpf_formatado, estilo_celula),
                    Paragraph(status_texto, estilo_status),
                    Paragraph(nota_objetiva_formatada, estilo_celula),
                    Paragraph(nota_especifica_formatada, estilo_celula),
                    Paragraph(media_formatada, estilo_celula),
                ])
            
            # Larguras das colunas
            col_widths = [1.0*cm, 9.0*cm, 2.5*cm, 3.0*cm, 2.5*cm, 2.5*cm, 2.5*cm]
            
            # Criar tabela
            tabela = Table(dados_tabela, colWidths=col_widths, repeatRows=1)
            
            # Estilizar tabela
            estilo_tabela = TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1E2E')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('TOPPADDING', (0, 0), (-1, 0), 6),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 1), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
            ])
            
            tabela.setStyle(estilo_tabela)
            elementos_cargo.append(tabela)
            elementos_cargo.append(Spacer(1, 10))
            
            return elementos_cargo
        
        # Construir o PDF
        elementos = []
        
        # Cargos comuns
        primeiro = True
        for cargo, candidatos in sorted(cargos.items()):
            if not primeiro:
                elementos.append(PageBreak())
                elementos.extend(criar_cabecalho_completo())
            else:
                elementos.extend(criar_cabecalho_completo())
                primeiro = False
            
            elementos.extend(criar_tabela_cargo(cargo, candidatos, estilo_cargo_titulo, False))
        
        # Cargos PCD
        if cargos_pcd:
            if not primeiro:
                elementos.append(PageBreak())
                elementos.extend(criar_cabecalho_completo())
            else:
                primeiro = False
            
            elementos.append(Paragraph("CANDIDATOS PCD (PESSOAS COM DEFICIÊNCIA)", estilo_cargo_pcd_titulo))
            elementos.append(Spacer(1, 10))
            
            primeiro_pcd = True
            for cargo, candidatos in sorted(cargos_pcd.items()):
                if not primeiro_pcd:
                    elementos.append(PageBreak())
                    elementos.extend(criar_cabecalho_completo())
                    elementos.append(Paragraph("CANDIDATOS PCD (PESSOAS COM DEFICIÊNCIA)", estilo_cargo_pcd_titulo))
                    elementos.append(Spacer(1, 10))
                primeiro_pcd = False
                elementos.extend(criar_tabela_cargo(cargo, candidatos, estilo_cargo_pcd_titulo, True))
        
        # Data de geração no final
        elementos.append(Spacer(1, 15))
        elementos.append(Paragraph(
            f"Documento gerado em: {data_relatorio}",
            estilo_rodape
        ))
        
        doc.build(elementos)
        return True
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False