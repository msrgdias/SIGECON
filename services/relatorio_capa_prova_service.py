from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.graphics.shapes import Circle, Drawing, String
import os
from datetime import datetime


class CapaProvaTemplate(SimpleDocTemplate):
    """Template personalizado sem marca d'água e sem paginação"""
    
    def __init__(self, filename, **kw):
        SimpleDocTemplate.__init__(self, filename, **kw)
    
    def beforePage(self):
        pass
    
    def afterFlowable(self, flowable):
        pass


def gerar_pdf_capa_prova(conn, titulo_concurso, caminho_arquivo, data_relatorio, id_setor=None, config=None):
    """Gera PDF com a capa de prova para cada candidato"""
    
    try:
        cursor = conn.cursor()
        
        # Configurações padrão
        if config is None:
            config = {
                'numero_questoes': 50,
                'texto_numero_questoes': 'cinquenta',
                'tempo_total': '3 (três) horas',
                'tempo_saida': '2 (duas) horas',
                'tempo_levar_caderno': '2 (duas) horas'
            }
        
        # Buscar informações do concurso
        cursor.execute("""
            SELECT FIRST 1 DESCRICAO, GRUPO, ANO_REFERENCIA, TIPO
            FROM CONCURSO 
        """)
        concurso = cursor.fetchone()
        
        if concurso:
            descricao_concurso = str(concurso[0]) if concurso[0] else "Não informado"
            grupo_concurso = str(concurso[1]) if concurso[1] else ""
            ano_referencia = str(concurso[2]) if concurso[2] else ""
            tipo_concurso = str(concurso[3]) if concurso[3] else ""
        else:
            descricao_concurso = "Não informado"
            grupo_concurso = ""
            ano_referencia = ""
            tipo_concurso = ""
        
        # Extrair ID do concurso do título
        id_concurso = titulo_concurso.split(' - ')[0] if ' - ' in titulo_concurso else None
        
        if id_concurso is None:
            cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
            id_concurso = cursor.fetchone()[0]
        
        # Buscar candidatos
        if id_setor:
            cursor.execute("""
                SELECT 
                    ci.NOME,
                    ci.CPF,
                    ci.ID_INSC,
                    c.CURSO,
                    cs.CODIGO,
                    cs.DESCRICAO,
                    cci.SALA,
                    cci.CARTEIRA,
                    cci.NUM_INSC
                FROM CANDIDATO_CARTAO_INSC cci
                INNER JOIN CANDIDATO_INSCRICAO ci ON cci.ID_INSCRICAO = ci.ID_INSC
                INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
                INNER JOIN CONCURSO_SETOR cs ON cci.ID_SETOR = cs.ID_SETOR
                WHERE cci.ID_CONCURSO = ? AND cs.ID_SETOR = ?
                ORDER BY cs.CODIGO, cci.SALA, cci.CARTEIRA
            """, (id_concurso, id_setor))
        else:
            cursor.execute("""
                SELECT 
                    ci.NOME,
                    ci.CPF,
                    ci.ID_INSC,
                    c.CURSO,
                    cs.CODIGO,
                    cs.DESCRICAO,
                    cci.SALA,
                    cci.CARTEIRA,
                    cci.NUM_INSC
                FROM CANDIDATO_CARTAO_INSC cci
                INNER JOIN CANDIDATO_INSCRICAO ci ON cci.ID_INSCRICAO = ci.ID_INSC
                INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
                INNER JOIN CONCURSO_SETOR cs ON cci.ID_SETOR = cs.ID_SETOR
                WHERE cci.ID_CONCURSO = ?
                ORDER BY cs.CODIGO, cci.SALA, cci.CARTEIRA
            """, (id_concurso,))
        
        candidatos = cursor.fetchall()
        
        print(f"Encontrados {len(candidatos)} candidatos")
        
        if not candidatos:
            return False
        
        # Caminho da imagem para o cabeçalho
        imagem_header_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "images", "apice.png")
        if not os.path.exists(imagem_header_path):
            imagem_header_path = os.path.join(os.getcwd(), "assets", "images", "apice.png")
        
        # Criar PDF
        doc = CapaProvaTemplate(
            caminho_arquivo,
            pagesize=A4,
            topMargin=2*cm,
            bottomMargin=2*cm,
            leftMargin=2*cm,
            rightMargin=2*cm
        )
        
        styles = getSampleStyleSheet()
        
        # =========================================================
        # ESTILOS
        # =========================================================
        
        estilo_titulo_concurso = ParagraphStyle(
            'TituloConcurso',
            parent=styles['Heading1'],
            fontSize=14,
            alignment=TA_CENTER,
            spaceAfter=3,
            textColor=colors.black,
            fontName='Helvetica-Bold',
        )
        
        estilo_subtitulo = ParagraphStyle(
            'Subtitulo',
            parent=styles['Normal'],
            fontSize=10,
            alignment=TA_CENTER,
            spaceAfter=3,
            textColor=colors.HexColor('#666666'),
            fontName='Helvetica',
        )
        
        estilo_tipo_concurso = ParagraphStyle(
            'TipoConcurso',
            parent=styles['Normal'],
            fontSize=10,
            alignment=TA_CENTER,
            spaceAfter=10,
            textColor=colors.HexColor('#666666'),
            fontName='Helvetica',
        )
        
        estilo_caderno_questoes = ParagraphStyle(
            'CadernoQuestoes',
            parent=styles['Heading1'],
            fontSize=20,
            alignment=TA_CENTER,
            spaceAfter=10,
            spaceBefore=5,
            textColor=colors.black,
            fontName='Helvetica-Bold',
        )
        
        estilo_secao = ParagraphStyle(
            'Secao',
            parent=styles['Normal'],
            fontSize=11,
            alignment=TA_LEFT,
            spaceAfter=4,
            spaceBefore=6,
            textColor=colors.black,
            fontName='Helvetica-Bold',
        )
        
        estilo_texto_normal = ParagraphStyle(
            'TextoNormal',
            parent=styles['Normal'],
            fontSize=9,
            alignment=TA_LEFT,
            leading=11,
            textColor=colors.black,
            fontName='Helvetica',
        )
        
        estilo_destaque = ParagraphStyle(
            'Destaque',
            parent=styles['Normal'],
            fontSize=9,
            alignment=TA_LEFT,
            leading=11,
            textColor=colors.HexColor('#D32F2F'),
            fontName='Helvetica-Bold',
        )
        
        estilo_label_candidato = ParagraphStyle(
            'LabelCandidato',
            parent=styles['Normal'],
            fontSize=12,
            alignment=TA_LEFT,
            spaceAfter=2,
            textColor=colors.black,
            fontName='Helvetica-Bold',
        )
        
        estilo_nome_candidato = ParagraphStyle(
            'NomeCandidato',
            parent=styles['Normal'],
            fontSize=12,
            alignment=TA_LEFT,
            leading=14,
            spaceAfter=5,
            textColor=colors.black,
            fontName='Helvetica',
        )
        
        estilo_label = ParagraphStyle(
            'Label',
            parent=styles['Normal'],
            fontSize=9,
            alignment=TA_LEFT,
            textColor=colors.black,
            fontName='Helvetica-Bold',
        )
        
        estilo_valor = ParagraphStyle(
            'Valor',
            parent=styles['Normal'],
            fontSize=9,
            alignment=TA_LEFT,
            textColor=colors.black,
            fontName='Helvetica',
        )
        
        # Construir conteúdo do PDF
        elementos = []
        
        for i, candidato in enumerate(candidatos):
            nome = candidato[0] or "Não informado"
            cpf = candidato[1] or "Não informado"
            inscricao = candidato[2] or "Não informado"
            cargo = candidato[3] or "Não informado"
            setor_codigo = candidato[4] or ""
            setor_descricao = candidato[5] or ""
            sala = candidato[6] or "00"
            carteira = candidato[7] or "000"
            num_insc = candidato[8] or ""
            
            if i > 0:
                elementos.append(PageBreak())
            
            # =========================================================
            # IMAGEM NO TOPO
            # =========================================================
            if os.path.exists(imagem_header_path):
                try:
                    img = Image(imagem_header_path, width=1.8*cm, height=1.5*cm)
                    img.hAlign = 'CENTER'
                    elementos.append(img)
                    elementos.append(Spacer(1, 3))
                except Exception as e:
                    print(f"Erro ao carregar imagem: {e}")
            
            # =========================================================
            # CABEÇALHO
            # =========================================================
            titulo = f"{descricao_concurso}"
            if ano_referencia:
                titulo += f" - {ano_referencia}"
            elementos.append(Paragraph(titulo, estilo_titulo_concurso))
            
            if grupo_concurso:
                elementos.append(Paragraph(grupo_concurso, estilo_subtitulo))
            
            if tipo_concurso:
                elementos.append(Paragraph(tipo_concurso, estilo_tipo_concurso))
            
            elementos.append(Spacer(1, 8))
            
            # =========================================================
            # DADOS DO CANDIDATO
            # =========================================================
            elementos.append(Paragraph("Candidato(a):", estilo_label_candidato))
            elementos.append(Paragraph(nome, estilo_nome_candidato))
            elementos.append(Spacer(1, 2))
            
            dados_tabela = [
                ['Cargo:', cargo],
                ['Local:', setor_descricao],
                ['Setor:', setor_codigo],
                ['Sala:', sala],
                ['Carteira:', f"{int(carteira):03d}"],
                ['Nº Inscrição:', num_insc],
            ]
            
            tabela = Table(dados_tabela, colWidths=[3.5*cm, 11*cm])
            tabela.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('TEXTCOLOR', (0, 0), (0, -1), colors.black),
                ('TEXTCOLOR', (1, 0), (1, -1), colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (-1, -1), 5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#CCCCCC')),
            ]))
            
            elementos.append(tabela)
            elementos.append(Spacer(1, 10))
            
            # =========================================================
            # CADERNO DE QUESTÕES
            # =========================================================
            elementos.append(Paragraph("CADERNO DE QUESTÕES", estilo_caderno_questoes))
            elementos.append(Spacer(1, 5))
            
            # =========================================================
            # VERIFICAÇÃO
            # =========================================================
            elementos.append(Paragraph("VERIFIQUE SE ESTE CADERNO:", estilo_secao))
            elementos.append(Paragraph("➤ Corresponde ao cargo para o qual você se inscreveu.", estilo_texto_normal))
            elementos.append(Paragraph("➤ Contém {} ({}) questões, numeradas de 01 a {}.".format(
                config['numero_questoes'], 
                config['texto_numero_questoes'],
                config['numero_questoes']
            ), estilo_texto_normal))
            elementos.append(Paragraph("➤ Caso este caderno apresente falhas de impressão, páginas ilegíveis, incompletas ou qualquer outra irregularidade, comunique imediatamente ao fiscal de sala para que seja providenciada a sua substituição.", estilo_destaque))
            elementos.append(Spacer(1, 4))
            
            # =========================================================
            # ORIENTAÇÕES
            # =========================================================
            elementos.append(Paragraph("ORIENTAÇÕES:", estilo_secao))
            orientacoes = [
                "➤ Leia atentamente cada questão antes de responder.",
                "➤ Escolha apenas uma alternativa para cada questão.",
                "➤ Verifique, na FOLHA DE RESPOSTAS, o número correspondente à questão que está respondendo.",
                "➤ Assinale na FOLHA DE RESPOSTAS a alternativa escolhida.",
                "➤ Utilize caneta esferográfica de tinta azul ou preta para o preenchimento da FOLHA DE RESPOSTAS.",
                "➤ Preencha completamente o círculo correspondente à alternativa escolhida, conforme o modelo apresentado.",
                "➤ É obrigatória a assinatura da FOLHA DE RESPOSTAS no local indicado. A falta de assinatura acarretará a eliminação do candidato.",
                "➤ Para cada questão existe apenas uma alternativa correta.",
            ]
            
            for orientacao in orientacoes:
                elementos.append(Paragraph(orientacao, estilo_texto_normal))
            
            elementos.append(Spacer(1, 4))
            
            # =========================================================
            # ATENÇÃO
            # =========================================================
            elementos.append(Paragraph("ATENÇÃO:", estilo_secao))
            atencao_itens = [
                "➤ Responda a todas as questões.",
                "➤ A marcação de mais de uma alternativa para a mesma questão implicará a anulação da respectiva questão.",
                "➤ Não será permitida qualquer espécie de consulta durante a realização da prova.",
                f"➤ O tempo total para realização da prova e preenchimento da FOLHA DE RESPOSTAS será de {config['tempo_total']}.",
                f"➤ Por razões de segurança e integridade do certame, o candidato somente poderá ausentar-se da sala após decorridas {config['tempo_saida']} do início da aplicação da prova.",
                f"➤ O caderno de questões somente poderá ser levado pelo candidato após decorridas {config['tempo_levar_caderno']} do início da aplicação da prova.",
                "➤ Ao término da prova, entregue ao fiscal de sala a FOLHA DE RESPOSTAS devidamente preenchida e assinada.",
            ]
            
            for atencao in atencao_itens:
                elementos.append(Paragraph(atencao, estilo_texto_normal))
            
            elementos.append(Spacer(1, 8))
            
            # =========================================================
            # EXEMPLO DE PREENCHIMENTO
            # =========================================================
            elementos.append(Paragraph("Exemplo de preenchimento:", estilo_texto_normal))
            elementos.append(Spacer(1, 4))
            
            letras = ['A', 'B', 'C', 'D', 'E']
            
            celulas = []
            for idx, letra in enumerate(letras):
                d = Drawing(1.2*cm, 1.2*cm)
                
                d.add(String(0.6*cm, 0.85*cm, letra, fontSize=10, textAnchor='middle', fillColor=colors.black))
                
                if idx == 0:
                    d.add(Circle(0.6*cm, 0.4*cm, 0.35*cm, fillColor=colors.black, strokeColor=colors.black, strokeWidth=1))
                else:
                    d.add(Circle(0.6*cm, 0.4*cm, 0.35*cm, fillColor=colors.white, strokeColor=colors.black, strokeWidth=1))
                
                celulas.append(d)
            
            tabela_circulos = Table([celulas], colWidths=[1.2*cm, 1.2*cm, 1.2*cm, 1.2*cm, 1.2*cm])
            tabela_circulos.setStyle(TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            
            elementos.append(tabela_circulos)
            elementos.append(Spacer(1, 4))
            elementos.append(Paragraph("Preencha completamente o círculo correspondente à sua resposta.", estilo_texto_normal))
        
        # Rodapé com data
        elementos.append(Spacer(1, 10))
        elementos.append(Paragraph(f"Documento gerado em: {data_relatorio}", 
                                  ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, 
                                                alignment=TA_CENTER, textColor=colors.HexColor('#999999'))))
        
        # Gerar PDF
        doc.build(elementos)
        print(f"PDF gerado com sucesso: {caminho_arquivo}")
        return True
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False