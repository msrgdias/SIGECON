from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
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


def gerar_pdf_homologados(conn, titulo_concurso, caminho_arquivo, data_relatorio, tipo_relacao):
    """Gera PDF com lista de candidatos com imagem no topo"""
    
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
        
        # =========================================================
        # DEFINIR SUBTÍTULO APENAS COM BASE NO TIPO (SEM FILTROS)
        # =========================================================
        if tipo_relacao == "PRELIMINAR":
            subtitulo = "INSCRIÇÕES HOMOLOGADAS - RELAÇÃO PRELIMINAR"
        elif tipo_relacao == "PRELIMINAR_RETIFICADO":
            subtitulo = "INSCRIÇÕES HOMOLOGADAS - RELAÇÃO PRELIMINAR (RETIFICADO)"
        elif tipo_relacao == "OFICIAL":
            subtitulo = "INSCRIÇÕES HOMOLOGADAS - RELAÇÃO OFICIAL"
        elif tipo_relacao == "OFICIAL_RETIFICADO":
            subtitulo = "INSCRIÇÕES HOMOLOGADAS - RELAÇÃO OFICIAL (RETIFICADO)"
        else:
            subtitulo = "INSCRIÇÕES HOMOLOGADAS"
        
        # SQL para buscar todos os candidatos (SEM FILTROS ADICIONAIS)
        cursor.execute("""
            SELECT ci.NOME, ci.CPF, COALESCE(c.CURSO, 'Sem cargo') as CARGO
            FROM CANDIDATO_INSCRICAO ci
            LEFT JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
            ORDER BY ci.NOME
        """)
        candidatos = cursor.fetchall()
        
        print(f"Encontrados {len(candidatos)} candidatos para {subtitulo}")
        
        # Criar PDF com template personalizado - REDUZINDO topMargin
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            pagesize=A4,
            topMargin=1*cm,
            bottomMargin=1.5*cm,
            leftMargin=2*cm,
            rightMargin=2*cm
        )
        
        styles = getSampleStyleSheet()
        
        # =========================================================
        # ESTILO PARA TEXTO COM QUEBRA DE LINHA
        # =========================================================
        estilo_celula = ParagraphStyle(
            'CelulaStyle',
            parent=styles['Normal'],
            fontSize=8,
            leading=10,
            alignment=0,  # Esquerda
            fontName='Helvetica',
            wordWrap='CJK',  # Permite quebra de palavras longas
        )
        
        estilo_celula_centralizada = ParagraphStyle(
            'CelulaStyleCenter',
            parent=styles['Normal'],
            fontSize=8,
            leading=10,
            alignment=1,  # Centralizado
            fontName='Helvetica',
            wordWrap='CJK',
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
        
        # =========================================================
        # FUNÇÃO PARA CRIAR PARAGRAPH COM QUEBRA DE TEXTO
        # =========================================================
        def criar_paragraph(texto, estilo, max_caracteres_por_linha=40):
            """
            Cria um Paragraph com quebra de texto automática
            """
            if not texto or texto == "Não informado" or str(texto).strip() == "":
                return Paragraph("-", estilo)
            
            texto_str = str(texto).strip()
            
            # Se o texto for curto, retorna direto
            if len(texto_str) <= max_caracteres_por_linha:
                return Paragraph(texto_str, estilo)
            
            # Quebrar o texto em várias linhas
            palavras = texto_str.split()
            linhas = []
            linha_atual = ""
            
            for palavra in palavras:
                # Verificar se a palavra cabe na linha atual
                if len(linha_atual) + len(palavra) + 1 <= max_caracteres_por_linha:
                    if linha_atual:
                        linha_atual += " " + palavra
                    else:
                        linha_atual = palavra
                else:
                    # Se a palavra não cabe, adiciona a linha atual e começa nova
                    if linha_atual:
                        linhas.append(linha_atual)
                    # Se a palavra é maior que o limite, força quebra
                    if len(palavra) > max_caracteres_por_linha:
                        # Quebrar palavra muito longa
                        for i in range(0, len(palavra), max_caracteres_por_linha):
                            linhas.append(palavra[i:i+max_caracteres_por_linha])
                        linha_atual = ""
                    else:
                        linha_atual = palavra
            
            # Adicionar última linha
            if linha_atual:
                linhas.append(linha_atual)
            
            # Juntar as linhas com <br/> para quebra no PDF
            texto_quebrado = '<br/>'.join(linhas)
            
            return Paragraph(texto_quebrado, estilo)
        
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
        
        # Carregar imagem
        imagem_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images", "apice.png")
        
        if not os.path.exists(imagem_path):
            imagem_path = os.path.join(os.getcwd(), "assets", "images", "apice.png")
        
        # Construir conteúdo do PDF
        elementos = []
        
        # Adicionar imagem no topo (com espaçamento reduzido)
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
        
        # Adicionar indicador de retificação se for o caso
        if "RETIFICADO" in tipo_relacao:
            estilo_retificado = ParagraphStyle(
                'Retificado',
                parent=styles['Normal'],
                fontSize=9,
                alignment=1,
                textColor=colors.HexColor('#FF0000'),
                fontName='Helvetica-Bold',
            )
            elementos.append(Paragraph("*** DOCUMENTO RETIFICADO ***", estilo_retificado))
        
        elementos.append(Spacer(1, 10))
        
        # Criar tabela de dados
        if candidatos:
            # Cabeçalho da tabela
            dados_tabela = [
                ['NOME DO CANDIDATO', 'CARGO', 'CPF']
            ]
            
            # Adicionar dados com quebra de texto
            for candidato in candidatos:
                nome = criar_paragraph(
                    str(candidato[0]) if candidato[0] else "Não informado",
                    estilo_celula,
                    50  # Máximo de caracteres por linha para nome
                )
                cargo = criar_paragraph(
                    str(candidato[2]) if candidato[2] else "Sem cargo",
                    estilo_celula,
                    35  # Máximo de caracteres por linha para cargo
                )
                cpf_mascarado = mascarar_cpf(candidato[1])
                
                # CPF não precisa de quebra
                dados_tabela.append([
                    nome,
                    cargo,
                    cpf_mascarado
                ])
            
            # Calcular larguras das colunas
            col_widths = [10*cm, 6*cm, 3.5*cm]
            
            # Criar tabela
            tabela = Table(dados_tabela, colWidths=col_widths, repeatRows=1)
            
            # Estilizar tabela
            estilo_tabela = TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1E2E')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                ('ALIGN', (1, 1), (1, -1), 'LEFT'),
                ('ALIGN', (2, 1), (2, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('TOPPADDING', (0, 0), (-1, 0), 6),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ])
            
            tabela.setStyle(estilo_tabela)
            elementos.append(tabela)
            
            # Rodapé com data
            elementos.append(Spacer(1, 15))
            elementos.append(Paragraph(f"Documento gerado em: {data_relatorio}", 
                                      ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#999999'), alignment=1)))
        else:
            elementos.append(Paragraph("Nenhum candidato encontrado.", styles['Normal']))
        
        # Gerar PDF
        doc.build(elementos)
        print(f"PDF gerado com sucesso: {caminho_arquivo}")
        return True
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False