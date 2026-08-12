from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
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


def gerar_pdf_atendimento(conn, titulo_concurso, caminho_arquivo, data_relatorio):
    """Gera PDF com lista de candidatos com atendimento especial - FORMATO PAISAGEM"""
    
    try:
        cursor = conn.cursor()
        
        # Buscar informações do concurso
        cursor.execute("""
            SELECT FIRST 1 DESCRICAO, GRUPO, ANO_REFERENCIA, ID_CONCURSO
            FROM CONCURSO 
        """)
        concurso = cursor.fetchone()
        
        if concurso:
            descricao_concurso = str(concurso[0]) if concurso[0] else "Não informado"
            grupo_concurso = str(concurso[1]) if concurso[1] else ""
            ano_referencia = str(concurso[2]) if concurso[2] else ""
            id_concurso = concurso[3] if concurso[3] else 0
        else:
            descricao_concurso = "Não informado"
            grupo_concurso = ""
            ano_referencia = ""
            id_concurso = 0
        
        print(f"ID do Concurso: {id_concurso}")
        
        # Buscar candidatos de ATENDIMENTO ESPECIAL (UNIÃO de duas fontes)
        cursor.execute("""
            SELECT 
                ci.ID_INSC,
                ci.NOME,
                ci.CPF,
                ci.NESSECIDADE,
                c.CURSO,
                ae.STATUS,
                ae.DEFICIENCIA,
                ci.ID_CURSO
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
            WHERE c.ID_CONCURSO = ?
            ORDER BY ci.NOME
        """, (id_concurso, id_concurso, id_concurso))
        
        candidatos_raw = cursor.fetchall()
        
        print(f"Total de registros brutos: {len(candidatos_raw)}")
        
        # Processar candidatos
        candidatos = []
        for c in candidatos_raw:
            id_insc = c[0]
            nome = c[1] or "Não informado"
            cpf = c[2] or "Não informado"
            necessidade = c[3]
            curso = c[4] or "Não informado"
            status_raw = c[5]  # Valor bruto do banco (SIM, NAO ou NULL)
            atendimento = c[6] if c[6] else ""
            id_curso = c[7]
            
            # Definir status baseado no valor bruto
            if status_raw == "SIM":
                status_formatado = "DEFERIDO"
            elif status_raw == "NAO":
                status_formatado = "INDEFERIDO"
            else:
                status_formatado = "PENDENTE"
            
            # Se não tem necessidade, é candidato adicionado manualmente
            if not necessidade or necessidade == "":
                necessidade = "Adicionado manualmente"
            
            candidatos.append({
                'id_insc': id_insc,
                'nome': nome,
                'cpf': cpf,
                'necessidade': necessidade,
                'curso': curso,
                'status': status_formatado,
                'atendimento': atendimento,
                'id_curso': id_curso
            })
        
        print(f"Total de candidatos processados: {len(candidatos)}")
        
        # Verificar se há candidatos
        if len(candidatos) == 0:
            return False, "Nenhum candidato com atendimento especial encontrado para gerar o relatório.", None
        
        # Criar PDF em formato PAISAGEM
        doc = PaginatedDocTemplate(
            caminho_arquivo,
            pagesize=landscape(A4),
            topMargin=1*cm,
            bottomMargin=1*cm,
            leftMargin=1*cm,
            rightMargin=1*cm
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
        
        estilo_nome = ParagraphStyle(
            'NomeStyle',
            parent=styles['Normal'],
            fontSize=9,
            leading=11,
            alignment=0,
            fontName='Helvetica',
        )
        
        estilo_atendimento = ParagraphStyle(
            'AtendimentoStyle',
            parent=styles['Normal'],
            fontSize=9,
            leading=11,
            alignment=0,
            fontName='Helvetica',
            wordWrap='CJK',
        )
        
        def criar_paragraph(texto, estilo, max_len=70):
            if not texto or texto == "Não informado":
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
        
        def criar_paragraph_atendimento(texto, estilo, max_len=35):
            if not texto or texto == "":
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
                if len(texto_str) > max_len * 2:
                    texto_str = '<br/>'.join([texto_str[i:i+max_len] for i in range(0, len(texto_str), max_len)])
                else:
                    texto_str = '<br/>'.join(linhas)
            return Paragraph(texto_str, estilo)
        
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
        
        # Construir PDF
        elementos = []
        
        # Logo
        if os.path.exists(imagem_path):
            try:
                img = Image(imagem_path, width=2*cm, height=1.8*cm)
                img.hAlign = 'CENTER'
                elementos.append(img)
                elementos.append(Spacer(1, 5))
            except:
                pass
        
        # Título
        titulo = f"{descricao_concurso}"
        if ano_referencia:
            titulo += f" - {ano_referencia}"
        elementos.append(Paragraph(titulo, estilo_titulo))
        
        if grupo_concurso:
            elementos.append(Paragraph(grupo_concurso, estilo_subtitulo))
        
        elementos.append(Paragraph("RELATÓRIO DE ATENDIMENTO ESPECIAL", estilo_subtitulo))
        elementos.append(Spacer(1, 10))
        
        # Tabela
        dados_tabela = [
            ['INSCRIÇÃO', 'NOME', 'CPF', 'STATUS', 'ATENDIMENTO', 'NECESSIDADE', 'CARGO']
        ]
        
        for candidato in candidatos:
            id_insc = str(candidato['id_insc']) if candidato['id_insc'] else "-"
            nome = criar_paragraph(candidato['nome'] or "Não informado", estilo_nome, 50)
            cpf = mascarar_cpf(candidato['cpf'])
            necessidade = criar_paragraph(candidato['necessidade'] or "Não informada", estilo_nome, 60)
            cargo = criar_paragraph(candidato['curso'] or "Não informado", estilo_nome, 40)
            status = candidato['status']
            
            atendimento_texto = candidato['atendimento'] if candidato['atendimento'] else ""
            atendimento_para = criar_paragraph_atendimento(atendimento_texto, estilo_atendimento, 35)
            
            if status == "DEFERIDO":
                status_text = "DEFERIDO"
                status_color = colors.HexColor('#008000')
            elif status == "INDEFERIDO":
                status_text = "INDEFERIDO"
                status_color = colors.HexColor('#FF0000')
            else:
                status_text = "PENDENTE"
                status_color = colors.HexColor('#FFA500')
            
            status_para = Paragraph(f'<font color="{status_color}">{status_text}</font>', styles['Normal'])
            
            dados_tabela.append([
                id_insc,
                nome,
                cpf,
                status_para,
                atendimento_para,
                necessidade,
                cargo
            ])
        
        # Larguras das colunas
        col_widths = [2.0*cm, 5.0*cm, 2.5*cm, 2.8*cm, 4.0*cm, 6.2*cm, 3.5*cm]
        
        tabela = Table(dados_tabela, colWidths=col_widths, repeatRows=1)
        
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
            ('ALIGN', (0, 1), (0, -1), 'CENTER'),
            ('ALIGN', (1, 1), (1, -1), 'LEFT'),
            ('ALIGN', (2, 1), (2, -1), 'CENTER'),
            ('ALIGN', (3, 1), (3, -1), 'CENTER'),
            ('ALIGN', (4, 1), (4, -1), 'LEFT'),
            ('ALIGN', (5, 1), (5, -1), 'LEFT'),
            ('ALIGN', (6, 1), (6, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#CCCCCC')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
        ])
        
        tabela.setStyle(estilo_tabela)
        elementos.append(tabela)
        
        # Totais
        total = len(candidatos)
        deferidos = sum(1 for c in candidatos if c['status'] == "DEFERIDO")
        indeferidos = sum(1 for c in candidatos if c['status'] == "INDEFERIDO")
        pendentes = sum(1 for c in candidatos if c['status'] == "PENDENTE")
        
        elementos.append(Spacer(1, 10))
        elementos.append(Paragraph(f"Total de Candidatos: {total}", 
                                  ParagraphStyle('Total', parent=styles['Normal'], fontSize=9, alignment=2, fontName='Helvetica-Bold')))
        elementos.append(Paragraph(f"Deferidos: {deferidos} | Indeferidos: {indeferidos} | Pendentes: {pendentes}", 
                                  ParagraphStyle('TotalDet', parent=styles['Normal'], fontSize=9, alignment=2)))
        elementos.append(Spacer(1, 5))
        
        # Rodapé
        elementos.append(Paragraph(f"Documento gerado em: {data_relatorio}", 
                                  ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#999999'), alignment=1)))
        
        doc.build(elementos)
        print(f"PDF gerado com sucesso: {caminho_arquivo}")
        return True, "PDF gerado com sucesso", caminho_arquivo
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False, f"Erro ao gerar PDF: {str(e)[:100]}", None


def listar_candidatos_atendimento_especial(conn, id_concurso):
    """Lista candidatos com necessidade especial"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_INSC,
            NOME,
            CARTAO_INSC,
            CPF,
            NESSECIDADE
        FROM CANDIDATO_INSCRICAO 
        WHERE NESSECIDADE IS NOT NULL 
          AND NESSECIDADE != '' 
          AND NESSECIDADE != 'NÃO'
          AND NESSECIDADE != 'NAO'
        ORDER BY NOME
    """)
    return cursor.fetchall()


def listar_candidatos_atendimento_por_curso(conn, id_concurso, id_curso):
    """Lista candidatos com necessidade especial por cargo"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ci.ID_INSC,
            ci.NOME,
            ci.CARTAO_INSC,
            ci.CPF,
            ci.NESSECIDADE,
            ae.STATUS,
            c.CURSO,
            ae.DEFICIENCIA
        FROM CANDIDATO_INSCRICAO ci
        INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        LEFT JOIN ATENDIMENTO_ESPECIAL ae ON ae.ID_INSC = ci.ID_INSC AND ae.ID_CONCURSO = ?
        WHERE ci.NESSECIDADE IS NOT NULL 
          AND ci.NESSECIDADE != '' 
          AND ci.NESSECIDADE != 'NÃO'
          AND ci.NESSECIDADE != 'NAO'
          AND ci.ID_CURSO = ?
        ORDER BY ci.NOME
    """, (id_concurso, id_curso))
    return cursor.fetchall()


def listar_cursos_com_candidatos_especiais(conn, id_concurso):
    """Lista cursos que têm candidatos com necessidade especial"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT 
            c.ID_CURSO,
            c.CURSO
        FROM CANDIDATO_INSCRICAO ci
        INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        WHERE ci.NESSECIDADE IS NOT NULL 
          AND ci.NESSECIDADE != '' 
          AND ci.NESSECIDADE != 'NÃO'
          AND ci.NESSECIDADE != 'NAO'
          AND c.ID_CONCURSO = ?
        ORDER BY c.CURSO
    """, (id_concurso,))
    return cursor.fetchall()


def atualizar_status_atendimento(conn, id_insc, id_concurso, cpf, id_curso, status, deficiencia, necessidade):
    """Atualiza o status do atendimento especial"""
    cursor = conn.cursor()
    
    # Verificar se já existe
    cursor.execute("""
        SELECT COUNT(*) FROM ATENDIMENTO_ESPECIAL 
        WHERE ID_INSC = ? AND ID_CONCURSO = ?
    """, (id_insc, id_concurso))
    
    if cursor.fetchone()[0] > 0:
        # Atualizar
        cursor.execute("""
            UPDATE ATENDIMENTO_ESPECIAL 
            SET STATUS = ?,
                DEFICIENCIA = ?,
                NECESSIDADE = ?
            WHERE ID_INSC = ? AND ID_CONCURSO = ?
        """, (status, deficiencia, necessidade, id_insc, id_concurso))
    else:
        # Inserir
        cursor.execute("""
            INSERT INTO ATENDIMENTO_ESPECIAL (ID_INSC, ID_CONCURSO, ID_CPF, ID_CURSO, DEFICIENCIA, NECESSIDADE, STATUS)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (id_insc, id_concurso, cpf, id_curso, deficiencia, necessidade, status))
    
    conn.commit()
    return True


def obter_id_concurso(conn):
    """Obtém o ID do concurso atual"""
    cursor = conn.cursor()
    cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
    result = cursor.fetchone()
    return result[0] if result else 1


def obter_resumo_avaliacoes(conn, id_concurso):
    """Obtém o resumo geral de avaliações do concurso"""
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT DISTINCT
            ci.ID_INSC,
            ae.STATUS
        FROM (
            SELECT ID_INSC FROM CANDIDATO_INSCRICAO 
            WHERE NESSECIDADE IS NOT NULL 
              AND NESSECIDADE != '' 
              AND NESSECIDADE != 'NÃO'
              AND NESSECIDADE != 'NAO'
            
            UNION
            
            SELECT ID_INSC FROM ATENDIMENTO_ESPECIAL 
            WHERE ID_CONCURSO = ?
        ) AS candidatos_unicos
        INNER JOIN CANDIDATO_INSCRICAO ci ON ci.ID_INSC = candidatos_unicos.ID_INSC
        LEFT JOIN ATENDIMENTO_ESPECIAL ae ON ae.ID_INSC = ci.ID_INSC AND ae.ID_CONCURSO = ?
    """, (id_concurso, id_concurso))
    
    resultados = cursor.fetchall()
    
    total = len(resultados)
    deferidos = sum(1 for r in resultados if r[1] == "SIM")
    indeferidos = sum(1 for r in resultados if r[1] == "NAO")
    pendentes = total - (deferidos + indeferidos)
    
    return {
        'deferidos': deferidos,
        'indeferidos': indeferidos,
        'pendentes': pendentes if pendentes > 0 else 0,
        'total': total
    }


def buscar_candidato_por_cpf(conn, cpf, id_concurso):
    """Busca um candidato pelo CPF, incluindo necessidade já cadastrada na tabela ATENDIMENTO_ESPECIAL"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ci.ID_INSC,
            ci.NOME,
            ci.CPF,
            ci.NESSECIDADE,
            c.ID_CURSO,
            c.CURSO,
            ae.DEFICIENCIA,
            ae.STATUS
        FROM CANDIDATO_INSCRICAO ci
        LEFT JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
        LEFT JOIN ATENDIMENTO_ESPECIAL ae ON ae.ID_INSC = ci.ID_INSC AND ae.ID_CONCURSO = ?
        WHERE ci.CPF = ? AND c.ID_CONCURSO = ?
    """, (id_concurso, cpf, id_concurso))
    return cursor.fetchone()


def listar_cursos_para_atendimento(conn, id_concurso):
    """Lista todos os cursos do concurso"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID_CURSO, CURSO
        FROM CURSOS
        WHERE ID_CONCURSO = ?
        ORDER BY CURSO
    """, (id_concurso,))
    return cursor.fetchall()


def listar_tipos_atendimento_disponiveis(conn, id_concurso):
    """Lista os tipos de atendimento especial cadastrados para o concurso"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ID_ATENDIMENTO_ESPECIAL, DESCRICAO
        FROM ATENDIMENTO_ESPECIAL_TIPOS
        WHERE ID_CONCURSO = ?
        ORDER BY DESCRICAO
    """, (id_concurso,))
    return cursor.fetchall()


def verificar_existencia_tipos_atendimento(conn, id_concurso):
    """Verifica se existem tipos de atendimento cadastrados"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COUNT(*) 
        FROM ATENDIMENTO_ESPECIAL_TIPOS
        WHERE ID_CONCURSO = ?
    """, (id_concurso,))
    return cursor.fetchone()[0] > 0


def obter_descricao_tipo_atendimento(conn, id_tipo):
    """Obtém a descrição do tipo de atendimento pelo ID"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DESCRICAO
        FROM ATENDIMENTO_ESPECIAL_TIPOS
        WHERE ID_ATENDIMENTO_ESPECIAL = ?
    """, (id_tipo,))
    result = cursor.fetchone()
    return result[0] if result else ""