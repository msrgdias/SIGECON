import flet as ft
from services.prova_service import (
    listar_provas,
    listar_niveis_provas,
    salvar_prova,
    excluir_prova,
    buscar_prova
)
from functools import partial

def provas_view(page, conn, set_content, titulo_concurso):
    """Tela de listagem de provas"""
    
    # Buscar ID do concurso atual
    cursor = conn.cursor()
    cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
    id_concurso = cursor.fetchone()[0]
    
    # Buscar todos os níveis
    niveis = listar_niveis_provas(conn, id_concurso)
    
    # Container para lista de provas
    lista_provas = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO)
    
    # Estado do filtro
    filtro_atual = "TODOS"
    
    def mostrar_erro(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"❌ {mensagem}"), bgcolor=ft.Colors.RED_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def mostrar_sucesso(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"✓ {mensagem}"), bgcolor=ft.Colors.GREEN_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def abrir_nova_prova(e):
        """Abre a tela de nova prova"""
        from views.cadastro.prova_form import prova_form_view
        set_content(prova_form_view(page, conn, set_content, titulo_concurso, id_concurso))
    
    def abrir_editar_prova(e, id_prova):
        """Abre a tela de edição de prova"""
        from views.cadastro.prova_form import prova_form_view
        set_content(prova_form_view(page, conn, set_content, titulo_concurso, id_concurso, id_prova))
    
    def excluir_prova_confirmar(e, id_prova, nome_prova):
        """Confirma exclusão da prova - mesmo padrão dos Setores"""
        
        print(f"=== CLIQUE EXCLUIR PROVA ===")
        print(f"ID Prova: {id_prova}, Nome: {nome_prova}")
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        mensagem = f"TEM CERTEZA QUE DESEJA EXCLUIR A PROVA '{nome_prova}'?"
        
        confirm_card = ft.Container(
            width=420,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), ft.Text("CONFIRMAR EXCLUSÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=25),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda e: fechar_overlay(), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("EXCLUIR", on_click=lambda e: confirmar_exclusao(), bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        def fechar_overlay():
            page.overlay.remove(overlay_container)
            page.update()
        
        def confirmar_exclusao():
            resultado = excluir_prova(conn, id_prova, id_concurso)
            fechar_overlay()
            filtrar_provas()
            if resultado:
                msg = f"✓ PROVA '{nome_prova}' EXCLUÍDA COM SUCESSO!"
                page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor=ft.Colors.GREEN_700, duration=4000)
            else:
                msg = f"⚠️ PROVA '{nome_prova}' NÃO ENCONTRADA OU JÁ FOI EXCLUÍDA!"
                page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor=ft.Colors.ORANGE_700, duration=3000)
            page.snack_bar.open = True
            page.update()
        
        page.overlay.append(overlay_container)
        page.update()
    
    def aplicar_filtro(e):
        nonlocal filtro_atual
        filtro_atual = filtro_dropdown.value
        filtrar_provas()
    
    def filtrar_provas():
        provas = listar_provas(conn, id_concurso)
        lista_provas.controls.clear()
        
        provas_filtradas = [p for p in provas if filtro_atual == "TODOS" or p[7] == filtro_atual]
        
        if not provas_filtradas:
            lista_provas.controls.append(ft.Container(
                content=ft.Text(f"Nenhuma prova encontrada", size=14, color=ft.Colors.ORANGE_400),
                padding=20,
            ))
            page.update()
            return
        
        for prova in provas_filtradas:
            id_prova, nome_prova, tipo, peso, qtd_questoes, inicial, final, nivel = prova
            
            card = ft.Card(
                elevation=2,
                content=ft.Container(
                    bgcolor="#1E1E2E",
                    border_radius=10,
                    padding=15,
                    content=ft.Row([
                        ft.Column([
                            ft.Text(nome_prova.upper(), size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            ft.Text(f"NÍVEL: {nivel} • TIPO: {tipo} • PESO: {peso}", size=11, color=ft.Colors.BLUE_400),
                            ft.Text(f"QUESTÕES: {inicial} a {final} (TOTAL: {qtd_questoes})", size=11, color=ft.Colors.GREY_400),
                        ], expand=True),
                        ft.Row([
                            ft.IconButton(icon=ft.Icons.EDIT, icon_color=ft.Colors.ORANGE_400, tooltip="Editar", on_click=lambda e, pid=id_prova: abrir_editar_prova(e, pid)),
                            ft.IconButton(icon=ft.Icons.DELETE, icon_color=ft.Colors.RED_400, tooltip="Excluir", on_click=lambda e, pid=id_prova, pnome=nome_prova: excluir_prova_confirmar(e, pid, pnome)),
                        ]),
                    ]),
                ),
            )
            lista_provas.controls.append(card)
        
        page.update()
    
    # Dropdown de filtro
    opcoes_filtro = [ft.dropdown.Option("TODOS", "📋 TODOS OS NÍVEIS")]
    for nivel in niveis:
        if nivel[0]:
            opcoes_filtro.append(ft.dropdown.Option(str(nivel[0]), f"📌 {nivel[0]}"))
    
    filtro_dropdown = ft.Dropdown(
        label="FILTRAR POR NÍVEL",
        options=opcoes_filtro,
        value="TODOS",
        width=300,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        border_radius=10,
    )
    
    btn_filtrar = ft.ElevatedButton("APLICAR FILTRO", icon=ft.Icons.FILTER_LIST, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, on_click=aplicar_filtro, width=180)
    btn_novo = ft.ElevatedButton("NOVA PROVA", icon=ft.Icons.ADD, bgcolor=ft.Colors.GREEN_400, color=ft.Colors.WHITE, on_click=abrir_nova_prova)
    
    # Carregar provas inicialmente
    filtrar_provas()
    
    def voltar():
        from views.dashboard import dashboard_view
        set_content(dashboard_view(page, conn, set_content, titulo_concurso))
    
    return ft.Container(
        content=ft.Column([
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.QUIZ, size=40, color=ft.Colors.BLUE_400), ft.Text("CADASTRO DE PROVAS", size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.FILTER_LIST, color=ft.Colors.BLUE_400), ft.Text("FILTRAR POR NÍVEL:", size=14, color=ft.Colors.WHITE), filtro_dropdown, btn_filtrar, ft.Container(expand=True), btn_novo], alignment=ft.MainAxisAlignment.CENTER, spacing=10),
            ft.Container(height=15),
            ft.Container(content=ft.Column([ft.Text("CONFIGURAÇÃO DAS PROVAS DO CONCURSO:", size=16, weight=ft.FontWeight.W_500, color=ft.Colors.BLUE_400), ft.Text("Cadastre as provas, seus pesos e faixas de questões", size=12, color=ft.Colors.GREY_500)], spacing=5), padding=ft.padding.only(left=20)),
            ft.Container(height=15),
            ft.Container(content=lista_provas, expand=True, padding=10, bgcolor="#0A0E14", border_radius=10),
            ft.Container(height=10),
            ft.Row([ft.ElevatedButton("VOLTAR AO DASHBOARD", icon=ft.Icons.ARROW_BACK, bgcolor=ft.Colors.GREY_800, color=ft.Colors.WHITE, on_click=lambda e: voltar(), width=250)], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=20),
        ], expand=True, scroll=ft.ScrollMode.AUTO),
        expand=True,
    )