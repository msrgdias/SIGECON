# views/integracao/candidatos_pratica_titulos.py
import flet as ft
import traceback
import tempfile
import os
import re
from datetime import datetime


# =========================================================
# FUNÇÕES AUXILIARES PARA EXTRAIR ID DO CONCURSO
# =========================================================

def extrair_id_concurso(titulo_concurso):
    """Extrai o ID do concurso do título"""
    if not titulo_concurso:
        return None
    
    if str(titulo_concurso).isdigit():
        return str(titulo_concurso)
    
    match = re.match(r'^(\d+)\s*[-–]\s*', str(titulo_concurso))
    if match:
        return match.group(1)
    
    match = re.search(r'\b(\d+)\b', str(titulo_concurso))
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


def buscar_id_concurso_fallback(conn):
    """Busca o primeiro ID de concurso disponível no banco"""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CURSOS ORDER BY ID_CONCURSO")
        resultado = cursor.fetchone()
        if resultado:
            return str(resultado[0])
    except Exception as e:
        print(f"Erro ao buscar ID fallback: {e}")
    return None


def obter_configuracoes_concurso(conn, id_concurso):
    """
    Obtém as configurações do concurso: PONTO_CORTE e MULTIPLICADOR_VAGAS
    """
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT PONTO_CORTE, MULTIPLICADOR_VAGAS
            FROM CONCURSO
            WHERE ID_CONCURSO = ?
        """, (id_concurso,))
        
        resultado = cursor.fetchone()
        if resultado:
            ponto_corte = float(resultado[0]) if resultado[0] is not None else 0.0
            multiplicador = int(resultado[1]) if resultado[1] is not None else 3
            return ponto_corte, multiplicador
        else:
            return 0.0, 3  # Valores padrão
    except Exception as e:
        print(f"Erro ao buscar configurações do concurso: {e}")
        return 0.0, 3


# =========================================================
# SERVIÇOS
# =========================================================

def listar_cargos_com_provas_adicionais(conn, id_concurso):
    """Lista os cargos que possuem prova prática ou títulos"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_CURSO,
            CURSO,
            NIVEL,
            NUMERO_VAGAS,
            COTA_INCLUSAO,
            PRATICA,
            TITULOS
        FROM CURSOS
        WHERE ID_CONCURSO = ?
        AND (PRATICA IN ('SIM', 'True', 'true', '1') OR TITULOS IN ('SIM', 'True', 'true', '1'))
        ORDER BY NIVEL, CURSO
    """, (id_concurso,))
    
    resultados = cursor.fetchall()
    
    cargos = []
    for row in resultados:
        pratica = row[5] in ['SIM', 'True', 'true', '1', 1, True]
        titulos = row[6] in ['SIM', 'True', 'true', '1', 1, True]
        
        cargos.append({
            'id_curso': row[0],
            'curso': row[1],
            'nivel': row[2] or "N/A",
            'num_vagas': row[3] or 0,
            'cota_inclusao': row[4] or 0,
            'pratica': pratica,
            'titulos': titulos
        })
    
    return cargos


def buscar_candidatos_por_cargo(conn, id_concurso, id_curso, ponto_corte=0):
    """Busca os candidatos de um cargo APENAS os CLASSIFICADOS com NOTA >= ponto_corte"""
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            ci.ID_INSC,
            ci.NOME,
            ci.CPF,
            lc.NOTAOBJETIVA as NOTA_TOTAL,
            CASE WHEN d.ID_INSC IS NOT NULL THEN 1 ELSE 0 END as PCD,
            lc.SITUACAO
        FROM CANDIDATO_INSCRICAO ci
        INNER JOIN LISTAGEM_CANDIDATOS lc ON lc.ID_INSC = ci.ID_INSC AND lc.ID_CONCURSO = ci.ID_CONCURSO
        LEFT JOIN DEFICIENCIA d ON d.ID_INSC = ci.ID_INSC AND d.STATUS = 'SIM'
        WHERE ci.ID_CONCURSO = ? 
          AND ci.ID_CURSO = ?
          AND lc.SITUACAO = 'CLASSIFICADO'
          AND lc.NOTAOBJETIVA >= ?
        ORDER BY lc.NOTAOBJETIVA DESC, lc.POSICAO
    """, (id_concurso, id_curso, ponto_corte))
    
    resultados = cursor.fetchall()
    
    candidatos = []
    for row in resultados:
        candidatos.append({
            'id_insc': row[0],
            'nome': row[1],
            'cpf': row[2],
            'nota_total': row[3] or 0,
            'pcd': row[4] == 1,
            'situacao': row[5] if len(row) > 5 else "N/A"
        })
    
    return candidatos


def buscar_candidatos_por_cargo_sem_filtro_nota(conn, id_concurso, id_curso):
    """Busca candidatos sem filtro de nota (usado para estatísticas)"""
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            ci.ID_INSC,
            lc.NOTAOBJETIVA as NOTA_TOTAL,
            lc.SITUACAO
        FROM CANDIDATO_INSCRICAO ci
        INNER JOIN LISTAGEM_CANDIDATOS lc ON lc.ID_INSC = ci.ID_INSC AND lc.ID_CONCURSO = ci.ID_CONCURSO
        WHERE ci.ID_CONCURSO = ? AND ci.ID_CURSO = ?
        ORDER BY lc.NOTAOBJETIVA DESC, lc.POSICAO
    """, (id_concurso, id_curso))
    
    return cursor.fetchall()


def atualizar_candidato_prova(conn, id_insc, tem_pratica, tem_titulos):
    """Atualiza o candidato marcando prova prática e/ou títulos"""
    try:
        cursor = conn.cursor()
        
        updates = []
        
        if tem_pratica:
            updates.append("PROVA_PRATICA = 'T'")
        if tem_titulos:
            updates.append("PROVA_TITULO = 'T'")
        
        if not updates:
            return True
        
        query = f"""
            UPDATE candidato_inscricao
            SET {', '.join(updates)}
            WHERE ID_INSC = ?
        """
        
        cursor.execute(query, (id_insc,))
        conn.commit()
        return True
    except Exception as e:
        print(f"Erro ao atualizar candidato {id_insc}: {e}")
        traceback.print_exc()
        conn.rollback()
        return False


def limpar_todos_candidatos_por_cargo(conn, id_concurso, id_curso, tem_pratica=True, tem_titulos=True):
    """
    Limpa a marcação de todos os candidatos de um cargo:
    - Zera PROVA_PRATICA e PROVA_TITULO na tabela CANDIDATO_INSCRICAO
    - Zera NOTAPRATICA e NOTATITULOS na tabela LISTAGEM_CANDIDATOS
    """
    try:
        cursor = conn.cursor()
        
        # 1. LIMPAR OS CAMPOS NA TABELA CANDIDATO_INSCRICAO
        updates_candidato = []
        
        if tem_pratica:
            updates_candidato.append("PROVA_PRATICA = 'F'")
        if tem_titulos:
            updates_candidato.append("PROVA_TITULO = 'F'")
        
        if updates_candidato:
            query_candidato = f"""
                UPDATE candidato_inscricao
                SET {', '.join(updates_candidato)}
                WHERE ID_CONCURSO = ? AND ID_CURSO = ?
            """
            cursor.execute(query_candidato, (id_concurso, id_curso))
            print(f"✅ CANDIDATO_INSCRICAO: {cursor.rowcount} registros atualizados")
        
        # 2. ZERAR AS NOTAS NA TABELA LISTAGEM_CANDIDATOS
        updates_listagem = []
        
        if tem_pratica:
            updates_listagem.append("NOTAPRATICA = 0")    # NOME CORRETO
        if tem_titulos:
            updates_listagem.append("NOTATITULOS = 0")     # NOME CORRETO (sem 'S' no final)
        
        if updates_listagem:
            query_listagem = f"""
                UPDATE LISTAGEM_CANDIDATOS lc
                SET {', '.join(updates_listagem)}
                WHERE lc.ID_CONCURSO = ? 
                  AND lc.ID_INSC IN (
                      SELECT ci.ID_INSC 
                      FROM CANDIDATO_INSCRICAO ci 
                      WHERE ci.ID_CONCURSO = ? AND ci.ID_CURSO = ?
                  )
            """
            cursor.execute(query_listagem, (id_concurso, id_concurso, id_curso))
            print(f"✅ LISTAGEM_CANDIDATOS: {cursor.rowcount} registros atualizados")
        
        conn.commit()
        
        total_afetados = cursor.rowcount
        print(f"✅ Limpeza concluída: {total_afetados} registros afetados")
        return total_afetados
        
    except Exception as e:
        print(f"❌ Erro ao limpar candidatos do cargo {id_curso}: {e}")
        traceback.print_exc()
        conn.rollback()
        return 0


def sanitizar_nome_aba(nome):
    """Remove caracteres inválidos para nome de aba do Excel"""
    nome = re.sub(r'[\\/*?:\[\]]', '', nome)
    if len(nome) > 31:
        nome = nome[:31]
    return nome


def gerar_arquivo_excel(conn, id_concurso, titulo_concurso, cargos_selecionados, multiplicador_valor, tipo_exportacao, ponto_corte):
    """Gera arquivo Excel com os dados em uma única aba"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError as e:
        print(f"Erro ao importar openpyxl: {e}")
        return None, "Biblioteca openpyxl não instalada. Execute: pip install openpyxl"
    
    if not cargos_selecionados:
        return None, "Nenhum cargo selecionado para exportar"
    
    print(f"Iniciando geração do Excel com {len(cargos_selecionados)} cargos...")
    
    wb = openpyxl.Workbook()
    
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="1E1E2E", end_color="1E1E2E", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    cell_alignment = Alignment(horizontal="left", vertical="center")
    center_alignment = Alignment(horizontal="center", vertical="center")
    border = Border(
        left=Side(style='thin', color='CCCCCC'),
        right=Side(style='thin', color='CCCCCC'),
        top=Side(style='thin', color='CCCCCC'),
        bottom=Side(style='thin', color='CCCCCC')
    )
    
    ws = wb.active
    ws.title = "CANDIDATOS CONVOCADOS"
    
    linha_atual = 1
    
    ws.merge_cells(f'A{linha_atual}:F{linha_atual}')
    ws[f'A{linha_atual}'] = f"CONCURSO: {titulo_concurso}"
    ws[f'A{linha_atual}'].font = Font(bold=True, size=14)
    linha_atual += 1
    
    ws.merge_cells(f'A{linha_atual}:F{linha_atual}')
    ws[f'A{linha_atual}'] = f"Data de geração: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    linha_atual += 1
    
    ws.merge_cells(f'A{linha_atual}:F{linha_atual}')
    ws[f'A{linha_atual}'] = f"Multiplicador de vagas: {multiplicador_valor}x"
    linha_atual += 1
    
    ws.merge_cells(f'A{linha_atual}:F{linha_atual}')
    ws[f'A{linha_atual}'] = f"Ponto de corte: {ponto_corte} pontos"
    linha_atual += 1
    
    ws.merge_cells(f'A{linha_atual}:F{linha_atual}')
    tipo_texto = "PRÁTICA" if tipo_exportacao == "PRATICA" else "TÍTULOS" if tipo_exportacao == "TITULOS" else "AMBOS"
    ws[f'A{linha_atual}'] = f"Tipo de exportação: {tipo_texto}"
    linha_atual += 2
    
    for cargo in cargos_selecionados:
        if tipo_exportacao == "PRATICA" and not cargo['pratica']:
            continue
        if tipo_exportacao == "TITULOS" and not cargo['titulos']:
            continue
        
        print(f"Processando cargo: {cargo['curso']}")
        
        candidatos = buscar_candidatos_por_cargo(conn, id_concurso, cargo['id_curso'], ponto_corte)
        
        candidatos_comuns = [c for c in candidatos if not c['pcd']]
        candidatos_pcd = [c for c in candidatos if c['pcd']]
        
        candidatos_comuns_ordenados = sorted(candidatos_comuns, key=lambda x: x['nota_total'], reverse=True)
        candidatos_pcd_ordenados = sorted(candidatos_pcd, key=lambda x: x['nota_total'], reverse=True)
        
        selecionados_comuns = candidatos_comuns_ordenados[:cargo['num_vagas'] * multiplicador_valor]
        selecionados_pcd = candidatos_pcd_ordenados[:cargo['cota_inclusao'] * multiplicador_valor] if cargo['cota_inclusao'] > 0 else []
        
        total_selecionados = len(selecionados_comuns) + len(selecionados_pcd)
        
        if total_selecionados == 0:
            print(f"  Nenhum candidato selecionado para {cargo['curso']}")
            continue
        
        ws.merge_cells(f'A{linha_atual}:F{linha_atual}')
        ws[f'A{linha_atual}'] = f"CARGO: {cargo['curso']}"
        ws[f'A{linha_atual}'].font = Font(bold=True, size=12)
        ws[f'A{linha_atual}'].fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        ws[f'A{linha_atual}'].font = Font(bold=True, color="FFFFFF", size=12)
        linha_atual += 1
        
        tipo_lista = []
        if cargo['pratica'] and (tipo_exportacao == "PRATICA" or tipo_exportacao == "AMBOS"):
            tipo_lista.append("PRÁTICA")
        if cargo['titulos'] and (tipo_exportacao == "TITULOS" or tipo_exportacao == "AMBOS"):
            tipo_lista.append("TÍTULOS")
        
        ws[f'A{linha_atual}'] = f"Nível: {cargo['nivel']}"
        ws[f'B{linha_atual}'] = f"Tipo: {' / '.join(tipo_lista)}"
        ws[f'C{linha_atual}'] = f"Vagas: {cargo['num_vagas']}"
        ws[f'D{linha_atual}'] = f"Cota PCD: {cargo['cota_inclusao']}"
        linha_atual += 1
        
        headers = ['POSIÇÃO', 'INSCRIÇÃO', 'NOME DO CANDIDATO', 'CPF', 'NOTA', 'TIPO CONVOCAÇÃO']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=linha_atual, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border
        linha_atual += 1
        
        posicao = 1
        for candidato in selecionados_comuns:
            ws.cell(row=linha_atual, column=1, value=posicao)
            ws.cell(row=linha_atual, column=2, value=candidato['id_insc'])
            ws.cell(row=linha_atual, column=3, value=candidato['nome'])
            ws.cell(row=linha_atual, column=4, value=candidato['cpf'])
            ws.cell(row=linha_atual, column=5, value=candidato['nota_total'])
            ws.cell(row=linha_atual, column=6, value="AMPLA CONCORRÊNCIA")
            
            for col in range(1, 7):
                ws.cell(row=linha_atual, column=col).border = border
                if col == 3:
                    ws.cell(row=linha_atual, column=col).alignment = cell_alignment
                else:
                    ws.cell(row=linha_atual, column=col).alignment = center_alignment
            
            linha_atual += 1
            posicao += 1
        
        for candidato in selecionados_pcd:
            ws.cell(row=linha_atual, column=1, value=posicao)
            ws.cell(row=linha_atual, column=2, value=candidato['id_insc'])
            ws.cell(row=linha_atual, column=3, value=candidato['nome'])
            ws.cell(row=linha_atual, column=4, value=candidato['cpf'])
            ws.cell(row=linha_atual, column=5, value=candidato['nota_total'])
            ws.cell(row=linha_atual, column=6, value="PCD")
            
            for col in range(1, 7):
                ws.cell(row=linha_atual, column=col).border = border
                if col == 3:
                    ws.cell(row=linha_atual, column=col).alignment = cell_alignment
                else:
                    ws.cell(row=linha_atual, column=col).alignment = center_alignment
            
            linha_atual += 1
            posicao += 1
        
        linha_atual += 1
        
        print(f"  {len(selecionados_comuns)} comuns, {len(selecionados_pcd)} PCD - Total: {total_selecionados}")
    
    ws.column_dimensions['A'].width = 10
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 50
    ws.column_dimensions['D'].width = 18
    ws.column_dimensions['E'].width = 10
    ws.column_dimensions['F'].width = 22
    
    temp_dir = tempfile.gettempdir()
    nome_arquivo = f"exportacao_candidatos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    caminho = os.path.join(temp_dir, nome_arquivo)
    wb.save(caminho)
    
    print(f"Arquivo Excel salvo em: {caminho}")
    return caminho, None


def gerar_arquivo_sql(conn, id_concurso, titulo_concurso, cargos_selecionados, multiplicador_valor, tipo_exportacao, ponto_corte):
    """Gera arquivo SQL com os comandos UPDATE apenas para candidatos CLASSIFICADOS e com NOTA >= ponto_corte"""
    if not cargos_selecionados:
        return None, "Nenhum cargo selecionado para exportar"
    
    print(f"Iniciando geração do SQL com {len(cargos_selecionados)} cargos...")
    
    comandos_sql = []
    comandos_sql.append(f"-- EXPORTAÇÃO DE DADOS - PRÁTICA/TÍTULOS")
    comandos_sql.append(f"-- CONCURSO: {titulo_concurso}")
    comandos_sql.append(f"-- DATA: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    comandos_sql.append(f"-- MULTIPLICADOR: {multiplicador_valor}x")
    comandos_sql.append(f"-- PONTO DE CORTE: {ponto_corte} pontos")
    comandos_sql.append(f"-- TIPO: {tipo_exportacao}")
    comandos_sql.append("")
    comandos_sql.append(f"-- OBS: Apenas candidatos CLASSIFICADOS na LISTAGEM_CANDIDATOS e com NOTAOBJETIVA >= {ponto_corte} serão incluídos")
    comandos_sql.append("")
    
    for cargo in cargos_selecionados:
        if tipo_exportacao == "PRATICA" and not cargo['pratica']:
            continue
        if tipo_exportacao == "TITULOS" and not cargo['titulos']:
            continue
        
        print(f"Processando cargo: {cargo['curso']}")
        
        candidatos = buscar_candidatos_por_cargo(conn, id_concurso, cargo['id_curso'], ponto_corte)
        
        candidatos_comuns = [c for c in candidatos if not c['pcd']]
        candidatos_pcd = [c for c in candidatos if c['pcd']]
        
        candidatos_comuns_ordenados = sorted(candidatos_comuns, key=lambda x: x['nota_total'], reverse=True)
        candidatos_pcd_ordenados = sorted(candidatos_pcd, key=lambda x: x['nota_total'], reverse=True)
        
        selecionados_comuns = candidatos_comuns_ordenados[:cargo['num_vagas'] * multiplicador_valor]
        selecionados_pcd = candidatos_pcd_ordenados[:cargo['cota_inclusao'] * multiplicador_valor] if cargo['cota_inclusao'] > 0 else []
        
        print(f"  Comuns na posição: {len(selecionados_comuns)}, PCD na posição: {len(selecionados_pcd)}")
        
        comandos_sql.append(f"-- CARGO: {cargo['curso']} (Nível: {cargo['nivel']})")
        comandos_sql.append(f"-- Vagas: {cargo['num_vagas']} | Cota PCD: {cargo['cota_inclusao']} | Multiplicador: {multiplicador_valor}x | Ponto de Corte: {ponto_corte}")
        comandos_sql.append("")
        
        candidatos_pratica_para_sql = []
        candidatos_titulos_para_sql = []
        
        # Processar candidatos para PRÁTICA
        if cargo['pratica'] and (tipo_exportacao == "PRATICA" or tipo_exportacao == "AMBOS"):
            comandos_sql.append(f"-- PROVA PRÁTICA - {len(selecionados_comuns) + len(selecionados_pcd)} candidatos:")
            for candidato in selecionados_comuns:
                comandos_sql.append(f"UPDATE candidato_inscricao SET PROVA_PRATICA = 'T' WHERE ID_INSC = {candidato['id_insc']};")
                candidatos_pratica_para_sql.append(candidato)
            for candidato in selecionados_pcd:
                comandos_sql.append(f"UPDATE candidato_inscricao SET PROVA_PRATICA = 'T' WHERE ID_INSC = {candidato['id_insc']};")
                candidatos_pratica_para_sql.append(candidato)
            comandos_sql.append("")
            
            print(f"  Prática: {len(candidatos_pratica_para_sql)} candidatos")
        
        # Processar candidatos para TÍTULOS
        if cargo['titulos'] and (tipo_exportacao == "TITULOS" or tipo_exportacao == "AMBOS"):
            comandos_sql.append(f"-- PROVA DE TÍTULOS - {len(selecionados_comuns) + len(selecionados_pcd)} candidatos:")
            for candidato in selecionados_comuns:
                comandos_sql.append(f"UPDATE candidato_inscricao SET PROVA_TITULO = 'T' WHERE ID_INSC = {candidato['id_insc']};")
                candidatos_titulos_para_sql.append(candidato)
            for candidato in selecionados_pcd:
                comandos_sql.append(f"UPDATE candidato_inscricao SET PROVA_TITULO = 'T' WHERE ID_INSC = {candidato['id_insc']};")
                candidatos_titulos_para_sql.append(candidato)
            comandos_sql.append("")
            
            print(f"  Títulos: {len(candidatos_titulos_para_sql)} candidatos")
        
        comandos_sql.append("")
    
    temp_dir = tempfile.gettempdir()
    nome_arquivo = f"exportacao_candidatos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"
    caminho = os.path.join(temp_dir, nome_arquivo)
    
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write('\n'.join(comandos_sql))
    
    print(f"Arquivo SQL salvo em: {caminho}")
    return caminho, None


# =========================================================
# VIEW PRINCIPAL
# =========================================================

def candidatos_pratica_titulos_view(page, conn, set_content, titulo_concurso_recebido):
    
    # =========================================================
    # EXTRAIR ID DO CONCURSO CORRETAMENTE
    # =========================================================
    
    id_concurso = extrair_id_concurso(titulo_concurso_recebido)
    
    if not id_concurso:
        print(f"⚠️ Não foi possível extrair ID de: '{titulo_concurso_recebido}'")
        id_concurso = buscar_id_concurso_fallback(conn)
        
        if id_concurso:
            print(f"✅ ID encontrado no banco: {id_concurso}")
        else:
            print("❌ Nenhum concurso encontrado no banco!")
            id_concurso = "182"
    
    nome_concurso = extrair_nome_concurso(titulo_concurso_recebido)
    titulo_completo = f"{id_concurso} - {nome_concurso}"
    
    print(f"\n📌 DEBUG - Título recebido: {titulo_concurso_recebido}")
    print(f"📌 DEBUG - ID extraído/definido: {id_concurso}")
    print(f"📌 DEBUG - Título completo: {titulo_completo}")
    
    # =========================================================
    # OBTER CONFIGURAÇÕES DO CONCURSO DO BANCO
    # =========================================================
    ponto_corte_padrao, multiplicador_padrao = obter_configuracoes_concurso(conn, id_concurso)
    print(f"📌 Configurações carregadas - Ponto de Corte: {ponto_corte_padrao}, Multiplicador: {multiplicador_padrao}x")
    
    # =========================================================
    # VARIÁVEIS DE ESTADO
    # =========================================================
    cargos_selecionados = []
    cargos_lista = []
    checkboxes = []
    tipo_exportacao = "AMBOS"
    
    # =========================================================
    # FUNÇÕES DE DIÁLOGO
    # =========================================================
    
    def fechar_overlay(overlay):
        if overlay in page.overlay:
            page.overlay.remove(overlay)
            page.update()
    
    def mostrar_dialogo_confirmacao(titulo, mensagem, cor_icone, cor_botao, ao_confirmar, detalhes=None):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        icon_color = ft.Colors.BLUE_400
        if cor_icone == ft.Icons.WARNING:
            icon_color = ft.Colors.ORANGE_400
        elif cor_icone == ft.Icons.CHECK_CIRCLE:
            icon_color = ft.Colors.GREEN_400
        
        conteudo = ft.Column([
            ft.Row([ft.Icon(cor_icone, size=40, color=icon_color), 
                   ft.Text(titulo, size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                   spacing=15, alignment=ft.MainAxisAlignment.CENTER),
            ft.Divider(color=ft.Colors.GREY_800),
            ft.Text(mensagem, size=14, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
        ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        
        if detalhes:
            conteudo.controls.append(ft.Divider(color=ft.Colors.GREY_800))
            if isinstance(detalhes, ft.Column):
                conteudo.controls.append(detalhes)
            else:
                conteudo.controls.append(ft.Text(detalhes, size=13, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER))
        
        conteudo.controls.append(ft.Container(height=20))
        
        if cor_botao == "OK":
            conteudo.controls.append(
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                  bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, 
                                  style=ft.ButtonStyle(padding=15), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15)
            )
        else:
            conteudo.controls.append(
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container),
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=15), expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar_overlay(overlay_container), ao_confirmar()],
                                   bgcolor=cor_botao, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=15), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=20)
            )
        
        dialog_card = ft.Container(
            width=550,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=conteudo,
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([dialog_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def mostrar_mensagem_aviso(mensagem):
        mostrar_dialogo_confirmacao(
            titulo="ATENÇÃO",
            mensagem=mensagem,
            cor_icone=ft.Icons.WARNING,
            cor_botao="OK",
            ao_confirmar=lambda: None
        )
    
    def validar_cargos_selecionados():
        if not cargos_selecionados:
            mostrar_mensagem_aviso("⚠️ Nenhum cargo selecionado.\n\nPor favor, selecione pelo menos um cargo antes de continuar.")
            return False
        return True
    
    def confirmar_marcacao():
        try:
            # Usar valores do banco de dados
            multiplicador_valor = multiplicador_padrao
            ponto_corte_valor = ponto_corte_padrao
        except:
            multiplicador_valor = 3
            ponto_corte_valor = 0
        
        try:
            total_marcados = 0
            
            for cargo in cargos_selecionados:
                candidatos = buscar_candidatos_por_cargo(conn, id_concurso, cargo['id_curso'], ponto_corte_valor)
                
                candidatos_comuns = [c for c in candidatos if not c['pcd']]
                candidatos_pcd = [c for c in candidatos if c['pcd']]
                
                candidatos_comuns_ordenados = sorted(candidatos_comuns, key=lambda x: x['nota_total'], reverse=True)
                candidatos_pcd_ordenados = sorted(candidatos_pcd, key=lambda x: x['nota_total'], reverse=True)
                
                selecionados_comuns = candidatos_comuns_ordenados[:cargo['num_vagas'] * multiplicador_valor]
                selecionados_pcd = candidatos_pcd_ordenados[:cargo['cota_inclusao'] * multiplicador_valor] if cargo['cota_inclusao'] > 0 else []
                
                for candidato in selecionados_comuns:
                    if atualizar_candidato_prova(conn, candidato['id_insc'], cargo['pratica'], cargo['titulos']):
                        total_marcados += 1
                
                for candidato in selecionados_pcd:
                    if atualizar_candidato_prova(conn, candidato['id_insc'], cargo['pratica'], cargo['titulos']):
                        total_marcados += 1
            
            mostrar_mensagem_aviso(f"✅ {total_marcados} candidatos selecionados com sucesso!\n\nPonto de corte: {ponto_corte_valor} pontos\nMultiplicador: {multiplicador_valor}x")
            
        except Exception as e:
            print(f"Erro na marcação: {e}")
            mostrar_mensagem_aviso(f"Erro ao selecionar candidatos: {str(e)[:50]}")
    
    def confirmar_limpeza():
        try:
            total_limpos = 0
            
            for cargo in cargos_selecionados:
                limpos = limpar_todos_candidatos_por_cargo(conn, id_concurso, cargo['id_curso'], cargo['pratica'], cargo['titulos'])
                total_limpos += limpos
            
            if total_limpos > 0:
                mostrar_mensagem_aviso(
                    f"✅ Limpeza realizada com sucesso!\n\n"
                    f"• PROVA_PRATICA e PROVA_TITULO foram removidos\n"
                    f"• NOTAPRATICA e NOTATITULOS foram zerados\n"
                    f"Total de cargos processados: {len(cargos_selecionados)}"
                )
            else:
                mostrar_mensagem_aviso("Nenhum candidato tinha seleção para remover.")
            
        except Exception as e:
            print(f"Erro na limpeza: {e}")
            mostrar_mensagem_aviso(f"Erro ao limpar seleção: {str(e)[:50]}")
        
    def mostrar_previa_selecao():
        if not validar_cargos_selecionados():
            return
        
        try:
            # Usar valores do banco de dados
            multiplicador_valor = multiplicador_padrao
            ponto_corte_valor = ponto_corte_padrao
        except:
            multiplicador_valor = 3
            ponto_corte_valor = 0
        
        total_candidatos = 0
        cargos_detalhes = []
        
        for cargo in cargos_selecionados:
            candidatos = buscar_candidatos_por_cargo(conn, id_concurso, cargo['id_curso'], ponto_corte_valor)
            candidatos_comuns = [c for c in candidatos if not c['pcd']]
            candidatos_pcd = [c for c in candidatos if c['pcd']]
            
            chamados_comuns = min(cargo['num_vagas'] * multiplicador_valor, len(candidatos_comuns))
            chamados_pcd = min(cargo['cota_inclusao'] * multiplicador_valor, len(candidatos_pcd)) if cargo['cota_inclusao'] > 0 else 0
            
            total_cargo = chamados_comuns + chamados_pcd
            total_candidatos += total_cargo
            
            if total_cargo > 0:
                cargos_detalhes.append({'nome': cargo['curso'], 'chamados': total_cargo})
        
        detalhes_container = ft.Column(spacing=8, height=200, scroll=ft.ScrollMode.AUTO)
        for cargo in cargos_detalhes:
            detalhes_container.controls.append(
                ft.Container(
                    content=ft.Row([
                        ft.Text(f"• {cargo['nome'][:40]}", size=12, color=ft.Colors.GREY_300, expand=True),
                        ft.Text(f"{cargo['chamados']} candidatos", size=12, color=ft.Colors.GREEN_400, weight=ft.FontWeight.BOLD),
                    ], spacing=10),
                    padding=ft.padding.symmetric(vertical=3),
                )
            )
        
        texto_multiplicador = f"Multiplicador: {multiplicador_valor}x (configurado no banco)"
        mensagem = f"{texto_multiplicador}\nPonto de corte: {ponto_corte_valor} pontos\n\nTotal de candidatos que serão selecionados: {total_candidatos}"
        
        mostrar_dialogo_confirmacao(
            titulo="CONFIRMAR SELEÇÃO",
            mensagem=mensagem,
            cor_icone=ft.Icons.CHECK_CIRCLE,
            cor_botao=ft.Colors.GREEN_400,
            ao_confirmar=confirmar_marcacao,
            detalhes=detalhes_container if cargos_detalhes else None
        )
    
    def mostrar_previa_limpeza():
        if not validar_cargos_selecionados():
            return
        
        total_candidatos = 0
        for cargo in cargos_selecionados:
            candidatos = buscar_candidatos_por_cargo(conn, id_concurso, cargo['id_curso'], 0)
            total_candidatos += len(candidatos)
        
        mensagem = f"Total de candidatos que serão afetados: {total_candidatos}\n\n"
        mensagem += "A limpeza irá:\n"
        mensagem += "• Remover as marcações PROVA_PRATICA e PROVA_TITULO\n"
        mensagem += "• Zerar as notas NOTAPRATICA e NOTATITULOS\n\n"
        mensagem += "Tem certeza que deseja continuar?"
        
        mostrar_dialogo_confirmacao(
            titulo="CONFIRMAR LIMPEZA",
            mensagem=mensagem,
            cor_icone=ft.Icons.WARNING,
            cor_botao=ft.Colors.RED_400,
            ao_confirmar=confirmar_limpeza
        )
    
    def carregar_cargos():
        try:
            cargos = listar_cargos_com_provas_adicionais(conn, id_concurso)
            return cargos if cargos else []
        except Exception as e:
            print(f"Erro ao carregar cargos: {e}")
            mostrar_mensagem_aviso(f"Erro ao carregar cargos: {str(e)[:50]}")
            return []
    
    def marcar_todos_cargos(e):
        selecionar_todos = btn_selecionar_todos.value
        
        for checkbox in checkboxes:
            checkbox.value = selecionar_todos
            checkbox.update()
        
        cargos_selecionados.clear()
        if selecionar_todos:
            cargos_selecionados.extend(cargos_lista)
        
        atualizar_contador_selecao()
    
    def toggle_cargo(cargo, checkbox_ref):
        if checkbox_ref.value:
            if cargo not in cargos_selecionados:
                cargos_selecionados.append(cargo)
        else:
            if cargo in cargos_selecionados:
                cargos_selecionados.remove(cargo)
        
        if len(cargos_selecionados) == len(cargos_lista) and cargos_lista:
            btn_selecionar_todos.value = True
        else:
            btn_selecionar_todos.value = False
        btn_selecionar_todos.update()
        
        atualizar_contador_selecao()
    
    def atualizar_contador_selecao():
        if len(cargos_selecionados) > 0:
            texto_selecao.value = f"{len(cargos_selecionados)} cargo(s) selecionado(s)"
            texto_selecao.color = ft.Colors.BLUE_400
        else:
            texto_selecao.value = "Nenhum cargo selecionado"
            texto_selecao.color = ft.Colors.GREY_400
        texto_selecao.update()
    
    def on_tipo_exportacao_change(e):
        nonlocal tipo_exportacao
        tipo_exportacao = e.control.value
        print(f"Tipo de exportação alterado para: {tipo_exportacao}")
    
    def executar_exportacao(tipo):
        print(f"Iniciando exportação do tipo: {tipo}")
        print(f"Cargos selecionados: {len(cargos_selecionados)}")
        
        if not validar_cargos_selecionados():
            return
        
        # Usar valores do banco de dados
        multiplicador_valor = multiplicador_padrao
        ponto_corte_valor = ponto_corte_padrao
        
        print(f"Multiplicador: {multiplicador_valor}, Ponto de corte: {ponto_corte_valor}, Tipo exportação: {tipo_exportacao}")
        
        def executar():
            if tipo == "excel":
                caminho, erro = gerar_arquivo_excel(conn, id_concurso, titulo_completo, cargos_selecionados, multiplicador_valor, tipo_exportacao, ponto_corte_valor)
                if erro:
                    print(f"Erro ao gerar Excel: {erro}")
                    mostrar_mensagem_aviso(erro)
                else:
                    print(f"Excel gerado em: {caminho}")
                    os.startfile(caminho)
                    mostrar_mensagem_aviso(f"✅ Arquivo Excel gerado com sucesso!")
            elif tipo == "sql":
                caminho, erro = gerar_arquivo_sql(conn, id_concurso, titulo_completo, cargos_selecionados, multiplicador_valor, tipo_exportacao, ponto_corte_valor)
                if erro:
                    print(f"Erro ao gerar SQL: {erro}")
                    mostrar_mensagem_aviso(erro)
                else:
                    print(f"SQL gerado em: {caminho}")
                    os.startfile(caminho)
                    mostrar_mensagem_aviso(f"✅ Arquivo SQL gerado com sucesso!")
        
        executar()
    
    # =========================================================
    # CARREGAR DADOS INICIAIS
    # =========================================================
    cargos_lista = carregar_cargos()
    print(f"Cargos carregados: {len(cargos_lista)}")
    
    # =========================================================
    # LAYOUT DA TELA
    # =========================================================
    
    titulo_tela = ft.Text("SELEÇÃO E EXPORTAÇÃO - PRÁTICA/TÍTULOS", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # REMOVIDOS: multiplicador_field e ponto_corte_field
    # Agora os valores são exibidos apenas como texto informativo
    
    btn_selecionar_todos = ft.Checkbox(
        label="SELECIONAR TODOS OS CARGOS",
        value=False,
        on_change=marcar_todos_cargos,
    )
    
    texto_selecao = ft.Text("Nenhum cargo selecionado", size=12, color=ft.Colors.GREY_400)
    
    tabela_cargos = ft.Column(spacing=5, scroll=ft.ScrollMode.AUTO, height=300)
    
    if cargos_lista:
        tabela_cargos.controls.append(
            ft.Container(
                content=ft.Row([
                    ft.Container(width=30),
                    ft.Text("CARGO", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, expand=True),
                    ft.Text("NÍVEL", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, width=100),
                    ft.Text("VAGAS", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, width=80),
                    ft.Text("COTA PCD", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, width=80),
                    ft.Text("PRÁTICA", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, width=80),
                    ft.Text("TÍTULOS", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, width=80),
                ], spacing=10),
                padding=ft.padding.all(10),
                bgcolor="#2A2A3E",
                border_radius=5,
            )
        )
        
        for idx, cargo in enumerate(cargos_lista):
            checkbox = ft.Checkbox(value=False)
            checkboxes.append(checkbox)
            checkbox.on_change = lambda e, c=cargo, cb=checkbox: toggle_cargo(c, cb)
            
            linha = ft.Container(
                content=ft.Row([
                    checkbox,
                    ft.Text(cargo['curso'], size=12, color=ft.Colors.WHITE, expand=True),
                    ft.Text(cargo['nivel'], size=12, color=ft.Colors.GREY_400, width=100),
                    ft.Text(str(cargo['num_vagas']), size=12, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD, width=80),
                    ft.Text(str(cargo['cota_inclusao']), size=12, color=ft.Colors.GREEN_400, width=80),
                    ft.Text("✓" if cargo['pratica'] else "✗", size=14, color=ft.Colors.GREEN_400 if cargo['pratica'] else ft.Colors.RED_400, width=80),
                    ft.Text("✓" if cargo['titulos'] else "✗", size=14, color=ft.Colors.GREEN_400 if cargo['titulos'] else ft.Colors.RED_400, width=80),
                ], spacing=10, alignment=ft.MainAxisAlignment.START),
                padding=ft.padding.all(8),
                bgcolor="#1E1E2E" if idx % 2 == 0 else "#252536",
                border_radius=5,
            )
            tabela_cargos.controls.append(linha)
    
    btn_selecionar = ft.FilledButton(
        "SELECIONAR CANDIDATOS",
        icon=ft.Icons.CHECK_CIRCLE,
        bgcolor=ft.Colors.GREEN_400,
        color=ft.Colors.WHITE,
        on_click=lambda e: mostrar_previa_selecao(),
        width=240,
    )
    
    btn_limpar = ft.OutlinedButton(
        "LIMPAR SELEÇÃO",
        icon=ft.Icons.CLEAR,
        on_click=lambda e: mostrar_previa_limpeza(),
        style=ft.ButtonStyle(color=ft.Colors.RED_400, side=ft.BorderSide(1, ft.Colors.RED_400)),
        width=220,
    )
    
    btn_excel = ft.FilledButton(
        "EXPORTAR EXCEL",
        icon=ft.Icons.TABLE_CHART,
        bgcolor=ft.Colors.BLUE_400,
        color=ft.Colors.WHITE,
        on_click=lambda e: executar_exportacao("excel"),
        width=220,
    )
    
    btn_sql = ft.OutlinedButton(
        "EXPORTAR SQL",
        icon=ft.Icons.CODE,
        on_click=lambda e: executar_exportacao("sql"),
        style=ft.ButtonStyle(color=ft.Colors.CYAN_400, side=ft.BorderSide(1, ft.Colors.CYAN_400)),
        width=220,
    )
    
    radio_group = ft.RadioGroup(
        value="AMBOS",
        on_change=on_tipo_exportacao_change,
        content=ft.Row([
            ft.Radio(value="PRATICA", label="Apenas Prova Prática"),
            ft.Radio(value="TITULOS", label="Apenas Títulos"),
            ft.Radio(value="AMBOS", label="Ambos (Prática e Títulos)"),
        ], spacing=20),
    )
    
    instrucoes_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), ft.Text("INSTRUÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "1. Selecione os cargos que possuem prova prática e/ou títulos\n"
                    "2. O multiplicador de vagas é configurado no banco de dados\n"
                    "3. O ponto de corte é configurado no banco de dados\n"
                    "4. Escolha o tipo de exportação (Prática, Títulos ou Ambos)\n"
                    "5. Clique em 'SELECIONAR CANDIDATOS' para marcar os candidatos\n"
                    "6. Ou clique em 'EXPORTAR EXCEL/SQL' para gerar os arquivos\n"
                    "7. A seleção respeita a ordem de classificação (maior nota)\n"
                    "8. Apenas candidatos CLASSIFICADOS e com NOTA >= ponto de corte são considerados",
                    size=12,
                    color=ft.Colors.GREY_400,
                ),
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
        ),
    )
    
    # Card de configuração com valores do banco (apenas leitura)
    config_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.SETTINGS, size=20, color=ft.Colors.PURPLE_400), ft.Text("CONFIGURAÇÃO (BANCO DE DADOS)", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Icon(ft.Icons.INFO, size=16, color=ft.Colors.BLUE_400),
                    ft.Text(f"Multiplicador de Vagas: {multiplicador_padrao}x", size=13, color=ft.Colors.GREY_400),
                ], spacing=10),
                ft.Row([
                    ft.Icon(ft.Icons.INFO, size=16, color=ft.Colors.BLUE_400),
                    ft.Text(f"Ponto de Corte (nota mínima): {ponto_corte_padrao} pontos", size=13, color=ft.Colors.GREY_400),
                ], spacing=10),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([btn_selecionar_todos]),
                ft.Text("Cargos Disponíveis:", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                tabela_cargos,
                texto_selecao,
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
        ),
    )
    
    botoes_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.PLAY_ARROW, size=20, color=ft.Colors.GREEN_400), ft.Text("AÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([btn_selecionar, btn_limpar], alignment=ft.MainAxisAlignment.CENTER, spacing=20),
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
        ),
    )
    
    export_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.DOWNLOAD, size=20, color=ft.Colors.GREEN_400), ft.Text("EXPORTAÇÃO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Tipo de Exportação:", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                radio_group,
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([btn_excel, btn_sql], alignment=ft.MainAxisAlignment.CENTER, spacing=20),
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
        ),
    )
    
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.SYNC, size=40, color=ft.Colors.CYAN_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_completo}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            instrucoes_card,
            ft.Container(height=20),
            config_card,
            ft.Container(height=20),
            botoes_card,
            ft.Container(height=20),
            export_card,
            ft.Container(height=30),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    
    return ft.Container(
        content=conteudo_principal,
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )