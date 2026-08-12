# views/relatorio/geracao_arquivo_xls.py
import flet as ft
import os
import tempfile
from datetime import datetime
import re
from services.geracao_arquivo_xls_service import gerar_xls_dados_pessoais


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


def buscar_descricao_concurso(conn, id_concurso):
    """Busca a descrição do concurso no banco de dados"""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT DESCRICAO FROM CONCURSO WHERE ID_CONCURSO = ?", (id_concurso,))
        resultado = cursor.fetchone()
        if resultado:
            return resultado[0]
    except Exception as e:
        print(f"Erro ao buscar DESCRICAO: {e}")
        try:
            cursor.execute("SELECT NOME_CONCURSO FROM CONCURSO WHERE ID_CONCURSO = ?", (id_concurso,))
            resultado = cursor.fetchone()
            if resultado:
                return resultado[0]
        except Exception as e2:
            print(f"Erro ao buscar NOME_CONCURSO: {e2}")
    return None


def geracao_arquivo_xls_view(page: ft.Page, conn, set_content, titulo_concurso_recebido):
    
    # Extrair ID do concurso
    id_concurso = extrair_id_concurso(titulo_concurso_recebido)
    
    if not id_concurso:
        print(f"⚠️ Não foi possível extrair ID de: '{titulo_concurso_recebido}'")
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO ORDER BY ID_CONCURSO")
            resultado = cursor.fetchone()
            if resultado:
                id_concurso = str(resultado[0])
                print(f"✅ ID encontrado no banco: {id_concurso}")
            else:
                id_concurso = "181"
        except Exception as e:
            print(f"Erro ao buscar ID: {e}")
            id_concurso = "181"
    
    nome_concurso = buscar_descricao_concurso(conn, id_concurso)
    
    if not nome_concurso:
        if ' - ' in titulo_concurso_recebido:
            nome_concurso = titulo_concurso_recebido.split(' - ')[1]
        else:
            nome_concurso = titulo_concurso_recebido
    
    print(f"📌 ID do concurso: {id_concurso}")
    print(f"📌 Nome do concurso: {nome_concurso}")
    
    # =========================================================
    # COMPONENTES DA INTERFACE
    # =========================================================
    status_text = ft.Text("", size=13)
    
    def fechar_overlay(overlay):
        if overlay in page.overlay:
            page.overlay.remove(overlay)
            page.update()
    
    def mostrar_mensagem_aviso(mensagem):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=400,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), 
                       ft.Text("ATENÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                   bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def mostrar_mensagem_sucesso(mensagem):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=400,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=32, color=ft.Colors.GREEN_400), 
                       ft.Text("SUCESSO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                   bgcolor=ft.Colors.GREEN_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def mostrar_mensagem_erro(mensagem):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=400,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.ERROR, size=32, color=ft.Colors.RED_400), 
                       ft.Text("ERRO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                   bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def mostrar_confirmacao_xls(e):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=550,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=32, color=ft.Colors.BLUE_400), 
                       ft.Text("CONFIRMAR GERAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Concurso: {nome_concurso}", size=13, color=ft.Colors.WHITE),
                ft.Container(height=10),
                ft.Text(
                    "Deseja gerar a planilha XLS com Dados Pessoais para convocação?",
                    size=11,
                    color=ft.Colors.WHITE,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), 
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), 
                                     expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: confirmar_xls(overlay_container), 
                                   bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, 
                                   style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def confirmar_xls(overlay):
        fechar_overlay(overlay)
        
        try:
            temp_dir = tempfile.gettempdir()
            nome_limpo = nome_concurso.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
            nome_arquivo = f"dados_pessoais_{nome_limpo[:50]}.xlsx"
            caminho_xls = os.path.join(temp_dir, nome_arquivo)
            print(f"Caminho do XLS: {caminho_xls}")
            
            titulo_completo = f"{id_concurso} - {nome_concurso}"
            sucesso, mensagem = gerar_xls_dados_pessoais(conn, titulo_completo, caminho_xls)
            
            if sucesso and os.path.exists(caminho_xls):
                mostrar_mensagem_sucesso(f"✅ {mensagem}\n\nO arquivo será aberto automaticamente.")
                os.startfile(caminho_xls)
            else:
                mostrar_mensagem_erro(f"❌ {mensagem}")
            
        except Exception as ex:
            print(f"Erro: {str(ex)}")
            import traceback
            traceback.print_exc()
            mostrar_mensagem_erro(f"Erro ao gerar arquivo: {str(ex)[:100]}")
    
    # =========================================================
    # INTERFACE
    # =========================================================
    titulo_tela = ft.Text("PLANILHA XLS (RESULTADOS)", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Card de instruções
    instrucoes_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("INFORMAÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "📋 PLANILHA XLS - RESULTADOS\n\n"
                    "Gera uma planilha completa com todos os dados dos candidatos para convocação.",
                    size=12,
                    color=ft.Colors.GREY_400,
                    text_align=ft.TextAlign.CENTER,
                ),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
    )
    
    # Card de ações
    acoes_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.TABLE_CHART, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("GERAR PLANILHA XLS", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.FilledButton(
                        "GERAR XLS",
                        icon=ft.Icons.TABLE_CHART,
                        bgcolor=ft.Colors.BLUE_400,
                        color=ft.Colors.WHITE,
                        on_click=mostrar_confirmacao_xls,
                        width=200,
                        height=45,
                    ),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=20, wrap=True),
                ft.Container(height=10),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
    )
    
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.TABLE_CHART, size=40, color=ft.Colors.BLUE_400), titulo_tela], 
                   alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {nome_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            instrucoes_card,
            ft.Container(height=20),
            acoes_card,
            ft.Container(height=15),
            ft.Container(content=status_text, padding=10),
            ft.Container(height=20),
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