from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
import os
from datetime import datetime

class PaginatedDocTemplate(SimpleDocTemplate):
    """Template personalizado para adicionar numeração de páginas"""
    
    def __init__(self, filename, **kw):
        SimpleDocTemplate.__init__(self, filename, **kw)
        self._filename = filename
    
    def afterFlowable(self, flowable):
        """Adiciona número da página após cada flowable"""
        self.canv.saveState()
        self.canv.setFont('Helvetica', 8)
        self.canv.drawRightString(
            self.width + self.leftMargin - 10,
            self.bottomMargin - 10,
            f"Página {self.canv.getPageNumber()}"
        )
        self.canv.restoreState()

def gerar_pdf_cargos(conn, titulo_concurso, caminho_arquivo, data_relatorio):
    """Gera PDF com lista de cargos cadastrados"""
    
    try:
        cursor = conn.cursor()
        
        # Buscar informações do concurso
        cursor.execute("""
            SELECT FIRST 1 DESCRICAO, GRUPO, ANO_REFERENCIA
            FROM CONCURSO 
        """)
        concurso = cursor.fetchone()
        
        if concurso:
            descricao_concurso = str(concurso[0]) if concurso[0] else "Não informado"
            grupo_concurso = str(concurso[1]) if concurso[1] else ""
            ano_referencia = str(concurso[2]) if concurso[2] else ""
        else:
            descricao_concurso = "Não informado"
            grupo_concurso = ""
            ano_referencia = ""
        
        # SQL para buscar todos os cargos
        cursor.execute("""
            SELECT 
                ID_CURSO,
                CURSO,
                NUMERO_VAGAS,
                COTA_INCLUSAO,
                NIVEL,
                CASE WHEN OBJETIVA = 'SIM' OR OBJETIVA = 'True' OR OBJETIVA = 'TRUE' THEN 'SIM' ELSE 'NÃO' END as OBJETIVA,
                CASE WHEN PRATICA = 'SIM' OR PRATICA = 'True' OR PRATICA = 'TRUE' THEN 'SIM' ELSE 'NÃO' END as PRATICA,
                CASE WHEN TITULOS = 'SIM' OR TITULOS = 'True' OR TITULOS = 'TRUE' THEN 'SIM' ELSE 'NÃO' END as TITULOS,
                CODIGOTCE
            FROM CURSOS 
            ORDER BY CURSO
        """)
        cargos = cursor.fetchall()
        
        print(f"Encontrados {len(cargos)} cargos")
        
        # Criar PDF em modo paisagem (landscape) para mais largura
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            pagesize=landscape(A4),
            topMargin=1.5*cm,
            bottomMargin=1.5*cm,
            leftMargin=1.5*cm,
            rightMargin=1.5*cm
        )
        
        styles = getSampleStyleSheet()
        
        # Estilo para texto com quebra de linha automática (CARGO e NÍVEL)
        estilo_texto = ParagraphStyle(
            'TextoWrap',
            parent=styles['Normal'],
            fontSize=8,
            leading=10,
            alignment=0,  # LEFT
            wordWrap='CJK'  # Permite quebra de linha em qualquer caractere
        )
        
        # Estilo para texto centralizado (ID, VAGAS, COTA, OBJ, PRAT, TÍT, CODIGOTCE)
        estilo_centro = ParagraphStyle(
            'CentroWrap',
            parent=styles['Normal'],
            fontSize=8,
            leading=10,
            alignment=1,  # CENTER
            wordWrap='CJK'
        )
        
        # Criar estilo para título
        estilo_titulo = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=14,
            alignment=1,
            spaceAfter=3,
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
        
        subtitulo = "CARGOS CADASTRADOS"
        
        # Função para formatar SIM/NÃO
        def formatar_sim_nao(valor):
            if valor is None:
                return "NÃO"
            return "SIM" if str(valor).upper() in ['SIM', 'TRUE', 'S'] else "NÃO"
        
        # Carregar imagem
        imagem_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images", "apice.png")
        
        if not os.path.exists(imagem_path):
            imagem_path = os.path.join(os.getcwd(), "assets", "images", "apice.png")
        
        # Construir conteúdo do PDF
        elementos = []
        
        # Adicionar imagem no topo
        if os.path.exists(imagem_path):
            try:
                img = Image(imagem_path, width=2*cm, height=1.8*cm)
                img.hAlign = 'CENTER'
                elementos.append(img)
                elementos.append(Spacer(1, 5))
            except Exception as e:
                print(f"Erro ao carregar imagem: {e}")
        
        # Título
        titulo = f"{descricao_concurso}"
        if ano_referencia:
            titulo += f" - {ano_referencia}"
        
        elementos.append(Paragraph(titulo, estilo_titulo))
        
        # Grupo do concurso
        if grupo_concurso:
            elementos.append(Paragraph(grupo_concurso, estilo_subtitulo))
        
        elementos.append(Paragraph(subtitulo, estilo_subtitulo))
        elementos.append(Spacer(1, 10))
        
        # Criar tabela de dados
        if cargos:
            # Cabeçalho da tabela (mantendo o estilo original com texto simples)
            dados_tabela = [
                ['ID', 'CARGO', 'VAGAS', 'COTA', 'NÍVEL', 'OBJ', 'PRAT', 'TÍT', 'CODIGOTCE']
            ]
            
            # Adicionar dados
            for cargo in cargos:
                id_curso = cargo[0]
                curso = cargo[1] if cargo[1] else ""
                vagas = str(cargo[2]) if cargo[2] else "0"
                cota = str(cargo[3]) if cargo[3] else "0"
                nivel = cargo[4] if cargo[4] else "-"
                objetiva = formatar_sim_nao(cargo[5])
                pratica = formatar_sim_nao(cargo[6])
                titulos = formatar_sim_nao(cargo[7])
                codigotce = cargo[8] if cargo[8] else "-"
                
                dados_tabela.append([
                    id_curso,
                    curso,
                    vagas,
                    cota,
                    nivel,
                    objetiva,
                    pratica,
                    titulos,
                    codigotce
                ])
            
            # Larguras das colunas (NÍVEL aumentado para 4.5 cm)
            col_widths = [
                1.0*cm,   # ID
                11.0*cm,  # CARGO (aumentado 100%)
                1.2*cm,   # VAGAS
                1.2*cm,   # COTA
                4.5*cm,   # NÍVEL (AUMENTADO de 3.5 para 4.5 cm)
                1.2*cm,   # OBJ
                1.2*cm,   # PRAT
                1.2*cm,   # TÍT
                2.5*cm    # CODIGOTCE
            ]
            
            # Criar tabela
            tabela = Table(dados_tabela, colWidths=col_widths, repeatRows=1)
            
            # Estilizar tabela (mantendo as cores originais do título - fundo escuro, texto branco)
            estilo_tabela = TableStyle([
                # Cabeçalho - fundo escuro (como era antes)
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1E2E')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (1, 1), (1, -1), 'LEFT'),  # CARGO alinhado à esquerda
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
                ('TOPPADDING', (0, 0), (-1, 0), 5),
                
                # Corpo da tabela - fundo branco com linhas alternadas
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 7),
                ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#CCCCCC')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ])
            
            tabela.setStyle(estilo_tabela)
            elementos.append(tabela)
            
            # Total de cargos
            elementos.append(Spacer(1, 10))
            elementos.append(Paragraph(f"Total de Cargos: {len(cargos)}", 
                                      ParagraphStyle('TotalStyle', parent=styles['Normal'], fontSize=9, alignment=2, 
                                                    textColor=colors.HexColor('#1E1E2E'), fontName='Helvetica-Bold')))
            elementos.append(Spacer(1, 5))
            
            # Rodapé com data
            elementos.append(Spacer(1, 5))
            elementos.append(Paragraph(f"Documento gerado em: {data_relatorio}", 
                                      ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#999999'), alignment=1)))
        else:
            elementos.append(Paragraph("Nenhum cargo encontrado.", styles['Normal']))
        
        # Gerar PDF
        doc.build(elementos)
        print(f"PDF gerado com sucesso: {caminho_arquivo}")
        return True
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False