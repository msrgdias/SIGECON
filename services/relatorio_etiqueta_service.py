from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfgen import canvas
import os
from datetime import datetime
import re


def gerar_pdf_etiquetas(conn, titulo_concurso, caminho_arquivo, data_relatorio, id_setor=None):
    """Gera PDF com etiquetas de carteira (9,8cm x 2,5cm) - cada etiqueta em uma página"""
    
    try:
        cursor = conn.cursor()
        
        # Buscar informações do concurso
        cursor.execute("""
            SELECT FIRST 1 DESCRICAO, GRUPO, ANO_REFERENCIA, TIPO
            FROM CONCURSO 
        """)
        concurso = cursor.fetchone()
        
        if concurso:
            descricao_concurso = str(concurso[0]) if concurso[0] else "Não informado"
        else:
            descricao_concurso = "Não informado"
        
        # Extrair ID do concurso do título
        id_concurso = titulo_concurso.split(' - ')[0] if ' - ' in titulo_concurso else None
        
        if id_concurso is None:
            cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
            id_concurso = cursor.fetchone()[0]
        
        # Buscar candidatos alocados
        if id_setor:
            cursor.execute("""
                SELECT 
                    ci.NOME,
                    ci.CPF,
                    c.CURSO as CARGO,
                    cs.CODIGO as SETOR_CODIGO,
                    cs.DESCRICAO as SETOR_DESCRICAO,
                    cci.SALA,
                    cci.CARTEIRA,
                    cci.NUM_INSC as CARTAO_INSC,
                    COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0) as TURNO
                FROM CANDIDATO_CARTAO_INSC cci
                INNER JOIN CANDIDATO_INSCRICAO ci ON cci.ID_INSCRICAO = ci.ID_INSC
                INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
                INNER JOIN CONCURSO_SETOR cs ON cci.ID_SETOR = cs.ID_SETOR
                LEFT JOIN CONCURSO_SETOR s ON cci.ID_SETOR = s.ID_SETOR
                WHERE cci.ID_CONCURSO = ? AND cs.ID_SETOR = ?
                ORDER BY cs.CODIGO, cci.SALA, cci.CARTEIRA
            """, (id_concurso, id_setor))
        else:
            cursor.execute("""
                SELECT 
                    ci.NOME,
                    ci.CPF,
                    c.CURSO as CARGO,
                    cs.CODIGO as SETOR_CODIGO,
                    cs.DESCRICAO as SETOR_DESCRICAO,
                    cci.SALA,
                    cci.CARTEIRA,
                    cci.NUM_INSC as CARTAO_INSC,
                    COALESCE(s.ID_GRUPO_DISTRIBUICAO, 0) as TURNO
                FROM CANDIDATO_CARTAO_INSC cci
                INNER JOIN CANDIDATO_INSCRICAO ci ON cci.ID_INSCRICAO = ci.ID_INSC
                INNER JOIN CURSOS c ON ci.ID_CURSO = c.ID_CURSO
                INNER JOIN CONCURSO_SETOR cs ON cci.ID_SETOR = cs.ID_SETOR
                LEFT JOIN CONCURSO_SETOR s ON cci.ID_SETOR = s.ID_SETOR
                WHERE cci.ID_CONCURSO = ?
                ORDER BY cs.CODIGO, cci.SALA, cci.CARTEIRA
            """, (id_concurso,))
        
        candidatos = cursor.fetchall()
        
        print(f"Encontrados {len(candidatos)} candidatos")
        
        if not candidatos:
            return False
        
        # =========================================================
        # CONFIGURAÇÕES DA ETIQUETA (9,8cm x 2,5cm)
        # =========================================================
        LARGURA_ETIQUETA = 9.8 * cm
        ALTURA_ETIQUETA = 2.5 * cm
        
        # Margens internas
        MARGEM_TOPO = 0.5 * cm
        MARGEM_ESQUERDA = 0.2 * cm
        
        # Largura do label
        LARGURA_LABEL = 1.5 * cm
        x_texto = MARGEM_ESQUERDA + LARGURA_LABEL  # Posição onde o texto começa
        
        # Espaçamento entre linhas
        ESPACO_LINHA = 0.3 * cm
        ESPACO_LINHA_PEQUENO = 0.2 * cm
        ESPACO_LINHA_MENOR = 0.14 * cm
        
        # Criar PDF com página de tamanho personalizado (9.8cm x 2.5cm)
        c = canvas.Canvas(caminho_arquivo, pagesize=(LARGURA_ETIQUETA, ALTURA_ETIQUETA))
        
        # Função para limpar CPF
        def limpar_cpf(cpf):
            if cpf is None:
                return ""
            return re.sub(r'[^0-9]', '', str(cpf))
        
        # Função para quebrar texto inteligente
        def quebrar_texto_inteligente(texto, max_caracteres=60):
            if not texto:
                return [""]
            if len(texto) <= max_caracteres:
                return [texto]
            
            palavras = texto.split()
            linhas = []
            linha_atual = ""
            for palavra in palavras:
                if len(linha_atual) + len(palavra) + 1 <= max_caracteres:
                    linha_atual += (" " + palavra if linha_atual else palavra)
                else:
                    if linha_atual:
                        linhas.append(linha_atual)
                    linha_atual = palavra
            if linha_atual:
                linhas.append(linha_atual)
            
            if len(linhas) > 2:
                restante = " ".join(linhas[1:])
                linhas = [linhas[0], restante[:max_caracteres]]
            return linhas
        
        # Mapeamento de turnos
        turno_nomes = {0: "MANHÃ", 1: "TARDE", 2: "NOITE"}
        
        # Criar uma etiqueta por página
        for idx, candidato in enumerate(candidatos):
            nome = candidato[0] or "Não informado"
            cpf = limpar_cpf(candidato[1])
            cargo = candidato[2] or "Não informado"
            setor_codigo = candidato[3] or ""
            setor_descricao = candidato[4] or ""
            sala = candidato[5] or "00"
            carteira = candidato[6] or "000"
            cartao_insc = candidato[7] or ""
            turno = candidato[8] if candidato[8] is not None else 0
            turno_text = turno_nomes.get(turno, "MANHÃ")
            
            # Quebrar textos
            nome_linhas = quebrar_texto_inteligente(nome, 58)
            cargo_linhas = quebrar_texto_inteligente(cargo, 58)
            cargo_linha1 = cargo_linhas[0] if cargo_linhas else ""
            
            # Setor
            setor_linhas = quebrar_texto_inteligente(setor_descricao, 55)
            setor_linha1 = setor_linhas[0] if len(setor_linhas) > 0 else ""
            setor_linha2 = setor_linhas[1] if len(setor_linhas) > 1 else ""
            
            # Posição Y inicial
            y = ALTURA_ETIQUETA - MARGEM_TOPO
            
            # Desenhar borda da etiqueta
            c.setStrokeColor(colors.black)
            c.setLineWidth(0.5)
            c.rect(0, 0, LARGURA_ETIQUETA, ALTURA_ETIQUETA)
            
            # =========================================================
            # LINHA 1: Nome do Concurso
            # =========================================================
            c.setFont("Helvetica-Bold", 7)
            c.drawCentredString(LARGURA_ETIQUETA / 2, y, descricao_concurso[:52])
            y -= ESPACO_LINHA
            
            # Linha separadora
            c.setStrokeColor(colors.HexColor('#CCCCCC'))
            c.line(MARGEM_ESQUERDA, y + 0.05 * cm, LARGURA_ETIQUETA - MARGEM_ESQUERDA, y + 0.05 * cm)
            y -= ESPACO_LINHA_PEQUENO
            
            # =========================================================
            # LINHA 2: Candidato
            # =========================================================
            c.setFont("Helvetica-Bold", 6.5)
            c.drawString(MARGEM_ESQUERDA, y, "Candidato(a):")
            c.setFont("Helvetica", 6.5)
            
            if len(nome_linhas) == 1:
                c.drawString(x_texto, y, nome_linhas[0][:58])
                y -= ESPACO_LINHA
            elif len(nome_linhas) >= 2:
                c.drawString(x_texto, y, nome_linhas[0][:58])
                y -= ESPACO_LINHA_PEQUENO
                c.drawString(x_texto, y, nome_linhas[1][:58])
                y -= ESPACO_LINHA_PEQUENO
            else:
                y -= ESPACO_LINHA
            
            # =========================================================
            # LINHA 3: Cargo
            # =========================================================
            c.setFont("Helvetica-Bold", 6.5)
            c.drawString(MARGEM_ESQUERDA, y, "Cargo:")
            c.setFont("Helvetica", 6.5)
            c.drawString(x_texto, y, cargo_linha1[:58])
            y -= ESPACO_LINHA
            
            # =========================================================
            # LINHA 4: Setor
            # =========================================================
            c.setFont("Helvetica-Bold", 6.5)
            c.drawString(MARGEM_ESQUERDA, y, "Setor:")
            c.setFont("Helvetica", 6.5)
            
            setor_completo = f"{setor_codigo} - {setor_linha1}"
            
            if len(setor_completo) <= 58:
                c.drawString(x_texto, y, setor_completo[:58])
                y -= ESPACO_LINHA
            else:
                c.drawString(x_texto, y, setor_completo[:55])
                y -= ESPACO_LINHA_PEQUENO
                if setor_linha2:
                    c.drawString(x_texto, y, setor_linha2[:55])
                    y -= ESPACO_LINHA_PEQUENO
                else:
                    y -= ESPACO_LINHA_MENOR
            
            # =========================================================
            # LINHA 5: Nº Inscrição, Sala, Carteira, Turno (TUDO ALINHADO À ESQUERDA)
            # =========================================================
            # Todos os labels e valores começam na mesma posição x_texto
            linha_info = f"Nº Insc.: {cartao_insc}  Sala: {sala}  Cart.: {int(carteira):03d}  Turno: {turno_text}"
            c.setFont("Helvetica", 6.5)
            c.drawString(x_texto, y, linha_info[:75])
            y -= ESPACO_LINHA
            
            # =========================================================
            # LINHA 6: CPF
            # =========================================================
            c.setFont("Helvetica-Bold", 6.5)
            c.drawString(MARGEM_ESQUERDA, y, "CPF:")
            c.setFont("Helvetica", 6.5)
            c.drawString(x_texto, y, cpf)
            
            # Criar nova página para a próxima etiqueta (exceto na última)
            if idx < len(candidatos) - 1:
                c.showPage()
                c.setPageSize((LARGURA_ETIQUETA, ALTURA_ETIQUETA))
        
        c.save()
        
        print(f"PDF gerado com sucesso: {caminho_arquivo}")
        print(f"Total de etiquetas: {len(candidatos)}")
        print(f"Tamanho da página: {LARGURA_ETIQUETA/cm}cm x {ALTURA_ETIQUETA/cm}cm")
        return True
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        import traceback
        traceback.print_exc()
        return False