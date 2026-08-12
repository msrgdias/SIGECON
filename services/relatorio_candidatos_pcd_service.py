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


def gerar_pdf_candidatos_pcd(conn, titulo_concurso, caminho_arquivo, data_relatorio, tipo_relacao):
    """Gera PDF com lista de candidatos PCD (deferidos/indeferidos)
    Retorna: (sucesso, mensagem, caminho_arquivo)
    """
    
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
        
        # Definir o subtítulo baseado no tipo de relação
        if tipo_relacao == "PRELIMINAR":
            subtitulo = "CANDIDATOS PCD - RELAÇÃO PRELIMINAR"
        else:
            subtitulo = "CANDIDATOS PCD - RELAÇÃO OFICIAL"
        
        # Buscar candidatos PCD da tabela DEFICIENCIA
        cursor.execute("""
            SELECT 
                ci.NOME,
                ci.CPF,
                c.CURSO as CARGO,
                d.STATUS
            FROM DEFICIENCIA d
            INNER JOIN CANDIDATO_INSCRICAO ci ON d.ID_INSC = ci.ID_INSC
            LEFT JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
            ORDER BY ci.NOME
        """)
        candidatos = cursor.fetchall()
        
        print(f"Encontrados {len(candidatos)} candidatos PCD")
        
        # Verificar se há candidatos
        if len(candidatos) == 0:
            print("Nenhum candidato PCD encontrado para gerar o relatório.")
            return False, "Nenhum candidato PCD encontrado para gerar o relatório.", None
        
        # Criar PDF com template personalizado
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            pagesize=A4,
            topMargin=1*cm,
            bottomMargin=1.5*cm,
            leftMargin=1.5*cm,
            rightMargin=1.5*cm
        )
        
        styles = getSampleStyleSheet()
        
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
        
        # Estilo para texto do cargo com quebra de linha
        estilo_cargo = ParagraphStyle(
            'CargoStyle',
            parent=styles['Normal'],
            fontSize=8,
            leading=10,
            alignment=0,
            fontName='Helvetica',
        )
        
        # Estilo para texto do nome com quebra de linha
        estilo_nome = ParagraphStyle(
            'NomeStyle',
            parent=styles['Normal'],
            fontSize=8,
            leading=10,
            alignment=0,
            fontName='Helvetica',
        )
        
        # Função para mascarar CPF
        def mascarar_cpf(cpf):
            if not cpf or cpf == "Não informado" or str(cpf).strip() == "":
                return "***.***.***-**"
            cpf_limpo = str(cpf).replace(".", "").replace("-", "").replace(" ", "")
            if len(cpf_limpo) == 11:
                return f"{cpf_limpo[:3]}.***.***-{cpf_limpo[-2:]}"
            elif len(cpf_limpo) == 9:
                return f"{cpf_limpo[:3]}.***.***-**"
            return "***.***.***-**"
        
        # Função para formatar status
        def formatar_status(status):
            if status == "SIM":
                return "DEFERIDO"
            elif status == "NAO":
                return "INDEFERIDO"
            return "PENDENTE"
        
        # Função para criar Paragraph com quebra de linha
        def criar_paragraph(texto, estilo):
            if not texto or texto == "Não informado":
                return Paragraph("-", estilo)
            texto_str = str(texto)
            if len(texto_str) > 50:
                palavras = texto_str.split()
                linhas = []
                linha_atual = ""
                for palavra in palavras:
                    if len(linha_atual) + len(palavra) + 1 <= 50:
                        if linha_atual:
                            linha_atual += " " + palavra
                        else:
                            linha_atual = palavra
                    else:
                        if linha_atual:
                            linhas.append(linha_atual)
                        linha_atual = palavra
                if linha_atual:
                    linhas.append(linha_atual)
                texto_str = '<br/>'.join(linhas)
            return Paragraph(texto_str, estilo)
        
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
        if candidatos:
            # Cabeçalho da tabela
            dados_tabela = [
                ['NOME DO CANDIDATO', 'CARGO', 'CPF', 'STATUS']
            ]
            
            # Adicionar dados
            for candidato in candidatos:
                nome = criar_paragraph(candidato[0] or "Não informado", estilo_nome)
                cargo = criar_paragraph(candidato[2] if candidato[2] else "Sem cargo", estilo_cargo)
                cpf_mascarado = mascarar_cpf(candidato[1])
                status = formatar_status(candidato[3])
                
                dados_tabela.append([
                    nome,
                    cargo,
                    cpf_mascarado,
                    status
                ])
            
            # Calcular larguras das colunas
            col_widths = [7*cm, 5.5*cm, 3.5*cm, 2.5*cm]
            
            # Criar tabela
            tabela = Table(dados_tabela, colWidths=col_widths, repeatRows=1)
            
            # Estilizar tabela
            estilo_tabela = TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1E2E')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('TOPPADDING', (0, 0), (-1, 0), 6),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                ('ALIGN', (1, 1), (1, -1), 'LEFT'),
                ('ALIGN', (2, 0), (2, -1), 'CENTER'),
                ('ALIGN', (3, 0), (3, -1), 'CENTER'),
                ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#CCCCCC')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ])
            
            tabela.setStyle(estilo_tabela)
            elementos.append(tabela)
            
            # Totais
            total_deferidos = sum(1 for c in candidatos if c[3] == "SIM")
            total_indeferidos = sum(1 for c in candidatos if c[3] == "NAO")
            
            elementos.append(Spacer(1, 10))
            elementos.append(Paragraph(f"Total de Candidatos PCD: {len(candidatos)}", 
                                      ParagraphStyle('TotalBase', parent=styles['Normal'], fontSize=9, alignment=2, 
                                                    textColor=colors.HexColor('#1E1E2E'), fontName='Helvetica-Bold')))
            elementos.append(Paragraph(f"  Deferidos: {total_deferidos}  |  Indeferidos: {total_indeferidos}", 
                                      ParagraphStyle('TotalDetalhe', parent=styles['Normal'], fontSize=9, alignment=2, 
                                                    textColor=colors.HexColor('#666666'), fontName='Helvetica')))
            elementos.append(Spacer(1, 5))
            
            # Rodapé com data
            elementos.append(Spacer(1, 5))
            elementos.append(Paragraph(f"Documento gerado em: {data_relatorio}", 
                                      ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#999999'), alignment=1)))
        
        # Gerar PDF
        doc.build(elementos)
        print(f"PDF gerado com sucesso: {caminho_arquivo}")
        return True, "PDF gerado com sucesso", caminho_arquivo
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False, f"Erro ao gerar PDF: {str(e)[:100]}", None