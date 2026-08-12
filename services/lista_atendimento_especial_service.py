# services/lista_atendimento_especial_service.py
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
import os
import re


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


def converter_para_int(valor):
    """Converte valor para inteiro com segurança"""
    try:
        return int(str(valor).strip())
    except (ValueError, TypeError):
        return 999


def gerar_pdf_lista_atendimento_especial(conn, titulo_concurso_recebido, caminho_arquivo, data_relatorio):
    """
    Gera PDF com a lista de candidatos com atendimento especial DEFERIDOS,
    separados por setor, em formato paisagem.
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
        
        print(f"📌 ID Concurso: {id_concurso}")
        print(f"📌 Nome Concurso: {nome_concurso}")
        
        # =========================================================
        # CONSULTA - APENAS CANDIDATOS DEFERIDOS (STATUS = 'SIM')
        # =========================================================
        query = """
            SELECT 
                ci.ID_INSC,
                ci.NOME,
                ci.CPF,
                ci.NESSECIDADE,
                c.CURSO,
                ae.STATUS,
                ae.DEFICIENCIA,
                ci.ID_CURSO,
                cci.SETOR,
                cs.CODIGO as CODIGO_SETOR,
                cs.DESCRICAO as DESCRICAO_SETOR,
                cs.ENDERECO,
                cs.NUMERO,
                cs.BAIRRO,
                cs.COMPLEMENTO,
                cs.CIDADE,
                cs.UF,
                cci.SALA,
                cci.CARTEIRA,
                ae.DEFICIENCIA as TIPO_ATENDIMENTO
            FROM (
                SELECT ID_INSC, ID_CURSO FROM CANDIDATO_INSCRICAO 
                WHERE NESSECIDADE IS NOT NULL 
                  AND NESSECIDADE != '' 
                  AND NESSECIDADE != 'NÃO'
                  AND NESSECIDADE != 'NAO'
                
                UNION
                
                SELECT ID_INSC, ID_CURSO FROM ATENDIMENTO_ESPECIAL 
                WHERE ID_CONCURSO = ?
            ) AS candidatos_unicos
            INNER JOIN CANDIDATO_INSCRICAO ci ON ci.ID_INSC = candidatos_unicos.ID_INSC
            LEFT JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
            LEFT JOIN ATENDIMENTO_ESPECIAL ae ON ae.ID_INSC = ci.ID_INSC AND ae.ID_CONCURSO = ?
            LEFT JOIN CANDIDATO_CARTAO_INSC cci ON cci.ID_INSCRICAO = ci.ID_INSC AND cci.ID_CONCURSO = ?
            LEFT JOIN CONCURSO_SETOR cs ON cs.ID_SETOR = cci.ID_SETOR
            WHERE c.ID_CONCURSO = ?
            AND ae.STATUS = 'SIM'
            ORDER BY cs.CODIGO, cci.SALA, ci.NOME
        """
        
        cursor.execute(query, (id_concurso, id_concurso, id_concurso, id_concurso))
        resultados = cursor.fetchall()
        
        print(f"📊 Total de candidatos DEFERIDOS: {len(resultados)}")
        
        if not resultados:
            print("❌ Nenhum candidato DEFERIDO encontrado!")
            return False
        
        # Agrupar por setor
        setores = {}
        for row in resultados:
            codigo_setor = row[9]  # CODIGO_SETOR
            if not codigo_setor:
                continue
                
            if codigo_setor not in setores:
                setores[codigo_setor] = {
                    'codigo': codigo_setor,
                    'descricao': row[10] or "Setor sem descrição",
                    'endereco': row[11] or "",
                    'numero': row[12] or "",
                    'bairro': row[13] or "",
                    'complemento': row[14] or "",
                    'cidade': row[15] or "",
                    'uf': row[16] or "",
                    'candidatos': []
                }
            
            setores[codigo_setor]['candidatos'].append({
                'id_insc': row[0],
                'nome': row[1] or "-",
                'cpf': row[2] or "-",
                'necessidade': row[3] or "Adicionado manualmente",
                'curso': row[4] or "-",
                'status': row[5] or "DEFERIDO",
                'deficiencia': row[6] if row[6] else "",
                'sala': row[17] or "-",
                'carteira': row[18] or "-",
                'tipo_atendimento': row[19] if len(row) > 19 and row[19] else ""
            })
        
        # =========================================================
        # ORDENAÇÃO: SALA (CRESCENTE) -> CARTEIRA (CRESCENTE) -> NOME
        # =========================================================
        for setor in setores.values():
            setor['candidatos'].sort(key=lambda x: (
                converter_para_int(x['sala']),
                converter_para_int(x['carteira']),
                x['nome']
            ))
        
        print(f"📁 Setores encontrados: {len(setores)}")
        
        if not setores:
            print("❌ Nenhum candidato DEFERIDO alocado em setor!")
            return False
        
        # Criar PDF em formato PAISAGEM
        doc = SimpleDocTemplate(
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
        
        estilo_setor_titulo = ParagraphStyle(
            'SetorTitle',
            parent=styles['Heading2'],
            fontSize=13,
            alignment=0,
            spaceAfter=4,
            textColor=colors.HexColor('#0F3460'),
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
        
        estilo_cabecalho = ParagraphStyle(
            'Cabecalho',
            parent=styles['Normal'],
            fontSize=8,
            alignment=1,
            textColor=colors.HexColor('#FFFFFF'),
            fontName='Helvetica-Bold',
        )
        
        estilo_celula = ParagraphStyle(
            'Celula',
            parent=styles['Normal'],
            fontSize=7,
            alignment=1,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica',
            leading=9,
        )
        
        estilo_celula_esquerda = ParagraphStyle(
            'CelulaEsquerda',
            parent=styles['Normal'],
            fontSize=7,
            alignment=0,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica',
            leading=9,
        )
        
        estilo_rodape = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            alignment=1,
            textColor=colors.HexColor('#999999'),
        )
        
        estilo_atendimento = ParagraphStyle(
            'AtendimentoStyle',
            parent=styles['Normal'],
            fontSize=7,
            alignment=1,
            textColor=colors.HexColor('#800080'),
            fontName='Helvetica-Bold',
            leading=9,
        )
        
        # Carregar imagem
        imagem_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images", "apice.png")
        if not os.path.exists(imagem_path):
            imagem_path = os.path.join(os.getcwd(), "assets", "images", "apice.png")
        
        def criar_cabecalho_completo():
            elementos_cabecalho = []
            
            if os.path.exists(imagem_path):
                try:
                    img = Image(imagem_path, width=1.8*cm, height=1.5*cm)
                    img.hAlign = 'CENTER'
                    elementos_cabecalho.append(img)
                    elementos_cabecalho.append(Spacer(1, 3))
                except:
                    pass
            
            elementos_cabecalho.append(Paragraph(nome_concurso, estilo_titulo))
            elementos_cabecalho.append(Paragraph("LISTA DE ATENDIMENTO ESPECIAL - DEFERIDOS", estilo_subtitulo))
            elementos_cabecalho.append(Spacer(1, 15))
            
            return elementos_cabecalho
        
        def criar_paragraph_com_quebra(texto, estilo, max_len=40):
            """Cria um Paragraph com quebra de linha automática"""
            if not texto:
                return Paragraph("-", estilo)
            texto_str = str(texto)
            if len(texto_str) > max_len:
                palavras = texto_str.split()
                linhas = []
                linha_atual = ""
                for palavra in palavras:
                    if len(linha_atual) + len(palavra) + 1 <= max_len:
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
        
        def criar_tabela_setor(setor_info):
            elementos_setor = []
            
            endereco_str = setor_info['endereco']
            if setor_info['numero']:
                endereco_str += f", {setor_info['numero']}"
            if setor_info['complemento']:
                endereco_str += f" - {setor_info['complemento']}"
            
            elementos_setor.append(Paragraph(
                f"SETOR {setor_info['codigo']} - {setor_info['descricao']}",
                estilo_setor_titulo
            ))
            elementos_setor.append(Paragraph(
                f"Endereço: {endereco_str} - {setor_info['bairro']} - {setor_info['cidade']}/{setor_info['uf']}",
                estilo_info_linha
            ))
            elementos_setor.append(Paragraph(
                f"Total de candidatos DEFERIDOS: {len(setor_info['candidatos'])}",
                estilo_info_linha
            ))
            elementos_setor.append(Spacer(1, 8))
            
            # Cabeçalho da tabela
            dados_tabela = [
                [
                    Paragraph("Nº", estilo_cabecalho),
                    Paragraph("NOME DO CANDIDATO", estilo_cabecalho),
                    Paragraph("CPF", estilo_cabecalho),
                    Paragraph("ATENDIMENTO", estilo_cabecalho),
                    Paragraph("NECESSIDADE", estilo_cabecalho),
                    Paragraph("SALA", estilo_cabecalho),
                    Paragraph("CARTEIRA", estilo_cabecalho),
                    Paragraph("CARGO", estilo_cabecalho),
                ]
            ]
            
            for idx, candidato in enumerate(setor_info['candidatos'], 1):
                cpf_formatado = formatar_cpf(candidato['cpf'])
                
                # Tipo de atendimento com quebra de linha
                tipo_atendimento = candidato['tipo_atendimento'] or candidato['deficiencia'] or "Atendimento Especial"
                atendimento_para = criar_paragraph_com_quebra(tipo_atendimento, estilo_atendimento, 25)
                
                # Necessidade com quebra de linha
                necessidade = candidato['necessidade']
                necessidade_para = criar_paragraph_com_quebra(necessidade, estilo_celula_esquerda, 35)
                
                # Nome com quebra de linha
                nome_para = criar_paragraph_com_quebra(candidato['nome'], estilo_celula_esquerda, 25)
                
                dados_tabela.append([
                    Paragraph(str(idx), estilo_celula),
                    nome_para,
                    Paragraph(cpf_formatado, estilo_celula),
                    atendimento_para,
                    necessidade_para,
                    Paragraph(str(candidato['sala']), estilo_celula),
                    Paragraph(str(candidato['carteira']), estilo_celula),
                    criar_paragraph_com_quebra(candidato['curso'], estilo_celula_esquerda, 20),
                ])
            
            # Larguras das colunas para paisagem
            col_widths = [1*cm, 6*cm, 2.2*cm, 5*cm, 4.5*cm, 1.2*cm, 2*cm, 5*cm]
            tabela = Table(dados_tabela, colWidths=col_widths, repeatRows=1)
            
            estilo_tabela = TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1E2E')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                ('ALIGN', (4, 0), (4, -1), 'LEFT'),
                ('ALIGN', (7, 0), (7, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
                ('TOPPADDING', (0, 0), (-1, 0), 5),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 1), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
            ])
            
            tabela.setStyle(estilo_tabela)
            elementos_setor.append(tabela)
            elementos_setor.append(Spacer(1, 15))
            
            return elementos_setor
        
        # Construir PDF
        elementos = []
        elementos.extend(criar_cabecalho_completo())
        
        # Adicionar cada setor com quebra de página
        primeiro = True
        for codigo in sorted(setores.keys()):
            if not primeiro:
                elementos.append(PageBreak())
                elementos.extend(criar_cabecalho_completo())
            primeiro = False
            
            setor_info = setores[codigo]
            elementos.extend(criar_tabela_setor(setor_info))
        
        # Rodapé com data
        elementos.append(Spacer(1, 15))
        elementos.append(Paragraph(
            f"Documento gerado em: {data_relatorio}",
            estilo_rodape
        ))
        
        doc.build(elementos)
        print(f"✅ PDF gerado com sucesso: {caminho_arquivo}")
        return True
        
    except Exception as e:
        print(f"❌ Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False