from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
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


def gerar_pdf_distribuicao_provas(conn, titulo_concurso, caminho_arquivo, data_relatorio, turno_filtro=None):
    """Gera PDF com a distribuição de provas por setor e sala"""
    
    try:
        cursor = conn.cursor()
        
        # Buscar ID do concurso
        cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
        id_concurso = cursor.fetchone()[0]
        print(f"ID do Concurso: {id_concurso}")
        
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
        
        # =========================================================
        # CONSULTA COM ORDENAÇÃO SIMPLES (sem CAST problemático)
        # =========================================================
        
        if turno_filtro is not None:
            cursor.execute("""
                SELECT
                    cs.CODIGO AS CODIGO_SETOR,
                    cs.DESCRICAO AS DESCRICAO_SETOR,
                    cs.ENDERECO,
                    cs.NUMERO,
                    cs.BAIRRO,
                    cs.COMPLEMENTO,
                    cs.CIDADE,
                    cs.UF,
                    cs.ID_GRUPO_DISTRIBUICAO AS TURNO,
                    cci.SALA,
                    c.CURSO AS NOME_CURSO,
                    COUNT(*) AS TOTAL_CANDIDATOS,
                    MIN(cci.CARTEIRA) AS CARTEIRA_INICIAL,
                    MAX(cci.CARTEIRA) AS CARTEIRA_FINAL
                FROM CANDIDATO_INSCRICAO ci
                INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
                INNER JOIN CANDIDATO_CARTAO_INSC cci ON cci.ID_INSCRICAO = ci.ID_INSC
                INNER JOIN CONCURSO_SETOR cs ON cs.ID_SETOR = cci.ID_SETOR
                WHERE cs.ID_CONCURSO = ? AND cs.ID_GRUPO_DISTRIBUICAO = ?
                GROUP BY 
                    cs.CODIGO,
                    cs.DESCRICAO,
                    cs.ENDERECO,
                    cs.NUMERO,
                    cs.BAIRRO,
                    cs.COMPLEMENTO,
                    cs.CIDADE,
                    cs.UF,
                    cs.ID_GRUPO_DISTRIBUICAO,
                    cci.SALA,
                    c.CURSO
                ORDER BY
                    cs.CODIGO,
                    cci.SALA,
                    MIN(cci.CARTEIRA)
            """, (id_concurso, turno_filtro))
        else:
            cursor.execute("""
                SELECT
                    cs.CODIGO AS CODIGO_SETOR,
                    cs.DESCRICAO AS DESCRICAO_SETOR,
                    cs.ENDERECO,
                    cs.NUMERO,
                    cs.BAIRRO,
                    cs.COMPLEMENTO,
                    cs.CIDADE,
                    cs.UF,
                    cs.ID_GRUPO_DISTRIBUICAO AS TURNO,
                    cci.SALA,
                    c.CURSO AS NOME_CURSO,
                    COUNT(*) AS TOTAL_CANDIDATOS,
                    MIN(cci.CARTEIRA) AS CARTEIRA_INICIAL,
                    MAX(cci.CARTEIRA) AS CARTEIRA_FINAL
                FROM CANDIDATO_INSCRICAO ci
                INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
                INNER JOIN CANDIDATO_CARTAO_INSC cci ON cci.ID_INSCRICAO = ci.ID_INSC
                INNER JOIN CONCURSO_SETOR cs ON cs.ID_SETOR = cci.ID_SETOR
                WHERE cs.ID_CONCURSO = ?
                GROUP BY 
                    cs.CODIGO,
                    cs.DESCRICAO,
                    cs.ENDERECO,
                    cs.NUMERO,
                    cs.BAIRRO,
                    cs.COMPLEMENTO,
                    cs.CIDADE,
                    cs.UF,
                    cs.ID_GRUPO_DISTRIBUICAO,
                    cci.SALA,
                    c.CURSO
                ORDER BY
                    cs.CODIGO,
                    cci.SALA,
                    MIN(cci.CARTEIRA)
            """, (id_concurso,))
        
        registros = cursor.fetchall()
        
        print(f"Encontrados {len(registros)} registros de distribuição")
        
        # Debug: mostrar detalhes dos primeiros registros
        for i, reg in enumerate(registros[:10]):
            print(f"Registro {i+1}:")
            print(f"  - Setor: {reg[0]}")
            print(f"  - Descricao Setor: {reg[1]}")
            print(f"  - Sala: {reg[9]}")
            print(f"  - Nome Curso: '{reg[10]}'")
            print(f"  - Total Candidatos: {reg[11]}")
            print(f"  - Carteira Inicial: {reg[12]}")
            print(f"  - Carteira Final: {reg[13]}")
            print("-" * 50)
        
        # Agrupar por setor
        setores_dict = {}
        for registro in registros:
            codigo_setor = registro[0]
            nome_curso = registro[10] if registro[10] and registro[10].strip() else "Curso não definido"
            
            if codigo_setor not in setores_dict:
                setores_dict[codigo_setor] = {
                    'codigo': codigo_setor,
                    'descricao': registro[1],
                    'endereco': registro[2] or "",
                    'numero': registro[3] or "",
                    'bairro': registro[4] or "",
                    'complemento': registro[5] or "",
                    'cidade': registro[6] or "",
                    'uf': registro[7] or "",
                    'turno': registro[8],
                    'salas': []
                }
            
            setores_dict[codigo_setor]['salas'].append({
                'sala': registro[9],
                'nome_curso': nome_curso,
                'total_candidatos': registro[11],
                'carteira_inicial': registro[12] if registro[12] else 1,
                'carteira_final': registro[13] if registro[13] else registro[12] if registro[12] else 1
            })
        
        setores = list(setores_dict.values())
        setores.sort(key=lambda x: x['codigo'])
        
        # =========================================================
        # ORDENAÇÃO CORRIGIDA NO PYTHON
        # Converte sala para inteiro para ordenação numérica correta
        # =========================================================
        for setor in setores:
            setor['salas'].sort(key=lambda x: (int(x['sala']), int(x['carteira_inicial'])))
        
        if not setores:
            return False, "Nenhum setor ou sala encontrado para gerar a distribuição de provas.", None
        
        # Criar PDF
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            pagesize=A4,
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
            spaceAfter=6,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica-Bold',
        )
        
        estilo_subtitulo = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontSize=11,
            alignment=1,
            spaceAfter=4,
            textColor=colors.HexColor('#666666'),
        )
        
        estilo_setor_titulo = ParagraphStyle(
            'SetorTitle',
            parent=styles['Heading2'],
            fontSize=13,
            alignment=0,
            spaceAfter=4,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica-Bold',
        )
        
        estilo_info_linha = ParagraphStyle(
            'InfoLinha',
            parent=styles['Normal'],
            fontSize=9,
            alignment=0,
            leading=11,
            fontName='Helvetica',
        )
        
        turno_nomes = {0: "MANHÃ", 1: "TARDE", 2: "NOITE"}
        
        # Carregar imagem
        imagem_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images", "apice.png")
        
        if not os.path.exists(imagem_path):
            imagem_path = os.path.join(os.getcwd(), "assets", "images", "apice.png")
        
        def criar_cabecalho_base():
            cabecalho = []
            if os.path.exists(imagem_path):
                try:
                    img = Image(imagem_path, width=1.8*cm, height=1.5*cm)
                    img.hAlign = 'CENTER'
                    cabecalho.append(img)
                    cabecalho.append(Spacer(1, 3))
                except Exception as e:
                    print(f"Erro ao carregar imagem: {e}")
            
            titulo = f"{descricao_concurso}"
            if ano_referencia:
                titulo += f" - {ano_referencia}"
            
            cabecalho.append(Paragraph(titulo, estilo_titulo))
            
            if grupo_concurso:
                cabecalho.append(Paragraph(grupo_concurso, estilo_subtitulo))
            
            cabecalho.append(Paragraph("DISTRIBUIÇÃO DE PROVAS", estilo_subtitulo))
            cabecalho.append(Spacer(1, 8))
            
            return cabecalho
        
        # Construir conteúdo do PDF
        elementos = []
        primeira_pagina = True
        
        for setor in setores:
            endereco_str = setor['endereco']
            if setor['numero']:
                endereco_str += f", {setor['numero']}"
            if setor['complemento']:
                endereco_str += f" - {setor['complemento']}"
            
            turno_text = turno_nomes.get(setor['turno'], "MANHÃ")
            
            if not primeira_pagina:
                elementos.append(PageBreak())
            
            cabecalho = criar_cabecalho_base()
            cabecalho.append(Paragraph(f"SETOR {setor['codigo']} - {setor['descricao']}", estilo_setor_titulo))
            cabecalho.append(Paragraph(f"Endereço: {endereco_str} - {setor['bairro']} - {setor['cidade']}/{setor['uf']}", estilo_info_linha))
            cabecalho.append(Paragraph(f"Turno: {turno_text}", estilo_info_linha))
            cabecalho.append(Spacer(1, 5))
            
            elementos.extend(cabecalho)
            primeira_pagina = False
            
            # Para cada sala do setor (já ordenadas por sala + carteira_inicial)
            for sala in setor['salas']:
                intervalo = f"{int(sala['carteira_inicial']):03d} a {int(sala['carteira_final']):03d}"
                
                # Garantir que o texto da prova não esteja vazio
                texto_prova = sala['nome_curso']
                if not texto_prova or texto_prova == "Curso não definido":
                    texto_prova = "Nenhum candidato alocado"
                
                print(f"Gerando card: Sala={sala['sala']}, Prova={texto_prova}, Carteiras={intervalo}")
                
                # Dados da tabela - SALA e INTERVALO na mesma linha
                dados_tabela = [
                    ['SALA:', f"{sala['sala']}  |  INTERVALO CARTEIRAS: {intervalo}"],
                    ['PROVA:', Paragraph(texto_prova, styles['Normal'])],
                ]
                
                tabela = Table(dados_tabela, colWidths=[2.5*cm, 13.5*cm], repeatRows=0)
                tabela.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#F5F5F5')),
                    ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (0, -1), 9),
                    ('FONTSIZE', (1, 0), (1, -1), 9),
                    ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#CCCCCC')),
                    ('LEFTPADDING', (0, 0), (-1, -1), 8),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                    ('TOPPADDING', (0, 0), (-1, -1), 6),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ]))
                
                elementos.append(tabela)
                elementos.append(Spacer(1, 8))
        
        # Rodapé com data
        elementos.append(Spacer(1, 15))
        elementos.append(Paragraph(f"Documento gerado em: {data_relatorio}", 
                                  ParagraphStyle('Footer', parent=styles['Normal'], fontSize=9, 
                                                textColor=colors.HexColor('#999999'), alignment=1)))
        
        doc.build(elementos)
        print(f"PDF gerado com sucesso: {caminho_arquivo}")
        return True
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False