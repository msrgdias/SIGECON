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


def gerar_pdf_mapa_setor(conn, titulo_concurso, caminho_arquivo, data_relatorio, turno_filtro=None):
    """Gera PDF com o mapa de setores de prova com filtro por turno"""
    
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
                    s.CEP,
                    s.FONE1,
                    s.FONE2,
                    s.DIRETOR,
                    s.QUANT_SALA,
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
                    s.CEP,
                    s.FONE1,
                    s.FONE2,
                    s.DIRETOR,
                    s.QUANT_SALA,
                    s.ID_GRUPO_DISTRIBUICAO as TURNO
                FROM CONCURSO_SETOR s
                ORDER BY s.CODIGO
            """)
        
        setores = cursor.fetchall()
        
        print(f"Encontrados {len(setores)} setores")
        
        # Criar PDF com template personalizado
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            pagesize=A4,
            topMargin=1.5*cm,
            bottomMargin=1.5*cm,
            leftMargin=1.5*cm,
            rightMargin=1.5*cm
        )
        
        styles = getSampleStyleSheet()
        
        # Estilo para texto com quebra de linha automática
        estilo_texto = ParagraphStyle(
            'TextoWrap',
            parent=styles['Normal'],
            fontSize=7,
            leading=9,
            alignment=0,  # LEFT
            wordWrap='CJK'  # Permite quebra de linha em qualquer caractere
        )
        
        # Criar estilos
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
            fontSize=11,
            alignment=1,
            spaceAfter=3,
            textColor=colors.HexColor('#666666'),
        )
        
        estilo_setor_titulo = ParagraphStyle(
            'SetorTitle',
            parent=styles['Heading2'],
            fontSize=13,
            alignment=0,
            spaceAfter=8,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica-Bold',
        )
        
        estilo_info_linha = ParagraphStyle(
            'InfoLinha',
            parent=styles['Normal'],
            fontSize=8,
            alignment=0,
            leading=12,
            fontName='Helvetica',
        )
        
        turno_nomes = {0: "MANHÃ", 1: "TARDE", 2: "NOITE"}
        
        # Carregar imagem
        imagem_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images", "apice.png")
        
        if not os.path.exists(imagem_path):
            imagem_path = os.path.join(os.getcwd(), "assets", "images", "apice.png")
        
        # Função para criar cabeçalho do relatório
        def criar_cabecalho():
            cabecalho = []
            # Adicionar imagem no topo
            if os.path.exists(imagem_path):
                try:
                    img = Image(imagem_path, width=2*cm, height=1.8*cm)
                    img.hAlign = 'CENTER'
                    cabecalho.append(img)
                    cabecalho.append(Spacer(1, 5))
                except Exception as e:
                    print(f"Erro ao carregar imagem: {e}")
            
            # Título
            titulo = f"{descricao_concurso}"
            if ano_referencia:
                titulo += f" - {ano_referencia}"
            
            cabecalho.append(Paragraph(titulo, estilo_titulo))
            
            # Grupo do concurso
            if grupo_concurso:
                cabecalho.append(Paragraph(grupo_concurso, estilo_subtitulo))
            
            cabecalho.append(Paragraph("MAPA DE SETORES DE PROVA", estilo_subtitulo))
            cabecalho.append(Spacer(1, 15))
            
            return cabecalho
        
        # Função para formatar endereço completo
        def formatar_endereco_completo(endereco, numero, complemento, bairro, cidade, uf, cep):
            partes = []
            # Parte do endereço
            endereco_str = endereco if endereco else ""
            if numero:
                endereco_str += f", {numero}"
            if complemento:
                endereco_str += f" - {complemento}"
            if endereco_str:
                partes.append(endereco_str)
            if bairro:
                partes.append(bairro)
            if cidade and uf:
                partes.append(f"{cidade}/{uf}")
            if cep:
                partes.append(f"CEP: {cep}")
            return " | ".join(partes) if partes else "Não informado"
        
        # Construir conteúdo do PDF
        elementos = []
        
        # Para cada setor, criar uma seção
        for idx, setor in enumerate(setores):
            # Adicionar cabeçalho no início do documento ou após quebra de página
            if idx == 0:
                elementos.extend(criar_cabecalho())
            
            id_setor = setor[0]
            codigo = setor[1] or ""
            descricao = setor[2] or ""
            endereco = setor[3] or ""
            numero = setor[4] or ""
            bairro = setor[5] or ""
            complemento = setor[6] or ""
            cidade = setor[7] or ""
            uf = setor[8] or ""
            cep = setor[9] or ""
            fone1 = setor[10] or ""
            fone2 = setor[11] or ""
            diretor = setor[12] or ""
            quant_sala = setor[13] or 0
            turno = setor[14] if setor[14] is not None else 0
            
            turno_text = turno_nomes.get(turno, "MANHÃ")
            
            # Formatar endereço completo
            endereco_completo = formatar_endereco_completo(endereco, numero, complemento, bairro, cidade, uf, cep)
            
            # Formatar informações complementares
            info_complementar = []
            telefones = []
            if fone1:
                telefones.append(fone1)
            if fone2:
                telefones.append(fone2)
            if telefones:
                info_complementar.append(f"Tel: {', '.join(telefones)}")
            if diretor:
                info_complementar.append(f"Diretor: {diretor}")
            info_complementar.append(f"Turno: {turno_text}")
            
            info_complementar_str = " | ".join(info_complementar)
            
            # Buscar salas do setor
            cursor.execute("""
                SELECT 
                    REFERENCIA,
                    DESCRICAO,
                    QUANT_CARTEIRA,
                    RESERVAR,
                    TIPO_RESERVA,
                    LOCALIZACAO
                FROM CONCURSO_SETOR_SALAS 
                WHERE ID_SETOR = ?
                ORDER BY SEQUENCIAL
            """, (id_setor,))
            salas = cursor.fetchall()
            
            # Calcular total de carteiras
            total_carteiras = sum(sala[2] for sala in salas) if salas else 0
            
            # Título do setor
            elementos.append(Paragraph(f"SETOR {codigo} - {descricao}", estilo_setor_titulo))
            elementos.append(Spacer(1, 3))
            
            # Informações do setor em até 3 linhas
            # Linha 1: Endereço completo + CEP
            elementos.append(Paragraph(f"Endereco: {endereco_completo}", estilo_info_linha))
            elementos.append(Spacer(1, 2))
            
            # Linha 2: Telefones, Diretor e Turno
            elementos.append(Paragraph(f"Contato: {info_complementar_str}", estilo_info_linha))
            elementos.append(Spacer(1, 2))
            
            # Linha 3: Quantidade de Salas
            elementos.append(Paragraph(f"Salas: {quant_sala}", estilo_info_linha))
            elementos.append(Spacer(1, 8))
            
            # Tabela de salas
            if salas:
                # Cabeçalho da tabela de salas
                dados_tabela_salas = [
                    ['SALA', 'DESCRIÇÃO', 'CARTEIRAS', 'RESERVAR', 'TIPO RESERVA']
                ]
                
                # Adicionar dados
                for sala in salas:
                    referencia = sala[0] or "-"
                    
                    # DESCRIÇÃO - com quebra de linha e texto reduzido (Paragraph)
                    descricao_sala = sala[1] if sala[1] else "-"
                    descricao_paragraph = Paragraph(descricao_sala, estilo_texto)
                    
                    quant_carteira = str(sala[2]) if sala[2] else "0"
                    reservar = sala[3] or "NÃO"
                    
                    # TIPO RESERVA - com quebra de linha (Paragraph)
                    tipo_reserva = sala[4] if sala[4] else "-"
                    tipo_reserva_paragraph = Paragraph(tipo_reserva, estilo_texto)
                    
                    dados_tabela_salas.append([
                        referencia,
                        descricao_paragraph,
                        quant_carteira,
                        reservar,
                        tipo_reserva_paragraph
                    ])
                
                # Adicionar linha de total
                dados_tabela_salas.append([
                    'TOTAL',
                    '',
                    str(total_carteiras),
                    '',
                    ''
                ])
                
                # Larguras das colunas ajustadas:
                # DESCRIÇÃO: diminuída em 100% (de 8.5cm para 4.25cm)
                # TIPO RESERVA: aumentada em 100% (de 3.5cm para 7.0cm)
                col_widths = [
                    1.2*cm,   # SALA
                    4.25*cm,  # DESCRIÇÃO (diminuída 100% - antes 8.5cm)
                    1.8*cm,   # CARTEIRAS
                    1.8*cm,   # RESERVAR
                    7.0*cm    # TIPO RESERVA (aumentada 100% - antes 3.5cm)
                ]
                
                tabela_salas = Table(dados_tabela_salas, colWidths=col_widths, repeatRows=1)
                
                # Estilizar tabela de salas
                estilo_tabela_salas = TableStyle([
                    # Cabeçalho
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1E2E')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                    ('ALIGN', (4, 0), (4, -1), 'LEFT'),  # TIPO RESERVA alinhado à esquerda
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                    ('TOPPADDING', (0, 0), (-1, 0), 6),
                    
                    # Corpo da tabela
                    ('BACKGROUND', (0, 1), (-1, -2), colors.white),
                    ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#E8E8E8')),
                    ('TEXTCOLOR', (0, -1), (-1, -1), colors.black),
                    ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, -1), (-1, -1), 8),
                    ('TEXTCOLOR', (0, 1), (-1, -2), colors.black),
                    ('FONTNAME', (0, 1), (-1, -2), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -2), 7),
                    ('ALIGN', (2, 1), (2, -1), 'CENTER'),  # CARTEIRAS centralizado
                    ('ALIGN', (3, 1), (3, -1), 'CENTER'),  # RESERVAR centralizado
                    ('GRID', (0, 0), (-1, -2), 0.3, colors.HexColor('#CCCCCC')),
                    ('GRID', (0, -1), (-1, -1), 0.3, colors.HexColor('#CCCCCC')),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#F5F5F5')]),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),  # Alinhamento superior para quebra de linha
                    
                    # Padding
                    ('LEFTPADDING', (0, 0), (-1, -1), 4),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                ])
                
                tabela_salas.setStyle(estilo_tabela_salas)
                elementos.append(tabela_salas)
                elementos.append(Spacer(1, 10))
            else:
                elementos.append(Paragraph("Nenhuma sala cadastrada neste setor.", styles['Normal']))
                elementos.append(Spacer(1, 10))
            
            # Adicionar quebra de página entre setores (exceto no último)
            if idx < len(setores) - 1:
                elementos.append(PageBreak())
                elementos.extend(criar_cabecalho())
        
        # Rodapé com data
        elementos.append(Spacer(1, 15))
        elementos.append(Paragraph(f"Documento gerado em: {data_relatorio}", 
                                  ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#999999'), alignment=1)))
        
        # Gerar PDF
        doc.build(elementos)
        print(f"PDF gerado com sucesso: {caminho_arquivo}")
        return True
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False