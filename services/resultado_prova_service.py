# services/resultado_prova_service.py
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
import os
import re


class PaginatedDocTemplate(SimpleDocTemplate):
    def __init__(self, filename, **kw):
        SimpleDocTemplate.__init__(self, filename, **kw)

    def afterFlowable(self, flowable):
        self.canv.saveState()
        self.canv.setFont('Helvetica', 8)
        self.canv.drawRightString(
            self.width + self.leftMargin - 10,
            self.bottomMargin - 10,
            f"Página {self.canv.getPageNumber()}"
        )
        self.canv.restoreState()


def formatar_cpf(cpf):
    """Formata o CPF para o padrão XXX.***.***-XX"""
    if not cpf or cpf == "Não informado" or str(cpf).strip() == "":
        return "***.***.***-**"
    cpf_limpo = str(cpf).replace(".", "").replace("-", "").replace(" ", "")
    if len(cpf_limpo) == 11:
        return f"{cpf_limpo[:3]}.***.***-{cpf_limpo[-2:]}"
    return "***.***.***-**"


def obter_texto_relacao(tipo_relacao):
    """Converte o código do tipo de relação para o texto formatado"""
    mapa = {
        "PRELIMINAR": "PRELIMINAR",
        "OFICIAL": "OFICIAL",
        "PRELIMINAR_RETIFICADO": "PRELIMINAR RETIFICADO",
        "OFICIAL_RETIFICADO": "OFICIAL RETIFICADO"
    }
    return mapa.get(tipo_relacao, tipo_relacao)


def extrair_id_concurso(titulo_concurso):
    """Extrai o ID do concurso do título"""
    if not titulo_concurso:
        return None
    
    match = re.match(r'^(\d+)\s*[-–]\s*', str(titulo_concurso))
    if match:
        return match.group(1)
    
    if str(titulo_concurso).isdigit():
        return titulo_concurso
    
    return None


def extrair_nome_concurso(titulo_concurso):
    """Extrai o nome do concurso do título"""
    if not titulo_concurso:
        return "Concurso"
    
    match = re.match(r'^\d+\s*[-–]\s*(.+)$', str(titulo_concurso))
    if match:
        return match.group(1)
    
    return str(titulo_concurso)


def gerar_pdf_resultado_prova(conn, titulo_concurso, caminho_arquivo, data_relatorio, tipo_relacao):
    """Gera PDF com o resultado da prova objetiva - separado por cargo e PCD"""
    try:
        cursor = conn.cursor()
        
        # Extrair ID e nome do concurso
        id_concurso = extrair_id_concurso(titulo_concurso)
        nome_concurso = extrair_nome_concurso(titulo_concurso)
        
        if not id_concurso:
            print(f"❌ ERRO: Não foi possível extrair o ID do concurso do título: '{titulo_concurso}'")
            return False
        
        try:
            id_concurso_int = int(id_concurso)
        except ValueError:
            print(f"❌ ERRO: ID do concurso não é um número válido: '{id_concurso}'")
            return False
        
        texto_relacao = obter_texto_relacao(tipo_relacao)
        
        print(f"\n{'='*50}")
        print(f"🔍 GERANDO RELATÓRIO")
        print(f"   Título original: {titulo_concurso}")
        print(f"   ID do concurso: {id_concurso_int}")
        print(f"   Nome do concurso: {nome_concurso}")
        print(f"   Tipo: {texto_relacao}")
        print(f"{'='*50}")
        
        # Verificar se existem candidatos na LISTAGEM_CANDIDATOS
        query_count = "SELECT COUNT(*) FROM LISTAGEM_CANDIDATOS WHERE ID_CONCURSO = ?"
        cursor.execute(query_count, (id_concurso_int,))
        resultado_count = cursor.fetchone()
        total_listagem = resultado_count[0] if resultado_count else 0
        print(f"📊 Total de registros na LISTAGEM_CANDIDATOS: {total_listagem}")
        
        if total_listagem == 0:
            print("❌ Nenhum registro encontrado na LISTAGEM_CANDIDATOS!")
            return False
        
        # Buscar dados completos - usando SITUACAO
        query_dados = """
            SELECT 
                lc.SEQUENCIAL,
                ci.NOME,
                ci.CPF,
                lc.SITUACAO,
                lc.NOTAOBJETIVA,
                c.CURSO as NOME_CARGO,
                lc.OBS
            FROM LISTAGEM_CANDIDATOS lc
            INNER JOIN CANDIDATO_INSCRICAO ci ON lc.ID_INSC = ci.ID_INSC
            INNER JOIN CURSOS c ON lc.ID_CURSO = c.ID_CURSO
            WHERE lc.ID_CONCURSO = ? AND lc.NOTAOBJETIVA > 0
            ORDER BY c.CURSO, lc.NOTAOBJETIVA DESC, lc.SEQUENCIAL
        """
        
        cursor.execute(query_dados, (id_concurso_int,))
        resultados = cursor.fetchall()
        
        print(f"📊 Total de candidatos encontrados: {len(resultados)}")
        
        if not resultados:
            print("❌ Nenhum candidato encontrado!")
            return False
        
        # Mostrar primeiros registros
        print("\n📋 Primeiros registros:")
        for i, row in enumerate(resultados[:5]):
            nome = row[1][:40] if row[1] else "N/A"
            situacao = row[3] if len(row) > 3 and row[3] else "N/A"
            cargo = row[5] if len(row) > 5 and row[5] else "N/A"
            nota = row[4] if len(row) > 4 and row[4] is not None else "N/A"
            print(f"   {i+1}. {nome} - Situação: {situacao} - {cargo} - Nota: {nota}")
        
        # Separar candidatos PCD e não PCD
        candidatos_pcd = []
        candidatos_comuns = []
        
        for row in resultados:
            obs = row[6] if len(row) > 6 and row[6] else ""
            is_pcd = obs == "PCD"
            
            if is_pcd:
                candidatos_pcd.append(row)
            else:
                candidatos_comuns.append(row)
        
        print(f"\n👥 Candidatos comuns: {len(candidatos_comuns)}")
        print(f"♿ Candidatos PCD: {len(candidatos_pcd)}")
        
        # Agrupar por cargo
        cargos = {}
        for row in candidatos_comuns:
            cargo = row[5] if len(row) > 5 and row[5] else "Sem Cargo"
            if cargo not in cargos:
                cargos[cargo] = []
            cargos[cargo].append(row)
        
        cargos_pcd = {}
        for row in candidatos_pcd:
            cargo = row[5] if len(row) > 5 and row[5] else "Sem Cargo"
            if cargo not in cargos_pcd:
                cargos_pcd[cargo] = []
            cargos_pcd[cargo].append(row)
        
        print(f"\n📁 Cargos comuns: {len(cargos)}")
        print(f"📁 Cargos PCD: {len(cargos_pcd)}")
        
        # Calcular estatísticas baseadas na SITUACAO
        total_aprovados = 0
        total_classificados = 0
        total_eliminados = 0
        
        for row in resultados:
            situacao = row[3] if len(row) > 3 and row[3] else ""
            situacao_str = str(situacao).upper() if situacao else ""
            
            if "APROVADO" in situacao_str:
                total_aprovados += 1
            elif "CLASSIFICADO" in situacao_str:
                total_classificados += 1
            elif "ELIMINADO" in situacao_str:
                total_eliminados += 1
        
        print(f"\n📊 Estatísticas: Aprovados={total_aprovados}, Classificados={total_classificados}, Eliminados={total_eliminados}")
        
        if not cargos and not cargos_pcd:
            print("❌ Nenhum cargo com candidatos encontrado!")
            return False
        
        # Criar PDF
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
        
        estilo_cargo_titulo = ParagraphStyle(
            'CargoTitle',
            parent=styles['Heading2'],
            fontSize=14,
            alignment=1,
            spaceAfter=10,
            textColor=colors.HexColor('#0F3460'),
            fontName='Helvetica-Bold',
        )
        
        estilo_cargo_pcd_titulo = ParagraphStyle(
            'CargoPCDTitle',
            parent=styles['Heading2'],
            fontSize=14,
            alignment=1,
            spaceAfter=10,
            textColor=colors.HexColor('#800080'),
            fontName='Helvetica-Bold',
        )
        
        estilo_cabecalho = ParagraphStyle(
            'Cabecalho',
            parent=styles['Normal'],
            fontSize=9,
            alignment=1,
            textColor=colors.HexColor('#FFFFFF'),
            fontName='Helvetica-Bold',
        )
        
        estilo_celula = ParagraphStyle(
            'Celula',
            parent=styles['Normal'],
            fontSize=8,
            alignment=1,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica',
        )
        
        estilo_celula_esquerda = ParagraphStyle(
            'CelulaEsquerda',
            parent=styles['Normal'],
            fontSize=8,
            alignment=0,
            textColor=colors.HexColor('#1E1E2E'),
            fontName='Helvetica',
        )
        
        estilo_rodape = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            alignment=1,
            textColor=colors.HexColor('#999999'),
        )
        
        # Carregar imagem
        imagem_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images", "apice.png")
        if not os.path.exists(imagem_path):
            imagem_path = os.path.join(os.getcwd(), "assets", "images", "apice.png")
        
        def criar_cabecalho_completo():
            elementos = []
            if os.path.exists(imagem_path):
                try:
                    img = Image(imagem_path, width=1.8*cm, height=1.5*cm)
                    img.hAlign = 'CENTER'
                    elementos.append(img)
                    elementos.append(Spacer(1, 3))
                except:
                    pass
            elementos.append(Paragraph(nome_concurso, estilo_titulo))
            elementos.append(Paragraph(f"RESULTADO DA PROVA OBJETIVA - {texto_relacao}", estilo_subtitulo))
            elementos.append(Spacer(1, 15))
            return elementos
        
        def criar_tabela_cargo(cargo, candidatos, estilo_cargo):
            elementos = []
            elementos.append(Paragraph(cargo, estilo_cargo))
            elementos.append(Spacer(1, 5))
            
            # Cabeçalho da tabela - usando SITUAÇÃO
            dados = [[
                Paragraph("Nº", estilo_cabecalho),
                Paragraph("NOME", estilo_cabecalho),
                Paragraph("CPF", estilo_cabecalho),
                Paragraph("SITUAÇÃO", estilo_cabecalho),
                Paragraph("NOTA", estilo_cabecalho),
                Paragraph("CARGO", estilo_cabecalho),
            ]]
            
            for i, row in enumerate(candidatos, 1):
                sequencial = row[0] or i
                nome = row[1] or "-"
                cpf = row[2] or "-"
                situacao = row[3] if len(row) > 3 else ""
                nota = row[4] if len(row) > 4 and row[4] is not None else 0
                cargo_nome = row[5] if len(row) > 5 else "-"
                
                cpf_formatado = formatar_cpf(cpf)
                try:
                    nota_float = float(nota) if nota else 0
                    nota_formatada = f"{nota_float:.2f}".replace('.', ',')
                except:
                    nota_formatada = str(nota) if nota else "0,00"
                
                # Definir cor baseada na SITUAÇÃO
                situacao_str = str(situacao).upper() if situacao else ""
                if "APROVADO" in situacao_str:
                    situacao_texto = "APROVADO"
                    cor_situacao = colors.HexColor('#00CC00')
                elif "CLASSIFICADO" in situacao_str:
                    situacao_texto = "CLASSIFICADO"
                    cor_situacao = colors.HexColor('#0066CC')
                elif "ELIMINADO" in situacao_str:
                    situacao_texto = "ELIMINADO"
                    cor_situacao = colors.HexColor('#FF0000')
                else:
                    situacao_texto = situacao_str[:15] if situacao_str else "CLASSIFICADO"
                    cor_situacao = colors.HexColor('#0066CC')
                
                estilo_situacao = ParagraphStyle('SituacaoStyle', parent=styles['Normal'], fontSize=8, alignment=1, textColor=cor_situacao, fontName='Helvetica-Bold')
                
                dados.append([
                    Paragraph(str(sequencial), estilo_celula),
                    Paragraph(nome[:60], estilo_celula_esquerda),
                    Paragraph(cpf_formatado, estilo_celula),
                    Paragraph(situacao_texto, estilo_situacao),
                    Paragraph(nota_formatada, estilo_celula),
                    Paragraph(cargo_nome[:40], estilo_celula),
                ])
            
            col_widths = [1.0*cm, 9.5*cm, 2.5*cm, 3.8*cm, 1.8*cm, 9.5*cm]
            tabela = Table(dados, colWidths=col_widths, repeatRows=1)
            
            tabela.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E1E2E')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                ('ALIGN', (5, 0), (5, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('TOPPADDING', (0, 0), (-1, 0), 6),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 1), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
            ]))
            
            elementos.append(tabela)
            elementos.append(Spacer(1, 10))
            return elementos
        
        # Montar PDF
        elementos = []
        primeiro = True
        
        for cargo, candidatos in sorted(cargos.items()):
            if not primeiro:
                elementos.append(PageBreak())
                elementos.extend(criar_cabecalho_completo())
            else:
                elementos.extend(criar_cabecalho_completo())
                primeiro = False
            elementos.extend(criar_tabela_cargo(cargo, candidatos, estilo_cargo_titulo))
        
        if cargos_pcd:
            elementos.append(PageBreak())
            elementos.extend(criar_cabecalho_completo())
            elementos.append(Paragraph("CANDIDATOS PCD (PESSOAS COM DEFICIÊNCIA)", estilo_cargo_pcd_titulo))
            elementos.append(Spacer(1, 10))
            primeiro_pcd = True
            for cargo, candidatos in sorted(cargos_pcd.items()):
                if not primeiro_pcd:
                    elementos.append(PageBreak())
                    elementos.extend(criar_cabecalho_completo())
                    elementos.append(Paragraph("CANDIDATOS PCD (PESSOAS COM DEFICIÊNCIA)", estilo_cargo_pcd_titulo))
                    elementos.append(Spacer(1, 10))
                primeiro_pcd = False
                elementos.extend(criar_tabela_cargo(cargo, candidatos, estilo_cargo_pcd_titulo))
        
        # Resumo
        elementos.append(Spacer(1, 15))
        total_geral = len(candidatos_comuns)
        total_pcd = len(candidatos_pcd)
        resumo = f"📊 RESULTADO FINAL:\n"
        resumo += f"   ✅ APROVADOS: {total_aprovados}\n"
        resumo += f"   📋 CLASSIFICADOS: {total_classificados}\n"
        resumo += f"   ❌ ELIMINADOS: {total_eliminados}\n"
        resumo += f"   📁 TOTAL DE CANDIDATOS: {total_geral}\n"
        resumo += f"   🏢 TOTAL DE CARGOS: {len(cargos)}"
        if total_pcd > 0:
            resumo += f"\n   ♿ CANDIDATOS PCD: {total_pcd}"
        
        elementos.append(Paragraph(resumo, estilo_rodape))
        elementos.append(Spacer(1, 10))
        elementos.append(Paragraph(f"Documento gerado em: {data_relatorio}", estilo_rodape))
        
        doc.build(elementos)
        
        print(f"\n✅ PDF GERADO COM SUCESSO: {caminho_arquivo}")
        print(f"{'='*50}\n")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False