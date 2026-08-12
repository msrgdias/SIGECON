# views/integracao/importar_candidatos_cargos.py
import flet as ft
from services.importacao_service import (
    processar_arquivo_cargos,
    processar_arquivo_candidatos,
    limpar_todos_cargos,
    limpar_todos_candidatos
)
import threading
import os
import tkinter as tk
from tkinter import filedialog


def importar_candidatos_cargos_view(page: ft.Page, conn, set_content, titulo_concurso):
    """Função principal que cria a view de importação"""
    
    id_concurso = titulo_concurso.split(' - ')[0] if ' - ' in titulo_concurso else titulo_concurso
    processando = False
    
    # Barra de progresso
    progress_bar = ft.ProgressBar(width=500, height=8, visible=False, color=ft.Colors.BLUE_400, bgcolor=ft.Colors.GREY_800)
    progress_text = ft.Text("", size=12, color=ft.Colors.BLUE_400)
    progress_percent = ft.Text("0%", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
    
    progress_container = ft.Container(
        content=ft.Column([
            ft.Row([progress_bar, progress_percent], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            progress_text,
        ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        visible=False,
        padding=20,
        bgcolor="#2A2A3E",
        border_radius=10,
    )
    
    # Caminhos dos arquivos
    txt_cargos_path = ft.Text("", size=12, color=ft.Colors.GREY_500)
    txt_candidatos_path = ft.Text("", size=12, color=ft.Colors.GREY_500)
    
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
            width=450,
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
            width=450,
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
    
    def mostrar_confirmacao_limpeza(tipo, acao):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), 
                       ft.Text("CONFIRMAR LIMPEZA", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Tem certeza que deseja remover TODOS os {tipo}?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text("Esta ação não pode ser desfeita.", size=11, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), 
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), 
                                     expand=True),
                    ft.FilledButton("LIMPAR", on_click=lambda ev: [fechar_overlay(overlay_container), acao()], 
                                   bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, 
                                   style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def limpar_cargos():
        def limpar():
            total = limpar_todos_cargos(conn, id_concurso)
            mostrar_mensagem_sucesso(f"{total} cargos removidos com sucesso!")
        
        mostrar_confirmacao_limpeza("cargos", limpar)
    
    def limpar_candidatos():
        def limpar():
            total = limpar_todos_candidatos(conn, id_concurso)
            mostrar_mensagem_sucesso(f"{total} candidatos removidos com sucesso!")
        
        mostrar_confirmacao_limpeza("candidatos", limpar)
    
    # =========================================================
    # SELECIONAR ARQUIVO COM TKINTER
    # =========================================================
    def escolher_arquivo_tkinter(tipo):
        """Abre diálogo de seleção de arquivo usando tkinter em uma thread separada"""
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        
        caminho = filedialog.askopenfilename(
            title=f"Selecione o arquivo de {tipo}",
            filetypes=[("Arquivos de texto", "*.txt"), ("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")]
        )
        
        root.destroy()
        
        # Atualizar a interface com o caminho selecionado
        def atualizar_interface():
            if caminho:
                if tipo == "CARGOS":
                    txt_cargos_path.value = caminho
                    txt_cargos_path.update()
                else:
                    txt_candidatos_path.value = caminho
                    txt_candidatos_path.update()
                mostrar_mensagem_sucesso(f"Arquivo selecionado: {os.path.basename(caminho)}")
        
        page.run_thread(atualizar_interface)
    
    def escolher_arquivo_cargos(e):
        threading.Thread(target=escolher_arquivo_tkinter, args=("CARGOS",), daemon=True).start()
    
    def escolher_arquivo_candidatos(e):
        threading.Thread(target=escolher_arquivo_tkinter, args=("CANDIDATOS",), daemon=True).start()
    
    def executar_importacao(tipo):
        nonlocal processando
        
        if processando:
            mostrar_mensagem_aviso("Processamento já em andamento!")
            return
        
        if tipo == "cargos":
            caminho = txt_cargos_path.value
            if not caminho or not os.path.exists(caminho):
                mostrar_mensagem_aviso("Selecione um arquivo de cargos válido!")
                return
        else:
            caminho = txt_candidatos_path.value
            if not caminho or not os.path.exists(caminho):
                mostrar_mensagem_aviso("Selecione um arquivo de candidatos válido!")
                return
        
        processando = True
        progress_container.visible = True
        progress_bar.value = 0
        progress_percent.value = "0%"
        progress_text.value = f"⏳ Importando {tipo}..."
        page.update()
        
        def importar():
            try:
                def callback(percentual, mensagem):
                    progress_bar.value = percentual / 100
                    progress_percent.value = f"{percentual:.0f}%"
                    progress_text.value = mensagem
                    page.update()
                
                if tipo == "cargos":
                    sucesso, mensagem, total = processar_arquivo_cargos(conn, caminho, id_concurso, callback)
                else:
                    sucesso, mensagem, total = processar_arquivo_candidatos(conn, caminho, id_concurso, callback)
                
                def finalizar():
                    nonlocal processando
                    progress_container.visible = False
                    processando = False
                    
                    if sucesso:
                        mostrar_mensagem_sucesso(f"✅ Importação concluída!\n{mensagem}")
                    else:
                        mostrar_mensagem_aviso(f"❌ Erro na importação!\n{mensagem}")
                    page.update()
                
                page.run_thread(finalizar)
                
            except Exception as e:
                def tratar_erro():
                    nonlocal processando
                    progress_container.visible = False
                    processando = False
                    mostrar_mensagem_aviso(f"Erro: {str(e)}")
                    page.update()
                
                page.run_thread(tratar_erro)
        
        threading.Thread(target=importar, daemon=True).start()
    
    # Título
    titulo_tela = ft.Text("IMPORTAÇÃO DE CANDIDATOS/CARGOS", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Card de instruções
    instrucoes_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("INSTRUÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "📋 FORMATO SQL ACEITO:\n"
                    "   Arquivos com linhas no formato (valor1, valor2, ...);\n\n"
                    "📋 FORMATO CSV ACEITO (separador ;):\n"
                    "   CARGOS: CODIGO;CURSO;NIVEL;NUMERO_VAGAS\n"
                    "   CANDIDATOS: ID_INSC;NOME;CPF;ID_CURSO\n\n"
                    "⚠️ Importe os CARGOS primeiro, depois os CANDIDATOS.",
                    size=12,
                    color=ft.Colors.GREY_400,
                ),
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
    )
    
    # Card de importação de cargos
    cargos_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WORK, size=20, color=ft.Colors.GREEN_400), 
                       ft.Text("IMPORTAR CARGOS", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.OutlinedButton("SELECIONAR ARQUIVO", icon=ft.Icons.FOLDER_OPEN, on_click=escolher_arquivo_cargos),
                    ft.FilledButton("IMPORTAR", icon=ft.Icons.UPLOAD, bgcolor=ft.Colors.GREEN_400, 
                                   color=ft.Colors.WHITE, on_click=lambda e: executar_importacao("cargos")),
                    ft.OutlinedButton("LIMPAR TUDO", icon=ft.Icons.DELETE, on_click=lambda e: limpar_cargos(),
                                     style=ft.ButtonStyle(color=ft.Colors.RED_400, side=ft.BorderSide(1, ft.Colors.RED_400))),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15, wrap=True),
                ft.Divider(color=ft.Colors.GREY_800),
                txt_cargos_path,
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
    )
    
    # Card de importação de candidatos
    candidatos_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.PERSON, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("IMPORTAR CANDIDATOS", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.OutlinedButton("SELECIONAR ARQUIVO", icon=ft.Icons.FOLDER_OPEN, on_click=escolher_arquivo_candidatos),
                    ft.FilledButton("IMPORTAR", icon=ft.Icons.UPLOAD, bgcolor=ft.Colors.BLUE_400, 
                                   color=ft.Colors.WHITE, on_click=lambda e: executar_importacao("candidatos")),
                    ft.OutlinedButton("LIMPAR TUDO", icon=ft.Icons.DELETE, on_click=lambda e: limpar_candidatos(),
                                     style=ft.ButtonStyle(color=ft.Colors.RED_400, side=ft.BorderSide(1, ft.Colors.RED_400))),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15, wrap=True),
                ft.Divider(color=ft.Colors.GREY_800),
                txt_candidatos_path,
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
    )
    
    # Card de progresso
    progress_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.HOURGLASS_EMPTY, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("PROCESSAMENTO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                progress_container,
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
        visible=True,
    )
    
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.CLOUD_DOWNLOAD, size=40, color=ft.Colors.CYAN_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            instrucoes_card,
            ft.Container(height=20),
            cargos_card,
            ft.Container(height=20),
            candidatos_card,
            ft.Container(height=20),
            progress_card,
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