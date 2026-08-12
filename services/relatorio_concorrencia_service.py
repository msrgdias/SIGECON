from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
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

def gerar_pdf_concorrencia(conn, titulo_concurso, caminho_arquivo, data_relatorio, tipo_relacao="OFICIAL"):
    """Gera PDF com lista de cargos, vagas, candidatos e concorrência"""
    
    try:
        cursor = conn.cursor()
        
        # Buscar informações do concurso
        cursor.execute("""
            SELECT FIRST 1 DESCRICAO, TIPO, ANO_REFERENCIA
            FROM CONCURSO 
        """)
        concurso = cursor.fetchone()
        
        if concurso:
            descricao_concurso = str(concurso[0]) if concurso[0] else "Não informado"
            tipo_concurso = str(concurso[1]) if concurso[1] else ""
            ano_referencia = str(concurso[2]) if concurso[2] else ""
        else:
            descricao_concurso = "Não informado"
            tipo_concurso = ""
            ano_referencia = ""
        
        # SQL para buscar cargos com número de candidatos
        cursor.execute("""
            SELECT 
                c.CURSO,
                c.NUMERO_VAGAS,
                COUNT(ci.ID_INSC) as TOTAL_CANDIDATOS,
                CASE 
                    WHEN c.NUMERO_VAGAS > 0 THEN CAST(COUNT(ci.ID_INSC) AS DECIMAL(10,2)) / c.NUMERO_VAGAS 
                    ELSE 0 
                END as CONCORRENCIA
            FROM CURSOS c
            LEFT JOIN CANDIDATO_INSCRICAO ci ON ci.ID_CURSO = c.ID_CURSO
            GROUP BY c.ID_CURSO, c.CURSO, c.NUMERO_VAGAS
            ORDER BY c.CURSO
        """)
        cargos = cursor.fetchall()
        
        print(f"Encontrados {len(cargos)} cargos")
        
        # Calcular total de candidatos
        total_candidatos = sum(cargo[2] for cargo in cargos) if cargos else 0
        
        # Criar PDF com template personalizado (mantendo A4 retrato)
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            pagesize=A4,
            topMargin=1*cm,
            bottomMargin=1.5*cm,
            leftMargin=2*cm,
            rightMargin=2*cm
        )
        
        styles = getSampleStyleSheet()
        
        # Estilo para texto com quebra de linha automática (CARGO)
        estilo_texto = ParagraphStyle(
            'TextoWrap',
            parent=styles['Normal'],
            fontSize=8,
            leading=10,
            alignment=0,  # LEFT
            wordWrap='CJK'  # Permite quebra de linha em qualquer caractere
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
        
        estilo_total = ParagraphStyle(
            'TotalStyle',
            parent=styles['Normal'],
            fontSize=9,
            alignment=2,  # Direita
            spaceAfter=3,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica-Bold',
        )
        
        subtitulo = "CONCORRÊNCIA"
        
        # Função para formatar concorrência
        def formatar_concorrencia(valor):
            if valor is None or valor == 0:
                return "0,00"
            return f"{valor:.2f}".replace('.', ',')
        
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
        
        # Tipo do concurso
        if tipo_concurso:
            elementos.append(Paragraph(tipo_concurso, estilo_subtitulo))
        
        elementos.append(Paragraph(subtitulo, estilo_subtitulo))
        elementos.append(Spacer(1, 10))
        
        # Criar tabela de dados
        if cargos:
            # Cabeçalho da tabela (mantendo o estilo original)
            dados_tabela = [
                ['CARGO', 'VAGAS', 'CANDIDATOS', 'CONCORRÊNCIA']
            ]
            
            # Adicionar dados
            for cargo in cargos:
                nome_cargo = str(cargo[0]) if cargo[0] else "Não informado"
                vagas = cargo[1] if cargo[1] else 0
                candidatos = cargo[2] if cargo[2] else 0
                concorrencia = cargo[3] if cargo[3] else 0
                
                # CARGO: usando Paragraph para quebra automática de linha
                cargo_paragraph = Paragraph(nome_cargo, estilo_texto)
                
                dados_tabela.append([
                    cargo_paragraph,
                    str(vagas),
                    str(candidatos),
                    formatar_concorrencia(concorrencia)
                ])
            
            # Larguras das colunas (mantendo as originais)
            col_widths = [9*cm, 2.5*cm, 3*cm, 3*cm]
            
            # Criar tabela
            tabela = Table(dados_tabela, colWidths=col_widths, repeatRows=1)
            
            # Estilizar tabela (MANTENDO AS CORES ORIGINAIS)
            estilo_tabela = TableStyle([
                # Cabeçalho - fundo escuro, texto branco (ORIGINAL)
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1E2E')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('TOPPADDING', (0, 0), (-1, 0), 6),
                
                # Corpo da tabela - fundo branco com linhas alternadas (ORIGINAL)
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ALIGN', (1, 1), (-1, -1), 'CENTER'),  # VAGAS, CANDIDATOS, CONCORRÊNCIA centralizados
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),  # Alterado para TOP para permitir quebra de linha
            ])
            
            tabela.setStyle(estilo_tabela)
            elementos.append(tabela)
            
            # Adicionar total de candidatos (somente somatório)
            elementos.append(Spacer(1, 10))
            elementos.append(Paragraph(f"Total de Candidatos: {total_candidatos}", estilo_total))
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