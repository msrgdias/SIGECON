from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
import os
from datetime import datetime

class PaginatedDocTemplate(SimpleDocTemplate):
    """Template personalizado SEM numeração de páginas"""
    
    def __init__(self, filename, **kw):
        SimpleDocTemplate.__init__(self, filename, **kw)
        self._filename = filename
    
    def afterFlowable(self, flowable):
        """Não adiciona número da página (mantido em branco)"""
        pass  # Removida a numeração de páginas


def gerar_pdf_lista_parede(conn, titulo_concurso, caminho_arquivo, data_relatorio, turno_filtro=None):
    """Gera PDF com a lista de parede - candidatos por setor e sala"""
    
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
        
        # Buscar setores com filtro por turno
        if turno_filtro is not None:
            cursor.execute("""
                SELECT 
                    s.ID_SETOR,
                    s.CODIGO,
                    s.DESCRICAO,
                    s.ENDERECO,
                    s.NUMERO,
                    s.BAIRRO,
                    s.COMPLEMENTO,
                    s.CIDADE,
                    s.UF,
                    s.ID_GRUPO_DISTRIBUICAO as TURNO
                FROM CONCURSO_SETOR s
                WHERE s.ID_GRUPO_DISTRIBUICAO = ?
                ORDER BY s.CODIGO
            """, (turno_filtro,))
        else:
            cursor.execute("""
                SELECT 
                    s.ID_SETOR,
                    s.CODIGO,
                    s.DESCRICAO,
                    s.ENDERECO,
                    s.NUMERO,
                    s.BAIRRO,
                    s.COMPLEMENTO,
                    s.CIDADE,
                    s.UF,
                    s.ID_GRUPO_DISTRIBUICAO as TURNO
                FROM CONCURSO_SETOR s
                ORDER BY s.CODIGO
            """)
        
        setores = cursor.fetchall()
        
        print(f"Encontrados {len(setores)} setores")
        
        # Criar PDF com template personalizado (sem numeração)
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            pagesize=A4,
            topMargin=1.0*cm,
            bottomMargin=1.0*cm,
            leftMargin=1.0*cm,
            rightMargin=1.0*cm
        )
        
        styles = getSampleStyleSheet()
        
        # Criar estilos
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
        
        estilo_sala_titulo = ParagraphStyle(
            'SalaTitle',
            parent=styles['Heading3'],
            fontSize=12,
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
        
        # Função para mascarar CPF
        def mascarar_cpf(cpf):
            if not cpf or cpf == "Não informado" or str(cpf).strip() == "":
                return "***.***.***-**"
            cpf_limpo = str(cpf).replace(".", "").replace("-", "").replace(" ", "")
            if len(cpf_limpo) == 11:
                return f"{cpf_limpo[:3]}.***.***-{cpf_limpo[-2:]}"
            return "***.***.***-**"
        
        # Carregar imagem
        imagem_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images", "apice.png")
        
        if not os.path.exists(imagem_path):
            imagem_path = os.path.join(os.getcwd(), "assets", "images", "apice.png")
        
        # Função para criar cabeçalho completo do relatório (setor + sala)
        def criar_cabecalho_completo(codigo, descricao, endereco_str, bairro, cidade, uf, turno_text, referencia_sala):
            cabecalho = []
            
            # Logo
            if os.path.exists(imagem_path):
                try:
                    img = Image(imagem_path, width=1.8*cm, height=1.5*cm)
                    img.hAlign = 'CENTER'
                    cabecalho.append(img)
                    cabecalho.append(Spacer(1, 3))
                except Exception as e:
                    print(f"Erro ao carregar imagem: {e}")
            
            # Título do concurso
            titulo = f"{descricao_concurso}"
            if ano_referencia:
                titulo += f" - {ano_referencia}"
            
            cabecalho.append(Paragraph(titulo, estilo_titulo))
            
            if grupo_concurso:
                cabecalho.append(Paragraph(grupo_concurso, estilo_subtitulo))
            
            cabecalho.append(Paragraph("LISTA DE PAREDE", estilo_subtitulo))
            cabecalho.append(Spacer(1, 8))
            
            # Informações do setor
            cabecalho.append(Paragraph(f"SETOR {codigo} - {descricao}", estilo_setor_titulo))
            cabecalho.append(Paragraph(f"Endereço: {endereco_str} - {bairro} - {cidade}/{uf}", estilo_info_linha))
            cabecalho.append(Paragraph(f"Turno: {turno_text}", estilo_info_linha))
            cabecalho.append(Spacer(1, 5))
            
            # Título da sala
            cabecalho.append(Paragraph(f"SALA {referencia_sala}", estilo_sala_titulo))
            cabecalho.append(Spacer(1, 3))
            
            return cabecalho
        
        # Construir conteúdo do PDF
        elementos = []
        
        # Para cada setor
        for idx_setor, setor in enumerate(setores):
            id_setor = setor[0]
            codigo = setor[1] or ""
            descricao = setor[2] or ""
            endereco = setor[3] or ""
            numero = setor[4] or ""
            bairro = setor[5] or ""
            complemento = setor[6] or ""
            cidade = setor[7] or ""
            uf = setor[8] or ""
            turno = setor[9] if setor[9] is not None else 0
            
            turno_text = turno_nomes.get(turno, "MANHÃ")
            
            # Construir endereço
            endereco_str = endereco if endereco else ""
            if numero:
                endereco_str += f", {numero}"
            if complemento:
                endereco_str += f" - {complemento}"
            
            # Buscar salas do setor
            cursor.execute("""
                SELECT 
                    sl.ID_SALA,
                    sl.REFERENCIA,
                    sl.QUANT_CARTEIRA
                FROM CONCURSO_SETOR_SALAS sl
                WHERE sl.ID_SETOR = ?
                ORDER BY sl.SEQUENCIAL
            """, (id_setor,))
            salas = cursor.fetchall()
            
            # Para cada sala
            for idx_sala, sala in enumerate(salas):
                id_sala = sala[0]
                referencia = sala[1] or "-"
                
                # Buscar candidatos da sala
                cursor.execute("""
                    SELECT 
                        cci.NUM_INSC,
                        cci.CARTEIRA,
                        ci.NOME,
                        ci.CPF
                    FROM CANDIDATO_CARTAO_INSC cci
                    INNER JOIN CANDIDATO_INSCRICAO ci ON cci.ID_INSCRICAO = ci.ID_INSC
                    WHERE cci.ID_SALA = ?
                    ORDER BY cci.CARTEIRA
                """, (id_sala,))
                candidatos = cursor.fetchall()
                
                # Adicionar quebra de página antes de cada nova sala (exceto primeira sala)
                if idx_setor > 0 or idx_sala > 0:
                    elementos.append(PageBreak())
                
                # Criar cabeçalho completo
                cabecalho = criar_cabecalho_completo(
                    codigo, descricao, endereco_str, bairro, cidade, uf, turno_text, referencia
                )
                
                # Adicionar cabeçalho
                elementos.extend(cabecalho)
                
                if candidatos:
                    # Preparar dados da tabela
                    dados_tabela = [
                        ['Nº', 'INSCRIÇÃO', 'NOME DO CANDIDATO', 'CPF']
                    ]
                    
                    # Adicionar TODOS os candidatos da sala de uma vez
                    for candidato in candidatos:
                        num_insc = candidato[0] or "-"
                        carteira = candidato[1] or "-"
                        nome = candidato[2] or "Não informado"
                        cpf = mascarar_cpf(candidato[3])
                        
                        dados_tabela.append([
                            carteira,
                            num_insc,
                            nome,
                            cpf
                        ])
                    
                    # Ajustar larguras das colunas
                    col_widths = [1.0*cm, 3.2*cm, 10.0*cm, 2.8*cm]
                    
                    # Criar tabela com TODOS os candidatos
                    tabela = Table(dados_tabela, colWidths=col_widths, repeatRows=1)
                    
                    # Estilizar tabela
                    estilo_tabela = TableStyle([
                        # Cabeçalho
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1E2E')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 11),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                        ('TOPPADDING', (0, 0), (-1, 0), 6),
                        
                        # Dados
                        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                        ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                        ('FONTSIZE', (0, 1), (-1, -1), 10),
                        
                        # Alinhamentos
                        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
                        ('ALIGN', (2, 0), (2, -1), 'CENTER'),
                        ('ALIGN', (3, 0), (3, -1), 'CENTER'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        
                        # Bordas
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#999999')),
                        
                        # Cores zebradas
                        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
                        
                        # Paddings
                        ('LEFTPADDING', (0, 0), (-1, -1), 5),
                        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                        ('TOPPADDING', (0, 1), (-1, -1), 5),
                        ('BOTTOMPADDING', (0, 1), (-1, -1), 5),
                    ])
                    
                    tabela.setStyle(estilo_tabela)
                    elementos.append(tabela)
                else:
                    # Sala sem candidatos
                    elementos.append(Paragraph("Nenhum candidato alocado nesta sala.", 
                                              ParagraphStyle('NoData', parent=styles['Normal'], fontSize=11, 
                                                           textColor=colors.HexColor('#999999'), alignment=1)))
        
        # Rodapé com data
        elementos.append(Spacer(1, 15))
        elementos.append(Paragraph(f"Documento gerado em: {data_relatorio}", 
                                  ParagraphStyle('Footer', parent=styles['Normal'], fontSize=9, 
                                                textColor=colors.HexColor('#999999'), alignment=1)))
        
        # Gerar PDF
        doc.build(elementos)
        print(f"PDF gerado com sucesso: {caminho_arquivo}")
        return True
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False