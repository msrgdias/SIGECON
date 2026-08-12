from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
    Image,
    PageBreak,
    Flowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
import os

# =========================================================
# FLOWABLE PARA TEXTO ROTACIONADO
# =========================================================
class RotatedParagraph(Flowable):
    def __init__(self, text, style, width=1.2*cm, height=3.5*cm):
        Flowable.__init__(self)
        self.text = text
        self.style = style
        self.width = width
        self.height = height
        self.paragraph = Paragraph(text, style)

    def wrap(self, availWidth, availHeight):
        return self.width, self.height

    def draw(self):
        canv = self.canv
        canv.saveState()
        canv.rotate(90)
        self.paragraph.wrapOn(canv, self.height, self.width)
        self.paragraph.drawOn(canv, 0, -self.width)
        canv.restoreState()


# =========================================================
# TEMPLATE COM RODAPÉ
# =========================================================
class PaginatedDocTemplate(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        self.canv.saveState()
        self.canv.setFont('Helvetica', 8)
        self.canv.drawRightString(
            self.width + self.leftMargin - 10,
            self.bottomMargin - 10,
            f"Página {self.canv.getPageNumber()}"
        )
        self.canv.restoreState()


# =========================================================
# FUNÇÃO PARA OBTER A ORDEM DAS PROVAS POR NÍVEL
# =========================================================
def obter_ordem_provas(conn, id_concurso, nivel):
    """
    Obtém a ordem das provas dos critérios de desempate
    Retorna uma lista com os IDs das provas NA ORDEM CORRETA
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID_PROVA, CRITERIO, ORDEM
        FROM CONCURSO_CRITERIO_DESEMPATE
        WHERE ID_CONCURSO = ?
        AND NIVEL = ?
        AND ID_PROVA <> 0
        ORDER BY ORDEM
    """, (id_concurso, nivel))
    resultados = cursor.fetchall()
    
    print(f"\n📋 ORDEM DOS CRITÉRIOS PARA NÍVEL {nivel}:")
    for row in resultados:
        print(f"   ORDEM {row[2]}: ID_PROVA={row[0]} - {row[1]}")
    
    return [row[0] for row in resultados]


# =========================================================
# FUNÇÃO PARA OBTER O NOME DA PROVA PELO ID
# =========================================================
_cache_nomes_provas = {}

def obter_nome_prova_por_id(conn, id_prova):
    """Obtém o nome da prova a partir do ID_PROVA usando CONCURSO_PROVA"""
    if not id_prova or id_prova == 0:
        return None
    
    if id_prova in _cache_nomes_provas:
        return _cache_nomes_provas[id_prova]
    
    cursor = conn.cursor()
    cursor.execute("""
        SELECT PROVA
        FROM CONCURSO_PROVA
        WHERE ID_CONCURSO_PROVA = ?
    """, (id_prova,))
    resultado = cursor.fetchone()
    nome = resultado[0] if resultado else f"Prova {id_prova}"
    
    _cache_nomes_provas[id_prova] = nome
    return nome


# =========================================================
# FUNÇÃO PARA ADICIONAR CABEÇALHO
# =========================================================
def adicionar_cabecalho(story, titulo_concurso, logo_path):
    if logo_path and os.path.exists(logo_path):
        try:
            logo = Image(logo_path, width=1.8*cm, height=1.8*cm)
            logo.hAlign = 'CENTER'
            story.append(logo)
            story.append(Spacer(1, 3))
        except Exception as e:
            print(f"⚠️ Erro ao carregar logo: {e}")
    
    estilo_titulo = ParagraphStyle(
        'Titulo',
        parent=getSampleStyleSheet()['Heading1'],
        fontSize=14,
        alignment=1,
        textColor=colors.HexColor('#1E1E2E'),
        fontName='Helvetica-Bold'
    )
    story.append(Paragraph(titulo_concurso, estilo_titulo))
    
    estilo_subtitulo = ParagraphStyle(
        'Subtitulo',
        parent=getSampleStyleSheet()['Normal'],
        fontSize=9,
        alignment=1,
        textColor=colors.HexColor('#666666')
    )
    story.append(Paragraph("MAPA DE NOTAS - PROVA OBJETIVA", estilo_subtitulo))
    story.append(Spacer(1, 8))


# =========================================================
# FUNÇÃO PARA CRIAR TABELA - VERSÃO SIMPLIFICADA
# =========================================================
def criar_tabela_candidatos_simples(cargo, candidatos_ordenados, provas_ordenadas, nomes_provas,
                                     estilo_cargo, estilo_cabecalho, estilo_celula, estilo_esquerda):
    """
    Cria uma tabela de forma simples, sem funções aninhadas complexas
    """
    elementos = []
    
    # Título do cargo
    elementos.append(Paragraph(cargo, estilo_cargo))
    elementos.append(Spacer(1, 6))
    
    # Cabeçalho
    cabecalho = [
        Paragraph("<b>Nº</b>", estilo_cabecalho),
        Paragraph("<b>NOME</b>", estilo_cabecalho),
        Paragraph("<b>CARGO</b>", estilo_cabecalho),
    ]
    
    for nome_prova in nomes_provas:
        cabecalho.append(RotatedParagraph(f"<b>{nome_prova}</b><br/>(ACERTOS)", estilo_cabecalho))
        cabecalho.append(RotatedParagraph(f"<b>{nome_prova}</b><br/>(NOTA)", estilo_cabecalho))
    
    cabecalho.append(RotatedParagraph("<b>TOTAL</b><br/>NOTA", estilo_cabecalho))
    cabecalho.append(RotatedParagraph("<b>DATA</b><br/>NASC.", estilo_cabecalho))
    cabecalho.append(RotatedParagraph("<b>SITUAÇÃO</b>", estilo_cabecalho))
    
    dados_tabela = [cabecalho]
    
    # Linhas
    for posicao, candidato in candidatos_ordenados:
        # Formatar data
        data_nasc_str = ""
        if candidato['data_nasc']:
            if isinstance(candidato['data_nasc'], datetime):
                data_nasc_str = candidato['data_nasc'].strftime('%d/%m/%Y')
            else:
                try:
                    dt = datetime.strptime(str(candidato['data_nasc']), '%Y-%m-%d')
                    data_nasc_str = dt.strftime('%d/%m/%Y')
                except:
                    data_nasc_str = str(candidato['data_nasc'])
        
        # Situação e cor
        situacao = candidato['situacao']
        if situacao == "APROVADO":
            cor_situacao = '#00CC00'
            texto_situacao = "APROVADO"
        elif situacao == "CLASSIFICADO":
            cor_situacao = '#0066CC'
            texto_situacao = "CLASSIFICADO"
        elif candidato['status'] == "ELIMINADO":
            cor_situacao = '#FF0000'
            texto_situacao = "ELIMINADO"
        else:
            cor_situacao = '#666666'
            texto_situacao = situacao if situacao else candidato['status']
        
        linha = [
            Paragraph(str(posicao), estilo_celula),
            Paragraph(candidato['nome'], estilo_esquerda),
            Paragraph(cargo[:40], estilo_celula),
        ]
        
        for id_prova in provas_ordenadas:
            if id_prova in candidato['provas']:
                acertos = candidato['provas'][id_prova]['acertos']
                nota = candidato['provas'][id_prova]['nota']
                linha.append(Paragraph(f"<font color='#D32F2F'>{acertos}</font>", estilo_celula))
                linha.append(Paragraph(f"<font color='#1976D2'>{nota:.1f}</font>", estilo_celula))
            else:
                linha.append(Paragraph("-", estilo_celula))
                linha.append(Paragraph("-", estilo_celula))
        
        linha.append(Paragraph(f"<b>{candidato['total_nota']:.1f}</b>", estilo_celula))
        linha.append(Paragraph(data_nasc_str, estilo_celula))
        linha.append(Paragraph(f"<font color='{cor_situacao}'><b>{texto_situacao}</b></font>", estilo_celula))
        
        dados_tabela.append(linha)
    
    # Larguras das colunas
    col_widths = [1.0*cm, 5.0*cm, 5.0*cm]
    for _ in provas_ordenadas:
        col_widths.append(1.5*cm)
        col_widths.append(1.5*cm)
    col_widths.append(1.5*cm)
    col_widths.append(1.6*cm)
    col_widths.append(2.2*cm)
    
    tabela = Table(dados_tabela, colWidths=col_widths, repeatRows=1)
    tabela._argH[0] = 3.5*cm
    
    tabela.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1E2E')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#CCCCCC')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
        ('LEFTPADDING', (0, 0), (-1, -1), 2),
        ('RIGHTPADDING', (0, 0), (-1, -1), 2),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    
    elementos.append(tabela)
    elementos.append(Spacer(1, 10))
    
    return elementos


# =========================================================
# FUNÇÃO PRINCIPAL
# =========================================================
def gerar_pdf_mapa_notas(
    conn,
    titulo_concurso,
    caminho_arquivo,
    data_relatorio,
    nivel_filtro,
    logo_path="assets/images/apice.png"
):
    try:
        # Limpar cache
        global _cache_nomes_provas
        _cache_nomes_provas = {}
        
        cursor = conn.cursor()

        id_concurso = (
            titulo_concurso.split(' - ')[0]
            if ' - ' in titulo_concurso
            else titulo_concurso
        )

        # =====================================================
        # 1. CONSULTA
        # =====================================================
        if nivel_filtro and nivel_filtro != "TODOS":
            query = """
                SELECT 
                    lc.SEQUENCIAL as POSICAO,
                    ci.NOME,
                    ci.DATANASC,
                    cd.ID_PROVA,
                    cd.QUANT_QUEST_ACERT,
                    cd.NOTA,
                    c.CURSO as NOME_CARGO,
                    c.NIVEL,
                    lc.STATUS,
                    lc.SITUACAO,
                    lc.OBS
                FROM LISTAGEM_CANDIDATOS lc
                INNER JOIN CANDIDATO_INSCRICAO ci ON lc.ID_INSC = ci.ID_INSC
                INNER JOIN CURSOS c ON lc.ID_CURSO = c.ID_CURSO
                INNER JOIN CANDIDATO_DESEMPENHO cd ON cd.ID_INSC = ci.ID_INSC AND cd.ID_CONCURSO = lc.ID_CONCURSO
                WHERE lc.ID_CONCURSO = ? AND c.NIVEL = ?
                ORDER BY c.CURSO, lc.SEQUENCIAL, cd.ID_PROVA
            """
            cursor.execute(query, (id_concurso, nivel_filtro))
        else:
            query = """
                SELECT 
                    lc.SEQUENCIAL as POSICAO,
                    ci.NOME,
                    ci.DATANASC,
                    cd.ID_PROVA,
                    cd.QUANT_QUEST_ACERT,
                    cd.NOTA,
                    c.CURSO as NOME_CARGO,
                    c.NIVEL,
                    lc.STATUS,
                    lc.SITUACAO,
                    lc.OBS
                FROM LISTAGEM_CANDIDATOS lc
                INNER JOIN CANDIDATO_INSCRICAO ci ON lc.ID_INSC = ci.ID_INSC
                INNER JOIN CURSOS c ON lc.ID_CURSO = c.ID_CURSO
                INNER JOIN CANDIDATO_DESEMPENHO cd ON cd.ID_INSC = ci.ID_INSC AND cd.ID_CONCURSO = lc.ID_CONCURSO
                WHERE lc.ID_CONCURSO = ?
                ORDER BY c.CURSO, lc.SEQUENCIAL, cd.ID_PROVA
            """
            cursor.execute(query, (id_concurso,))

        resultados = cursor.fetchall()

        if not resultados:
            print("Nenhum resultado encontrado")
            return False

        # =====================================================
        # 2. OBTER ORDEM DAS PROVAS POR NÍVEL
        # =====================================================
        niveis = {}
        cursor.execute("SELECT DISTINCT NIVEL FROM CURSOS WHERE ID_CONCURSO = ?", (id_concurso,))
        for nivel_row in cursor.fetchall():
            nivel = nivel_row[0]
            if nivel:
                niveis[nivel] = obter_ordem_provas(conn, id_concurso, nivel)

        # =====================================================
        # 3. AGRUPAR POR CARGO
        # =====================================================
        cargos = {}
        for row in resultados:
            cargo = row[6]
            obs = row[10] if len(row) > 10 else ""
            
            if cargo not in cargos:
                cargos[cargo] = {'comuns': [], 'pcd': []}
            
            if obs == "PCD":
                cargos[cargo]['pcd'].append(row)
            else:
                cargos[cargo]['comuns'].append(row)

        # =====================================================
        # 4. CONFIGURAR DOCUMENTO
        # =====================================================
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            pagesize=landscape(A4),
            topMargin=1.5*cm,
            bottomMargin=1.5*cm,
            leftMargin=1.5*cm,
            rightMargin=1.5*cm
        )

        styles = getSampleStyleSheet()

        estilo_cargo = ParagraphStyle(
            'Cargo',
            parent=styles['Heading2'],
            fontSize=13,
            alignment=1,
            textColor=colors.HexColor('#0F3460'),
            fontName='Helvetica-Bold'
        )
        estilo_cargo_pcd = ParagraphStyle(
            'CargoPCD',
            parent=styles['Heading2'],
            fontSize=13,
            alignment=1,
            textColor=colors.HexColor('#800080'),
            fontName='Helvetica-Bold'
        )
        estilo_cabecalho = ParagraphStyle(
            'Cabecalho',
            parent=styles['Normal'],
            fontSize=8,
            alignment=1,
            textColor=colors.white,
            fontName='Helvetica-Bold'
        )
        estilo_celula = ParagraphStyle(
            'Celula',
            parent=styles['Normal'],
            fontSize=7,
            alignment=1,
            fontName='Helvetica'
        )
        estilo_esquerda = ParagraphStyle(
            'Esquerda',
            parent=styles['Normal'],
            fontSize=7,
            alignment=0,
            fontName='Helvetica'
        )
        estilo_secao = ParagraphStyle(
            'Secao',
            parent=styles['Heading2'],
            fontSize=14,
            alignment=1,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica-Bold',
            spaceAfter=10
        )

        story = []
        adicionar_cabecalho(story, titulo_concurso, logo_path)

        # =====================================================
        # 5. PROCESSAR CARGOS (COMUNS E PCD)
        # =====================================================
        for idx, (cargo, dados) in enumerate(sorted(cargos.items())):
            
            # Processar candidatos comuns
            if dados['comuns']:
                if idx > 0:
                    story.append(PageBreak())
                    adicionar_cabecalho(story, titulo_concurso, logo_path)
                
                story.append(Paragraph("AMPLA CONCORRÊNCIA", estilo_secao))
                story.append(Spacer(1, 5))
                
                nivel_cargo = dados['comuns'][0][7] if len(dados['comuns'][0]) > 7 else None
                
                # Agrupar candidatos
                candidatos_dict = {}
                for row in dados['comuns']:
                    posicao = row[0]
                    nome = row[1]
                    data_nasc = row[2]
                    id_prova = row[3]
                    acertos = row[4] if row[4] else 0
                    nota = row[5] if row[5] else 0
                    
                    if posicao not in candidatos_dict:
                        candidatos_dict[posicao] = {
                            'nome': nome,
                            'data_nasc': data_nasc,
                            'provas': {},
                            'total_nota': 0,
                            'status': row[8] if len(row) > 8 else "",
                            'situacao': row[9] if len(row) > 9 else "",
                            'obs': row[10] if len(row) > 10 else ""
                        }
                    candidatos_dict[posicao]['provas'][id_prova] = {
                        'acertos': acertos,
                        'nota': nota
                    }
                    candidatos_dict[posicao]['total_nota'] += nota
                
                # Obter ordem das provas
                if nivel_cargo and nivel_cargo in niveis and niveis[nivel_cargo]:
                    provas_ordenadas = niveis[nivel_cargo]
                else:
                    provas_ordenadas = []
                    for c in candidatos_dict.values():
                        for p in c['provas'].keys():
                            if p not in provas_ordenadas:
                                provas_ordenadas.append(p)
                
                # Obter nomes das provas na ordem correta
                nomes_provas = []
                for id_prova in provas_ordenadas:
                    nome = obter_nome_prova_por_id(conn, id_prova)
                    nomes_provas.append(nome)
                    print(f"   ID {id_prova} -> {nome}")
                
                print(f"\n📊 CARGO: {cargo} (Nível: {nivel_cargo})")
                print(f"   Ordem dos IDs: {provas_ordenadas}")
                print(f"   Ordem dos Nomes: {nomes_provas}")
                
                # Ordenar candidatos pela posição
                candidatos_ordenados = sorted(candidatos_dict.items(), key=lambda x: x[0])
                
                # Criar tabela
                elementos_tabela = criar_tabela_candidatos_simples(
                    cargo, candidatos_ordenados, provas_ordenadas, nomes_provas,
                    estilo_cargo, estilo_cabecalho, estilo_celula, estilo_esquerda
                )
                story.extend(elementos_tabela)
            
            # Processar candidatos PCD
            if dados['pcd']:
                story.append(PageBreak())
                adicionar_cabecalho(story, titulo_concurso, logo_path)
                story.append(Paragraph("CANDIDATOS PCD (PESSOAS COM DEFICIÊNCIA)", estilo_secao))
                story.append(Spacer(1, 5))
                
                nivel_cargo = dados['pcd'][0][7] if len(dados['pcd'][0]) > 7 else None
                
                candidatos_dict = {}
                for row in dados['pcd']:
                    posicao = row[0]
                    nome = row[1]
                    data_nasc = row[2]
                    id_prova = row[3]
                    acertos = row[4] if row[4] else 0
                    nota = row[5] if row[5] else 0
                    
                    if posicao not in candidatos_dict:
                        candidatos_dict[posicao] = {
                            'nome': nome,
                            'data_nasc': data_nasc,
                            'provas': {},
                            'total_nota': 0,
                            'status': row[8] if len(row) > 8 else "",
                            'situacao': row[9] if len(row) > 9 else "",
                            'obs': row[10] if len(row) > 10 else ""
                        }
                    candidatos_dict[posicao]['provas'][id_prova] = {
                        'acertos': acertos,
                        'nota': nota
                    }
                    candidatos_dict[posicao]['total_nota'] += nota
                
                if nivel_cargo and nivel_cargo in niveis and niveis[nivel_cargo]:
                    provas_ordenadas = niveis[nivel_cargo]
                else:
                    provas_ordenadas = []
                    for c in candidatos_dict.values():
                        for p in c['provas'].keys():
                            if p not in provas_ordenadas:
                                provas_ordenadas.append(p)
                
                nomes_provas = []
                for id_prova in provas_ordenadas:
                    nome = obter_nome_prova_por_id(conn, id_prova)
                    nomes_provas.append(nome)
                
                print(f"\n📊 CARGO PCD: {cargo} (Nível: {nivel_cargo})")
                print(f"   Ordem dos IDs: {provas_ordenadas}")
                print(f"   Ordem dos Nomes: {nomes_provas}")
                
                candidatos_ordenados = sorted(candidatos_dict.items(), key=lambda x: x[0])
                
                elementos_tabela = criar_tabela_candidatos_simples(
                    f"{cargo} - PCD", candidatos_ordenados, provas_ordenadas, nomes_provas,
                    estilo_cargo_pcd, estilo_cabecalho, estilo_celula, estilo_esquerda
                )
                story.extend(elementos_tabela)

        doc.build(story)
        return True

    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False