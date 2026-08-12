import fdb
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
import os


class PaginatedDocTemplate(SimpleDocTemplate):
    def __init__(self, filename, titulo_concurso, tipo_gabarito, **kw):
        SimpleDocTemplate.__init__(self, filename, **kw)
        self.titulo_concurso = titulo_concurso
        self.tipo_gabarito = tipo_gabarito
        
        # Carregar imagem para o cabeçalho
        self.imagem_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images", "apice.png")
        if not os.path.exists(self.imagem_path):
            self.imagem_path = os.path.join(os.getcwd(), "assets", "images", "apice.png")
        
        # Armazenar o nível atual para cada página
        self.nivel_por_pagina = {}
        self.pagina_atual = 1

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
    
    def beforePage(self):
        """Adiciona cabeçalho antes de cada página"""
        self.canv.saveState()
        
        # Obter o nível para esta página (vem do contentário)
        nivel = self.nivel_por_pagina.get(self.pagina_atual, "")
        
        # Desenhar logo (se existir)
        if os.path.exists(self.imagem_path):
            try:
                from reportlab.lib.utils import ImageReader
                img = ImageReader(self.imagem_path)
                img_width = 1.8*cm
                img_height = 1.5*cm
                self.canv.drawImage(img, self.leftMargin + (self.width - img_width) / 2, 
                                   self.height + self.topMargin - 0.8*cm, 
                                    width=img_width, height=img_height, preserveAspectRatio=True)
            except:
                pass
        
        # Título do concurso - centralizado
        self.canv.setFont('Helvetica-Bold', 16)
        self.canv.setFillColor(colors.HexColor('#1E1E2E'))
        titulo = self.titulo_concurso
        if ' - ' in titulo:
            partes = titulo.split(' - ', 1)
            if len(partes) > 1:
                titulo = partes[1]
        
        titulo_width = self.canv.stringWidth(titulo, 'Helvetica-Bold', 16)
        titulo_x = self.leftMargin + (self.width - titulo_width) / 2
        self.canv.drawString(titulo_x, self.height + self.topMargin - 2.2*cm, titulo)
        
        # Tipo de gabarito - abaixo do título, centralizado
        self.canv.setFont('Helvetica', 10)
        self.canv.setFillColor(colors.HexColor('#666666'))
        tipo_width = self.canv.stringWidth(self.tipo_gabarito, 'Helvetica', 10)
        tipo_x = self.leftMargin + (self.width - tipo_width) / 2
        self.canv.drawString(tipo_x, self.height + self.topMargin - 3.0*cm, self.tipo_gabarito)
        
        # Nível atual - abaixo do tipo, centralizado, em azul
        if nivel:
            self.canv.setFont('Helvetica-Bold', 12)
            self.canv.setFillColor(colors.HexColor('#0F3460'))
            nivel_width = self.canv.stringWidth(nivel, 'Helvetica-Bold', 12)
            nivel_x = self.leftMargin + (self.width - nivel_width) / 2
            self.canv.drawString(nivel_x, self.height + self.topMargin - 3.8*cm, nivel)
        
        self.pagina_atual += 1
        self.canv.restoreState()


def listar_cursos_para_gabarito(conn, id_concurso):
    """Lista todos os cursos para o gabarito"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            c.ID_CURSO,
            c.CODIGO,
            c.CURSO,
            c.NIVEL,
            c.TURNO,
            c.OBJETIVA,
            c.PRATICA,
            c.TITULOS
        FROM CURSOS c
        WHERE c.ID_CONCURSO = ? AND c.CURSO IS NOT NULL
        ORDER BY c.NIVEL, c.CURSO
    """, (id_concurso,))
    return cursor.fetchall()


def salvar_gabarito_publicacao(conn, id_concurso, descricao, gabarito_json):
    """Salva o gabarito de publicação no banco de dados"""
    cursor = conn.cursor()
    
    cursor.execute("SELECT COALESCE(MAX(ID_GABARITO), 0) + 1 FROM CONCURSO_GABARITO")
    id_gabarito = cursor.fetchone()[0]
    
    data_atual = datetime.now().strftime("%Y-%m-%d")
    hora_atual = datetime.now().strftime("%H:%M:%S")
    
    cursor.execute("""
        INSERT INTO CONCURSO_GABARITO (ID_GABARITO, DESCRICAO, ID_CONCURSO, GABARITO, DATA, HORA)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (id_gabarito, descricao, id_concurso, gabarito_json, data_atual, hora_atual))
    
    conn.commit()
    return id_gabarito


def buscar_gabarito_publicacao_por_tipo(conn, id_concurso, tipo):
    """Busca gabarito de publicação por tipo"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT FIRST 1 GABARITO FROM CONCURSO_GABARITO
        WHERE ID_CONCURSO = ? AND DESCRICAO = ?
        ORDER BY ID_GABARITO DESC
    """, (id_concurso, tipo))
    resultado = cursor.fetchone()
    if resultado:
        import ast
        return ast.literal_eval(resultado[0])
    return {}


def excluir_gabarito(conn, id_curso):
    """Exclui o gabarito do curso"""
    cursor = conn.cursor()
    cursor.execute("""
        DELETE FROM CONCURSO_GABARITO 
        WHERE ID_GABARITO = ?
    """, (id_curso,))
    conn.commit()
    return True


def verificar_gabarito_existente(conn, id_curso):
    """Verifica se já existe gabarito para o curso"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) FROM CONCURSO_GABARITO 
        WHERE ID_GABARITO = ?
    """, (id_curso,))
    return cursor.fetchone()[0] > 0


def buscar_gabarito_existente(conn, id_curso):
    """Busca o gabarito existente para o curso"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT GABARITO, LENGTH(GABARITO) as NUM_QUESTOES 
        FROM CONCURSO_GABARITO 
        WHERE ID_GABARITO = ?
    """, (id_curso,))
    resultado = cursor.fetchone()
    if resultado:
        return resultado[0], resultado[1]
    return None, 0


def buscar_todos_gabaritos_por_curso(conn, id_concurso):
    """Busca todos os gabaritos cadastrados por curso"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            c.ID_CURSO,
            c.CURSO,
            c.NIVEL,
            cg.GABARITO
        FROM CURSOS c
        INNER JOIN CONCURSO_GABARITO cg ON c.ID_CURSO = cg.ID_GABARITO
        WHERE c.ID_CONCURSO = ?
        ORDER BY c.NIVEL, c.CURSO
    """, (id_concurso,))
    
    resultados = cursor.fetchall()
    return [{
        'id_curso': r[0],
        'curso': r[1],
        'nivel': r[2],
        'gabarito': r[3]
    } for r in resultados]


def gerar_pdf_gabarito_publicacao(conn, id_concurso, titulo_concurso, gabarito_data, tipo_gabarito, data_relatorio, caminho_arquivo):
    """Gera PDF com os gabaritos dos cargos por nível - documento único com cabeçalho em todas as páginas"""
    try:
        # Buscar os níveis distintos
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DISTINCT NIVEL
            FROM CURSOS
            WHERE ID_CONCURSO = ? AND NIVEL IS NOT NULL AND NIVEL != ''
            ORDER BY NIVEL
        """, (id_concurso,))
        
        niveis_distintos = [row[0] for row in cursor.fetchall()]
        
        if not niveis_distintos:
            niveis_distintos = ["FUNDAMENTAL", "MÉDIO", "TÉCNICO", "SUPERIOR", "SUPERIOR MAGISTERIO", "PÓS-GRADUAÇÃO", "OUTROS"]
        
        # Agrupar cargos por nível
        cargos_por_nivel = {}
        for cargo in gabarito_data:
            nivel = cargo['nivel'] if cargo['nivel'] else "OUTROS"
            if nivel not in cargos_por_nivel:
                cargos_por_nivel[nivel] = []
            cargos_por_nivel[nivel].append(cargo)
        
        # Configuração - 10 questões por linha
        colunas_por_linha = 10
        
        # Criar documento único com template personalizado
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            titulo_concurso=titulo_concurso,
            tipo_gabarito=tipo_gabarito,
            pagesize=A4,
            topMargin=5.5*cm,
            bottomMargin=1.5*cm,
            leftMargin=1.5*cm,
            rightMargin=1.5*cm
        )
        
        styles = getSampleStyleSheet()
        
        # Estilos
        estilo_cargo = ParagraphStyle(
            'CargoTitle',
            parent=styles['Heading3'],
            fontSize=11,
            alignment=1,
            spaceAfter=8,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica-Bold',
        )
        
        estilo_numero_questao = ParagraphStyle(
            'NumeroQuestao',
            parent=styles['Normal'],
            fontSize=8,
            alignment=1,
            textColor=colors.HexColor('#FFFFFF'),
            fontName='Helvetica-Bold',
        )
        
        estilo_resposta = ParagraphStyle(
            'Resposta',
            parent=styles['Normal'],
            fontSize=10,
            alignment=1,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica-Bold',
        )
        
        estilo_rodape = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            alignment=1,
            textColor=colors.HexColor('#999999'),
        )
        
        # Função para criar os elementos de um cargo
        def criar_elementos_cargo(curso, gabarito_str):
            elementos_cargo = []
            
            elementos_cargo.append(Paragraph(curso, estilo_cargo))
            elementos_cargo.append(Spacer(1, 8))
            
            if gabarito_str and gabarito_str != "Não informado":
                num_questoes = len(gabarito_str)
                num_linhas = (num_questoes + colunas_por_linha - 1) // colunas_por_linha
                
                dados_tabela = []
                
                for linha in range(num_linhas):
                    inicio = linha * colunas_por_linha
                    fim = min(inicio + colunas_por_linha, num_questoes)
                    
                    # Linha dos números
                    linha_numeros = []
                    for i in range(inicio + 1, fim + 1):
                        linha_numeros.append(Paragraph(str(i), estilo_numero_questao))
                    while len(linha_numeros) < colunas_por_linha:
                        linha_numeros.append(Paragraph("", estilo_numero_questao))
                    dados_tabela.append(linha_numeros)
                    
                    # Linha das respostas
                    linha_respostas = []
                    for i in range(inicio, fim):
                        letra = gabarito_str[i]
                        linha_respostas.append(Paragraph(letra, estilo_resposta))
                    while len(linha_respostas) < colunas_por_linha:
                        linha_respostas.append(Paragraph("", estilo_resposta))
                    dados_tabela.append(linha_respostas)
                
                col_widths = [1.1*cm] * colunas_por_linha
                tabela = Table(dados_tabela, colWidths=col_widths, repeatRows=0)
                
                estilo_tabela = TableStyle([
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#CCCCCC')),
                ])
                
                for linha in range(len(dados_tabela)):
                    if linha % 2 == 0:
                        estilo_tabela.add('BACKGROUND', (0, linha), (-1, linha), colors.HexColor('#0F3460'))
                        estilo_tabela.add('TEXTCOLOR', (0, linha), (-1, linha), colors.white)
                        estilo_tabela.add('FONTNAME', (0, linha), (-1, linha), 'Helvetica-Bold')
                        estilo_tabela.add('FONTSIZE', (0, linha), (-1, linha), 7)
                        estilo_tabela.add('TOPPADDING', (0, linha), (-1, linha), 4)
                        estilo_tabela.add('BOTTOMPADDING', (0, linha), (-1, linha), 4)
                    else:
                        estilo_tabela.add('BACKGROUND', (0, linha), (-1, linha), colors.white)
                        estilo_tabela.add('TEXTCOLOR', (0, linha), (-1, linha), colors.black)
                        estilo_tabela.add('FONTNAME', (0, linha), (-1, linha), 'Helvetica-Bold')
                        estilo_tabela.add('FONTSIZE', (0, linha), (-1, linha), 10)
                        estilo_tabela.add('TOPPADDING', (0, linha), (-1, linha), 5)
                        estilo_tabela.add('BOTTOMPADDING', (0, linha), (-1, linha), 5)
                
                tabela.setStyle(estilo_tabela)
                elementos_cargo.append(tabela)
            else:
                elementos_cargo.append(Paragraph(
                    "Gabarito não informado",
                    ParagraphStyle('NoData', parent=styles['Normal'], fontSize=10, alignment=1, textColor=colors.HexColor('#999999'))
                ))
            
            return elementos_cargo
        
        # Construir elementos do documento único
        elementos = []
        
        # Adicionar espaçamento inicial
        elementos.append(Spacer(1, 0.5*cm))
        
        # Para cada nível, adicionar uma quebra de página e os cargos
        primeiro_nivel = True
        for nivel in niveis_distintos:
            if nivel in cargos_por_nivel:
                if not primeiro_nivel:
                    elementos.append(PageBreak())
                primeiro_nivel = False
                
                # Registrar o nível para o cabeçalho da próxima página
                # (o cabeçalho é desenhado antes do conteúdo da página)
                
                # Adicionar título do nível (visível no conteúdo também)
                estilo_nivel = ParagraphStyle(
                    'NivelTitle',
                    parent=styles['Heading2'],
                    fontSize=14,
                    alignment=1,
                    spaceAfter=8,
                    textColor=colors.HexColor('#0F3460'),
                    fontName='Helvetica-Bold',
                )
                elementos.append(Paragraph(f"{nivel}", estilo_nivel))
                elementos.append(Spacer(1, 8))
                
                for cargo in cargos_por_nivel[nivel]:
                    curso = cargo['curso'] or "-"
                    gabarito_str = cargo['gabarito'] or ""
                    
                    cargo_elementos = criar_elementos_cargo(curso, gabarito_str)
                    elementos.append(KeepTogether(cargo_elementos))
                    elementos.append(Spacer(1, 10))
        
        # Adicionar rodapé com a data no final do documento
        elementos.append(Spacer(1, 30))
        elementos.append(Paragraph(
            f"Documento gerado em: {data_relatorio}",
            estilo_rodape
        ))
        
        # Construir o PDF
        doc.build(elementos)
        
        return True, f"PDF gerado com sucesso: {os.path.basename(caminho_arquivo)}"
        
    except Exception as e:
        print(f"Erro ao gerar PDF de gabarito: {e}")
        import traceback
        traceback.print_exc()
        return False, f"Erro: {str(e)}"