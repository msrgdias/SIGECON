import flet as ft
from services.classificacao_service import (
    gerar_classificacao,
    limpar_classificacao,
    verificar_existencia_classificacao,
    obter_resumo_classificacao,
    obter_nota_corte  # NOVA IMPORTAÇÃO
)
from services.setor_service import obter_id_concurso_atual


def classificacao_view(page, conn, set_content, titulo_concurso):
    
    id_concurso = obter_id_concurso_atual(conn)
    status_text = ft.Text("", size=13)
    resumo_text = ft.Text("", size=12, color=ft.Colors.GREY_400)
    
    # Botões
    btn_classificar = ft.FilledButton(
        "GERAR CLASSIFICAÇÃO",
        icon=ft.Icons.ASSIGNMENT,
        bgcolor=ft.Colors.GREEN_400,
        color=ft.Colors.WHITE,
        width=220,
        height=45,
    )
    
    btn_limpar = ft.FilledButton(
        "LIMPAR CLASSIFICAÇÃO",
        icon=ft.Icons.DELETE,
        bgcolor=ft.Colors.RED_400,
        color=ft.Colors.WHITE,
        width=250,
        height=45,
    )
    
    # Elementos de loading
    loading_ring = ft.ProgressRing(visible=False, width=40, height=40, stroke_width=4, color=ft.Colors.BLUE_400)
    loading_text = ft.Text("", visible=False, size=12, color=ft.Colors.BLUE_400)
    
    # Função para obter a nota de corte atual (para exibição)
    def get_nota_corte_atual():
        try:
            return obter_nota_corte(conn, id_concurso)
        except:
            return 0
    
    def atualizar_resumo():
        try:
            existe = verificar_existencia_classificacao(conn, id_concurso)
            if existe:
                resumo = obter_resumo_classificacao(conn, id_concurso)
                resumo_text.value = f"📊 {resumo['total_registros']} registros | {resumo['total_candidatos']} candidatos | {resumo['total_cursos']} cursos | ✅ Aprovados: {resumo['aprovados']} | 📋 Classificados: {resumo['classificados']} | 👤 Presentes: {resumo['presentes']} | ❌ Ausentes: {resumo['ausentes']}"
                resumo_text.color = ft.Colors.GREEN_400
            else:
                resumo_text.value = "📊 Nenhuma classificação gerada ainda."
                resumo_text.color = ft.Colors.GREY_400
        except Exception as e:
            print(f"Erro ao atualizar resumo: {e}")
            resumo_text.value = "📊 Erro ao carregar resumo."
            resumo_text.color = ft.Colors.RED_400
        page.update()
    
    def executar_classificacao(e):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        # Buscar a nota de corte do banco de dados
        try:
            media_corte = obter_nota_corte(conn, id_concurso)
        except Exception as e:
            print(f"Erro ao buscar nota de corte: {e}")
            media_corte = 0  # Valor padrão em caso de erro
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.ASSIGNMENT, size=32, color=ft.Colors.BLUE_400), ft.Text("CONFIRMAR CLASSIFICAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Média de corte: {media_corte}", size=13, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD),
                ft.Text("Deseja gerar a classificação dos candidatos?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text("Este processo pode levar alguns minutos.", size=11, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=25),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("CLASSIFICAR", on_click=lambda ev: [fechar_overlay(), iniciar_classificacao_async()], bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        def fechar_overlay():
            page.overlay.remove(overlay_container)
            page.update()
        
        page.overlay.append(overlay_container)
        page.update()
    
    def iniciar_classificacao_async():
        # Buscar nota de corte do banco de dados
        try:
            media_corte = obter_nota_corte(conn, id_concurso)
        except Exception as e:
            print(f"Erro ao buscar nota de corte: {e}")
            media_corte = 0
        
        # Mostrar loading
        btn_classificar.visible = False
        btn_limpar.visible = False
        loading_ring.visible = True
        loading_text.value = "Processando classificação... Isso pode levar alguns minutos."
        loading_text.visible = True
        status_text.value = ""
        page.update()
        
        try:
            sucesso, mensagem, total = gerar_classificacao(conn, id_concurso, media_corte, None)
            
            # Esconder loading
            loading_ring.visible = False
            loading_text.visible = False
            btn_classificar.visible = True
            btn_limpar.visible = True
            
            if sucesso:
                status_text.value = f"✅ {mensagem}"
                status_text.color = ft.Colors.GREEN_400
            else:
                status_text.value = f"❌ {mensagem}"
                status_text.color = ft.Colors.RED_400
            
            page.update()
            atualizar_resumo()
            
        except Exception as e:
            print(f"Erro: {e}")
            loading_ring.visible = False
            loading_text.visible = False
            btn_classificar.visible = True
            btn_limpar.visible = True
            status_text.value = f"❌ Erro: {str(e)}"
            status_text.color = ft.Colors.RED_400
            page.update()
    
    def executar_limpeza(e):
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
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), ft.Text("CONFIRMAR LIMPEZA", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Tem certeza que deseja remover todos os registros de classificação?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text("Esta ação não pode ser desfeita.", size=11, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=25),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("LIMPAR", on_click=lambda ev: [fechar_overlay(), limpar_classificacao_async()], bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        def fechar_overlay():
            page.overlay.remove(overlay_container)
            page.update()
        
        page.overlay.append(overlay_container)
        page.update()
    
    def limpar_classificacao_async():
        # Mostrar loading
        btn_classificar.visible = False
        btn_limpar.visible = False
        loading_ring.visible = True
        loading_text.value = "Removendo classificação... Aguarde."
        loading_text.visible = True
        status_text.value = ""
        page.update()
        
        try:
            sucesso, mensagem = limpar_classificacao(conn, id_concurso)
            
            # Esconder loading
            loading_ring.visible = False
            loading_text.visible = False
            btn_classificar.visible = True
            btn_limpar.visible = True
            
            if sucesso:
                status_text.value = f"✅ {mensagem}"
                status_text.color = ft.Colors.GREEN_400
            else:
                status_text.value = f"❌ {mensagem}"
                status_text.color = ft.Colors.RED_400
            
            page.update()
            atualizar_resumo()
            
        except Exception as e:
            print(f"Erro: {e}")
            loading_ring.visible = False
            loading_text.visible = False
            btn_classificar.visible = True
            btn_limpar.visible = True
            status_text.value = f"❌ Erro: {str(e)}"
            status_text.color = ft.Colors.RED_400
            page.update()
    
    # Atribuir eventos
    btn_classificar.on_click = executar_classificacao
    btn_limpar.on_click = executar_limpeza
    
    # Título
    titulo_tela = ft.Text("CLASSIFICAÇÃO DO CONCURSO", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Card de informações
    info_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), ft.Text("INFORMAÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "📋 O sistema irá classificar os candidatos considerando:\n\n"
                    "• Média geral das provas\n"
                    "• Média de corte configurada no banco de dados\n"
                    "• Critérios de desempate por nível\n\n"
                    "Candidatos com nota abaixo da média de corte serão eliminados.\n"
                    "Os classificados serão ordenados por nota decrescente.",
                    size=12,
                    color=ft.Colors.GREY_400,
                    text_align=ft.TextAlign.CENTER,
                ),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=600,
        ),
    )
    
    # Card de configuração (apenas informativo, sem campo de entrada)
    nota_corte_atual = get_nota_corte_atual()
    config_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.SETTINGS, size=20, color=ft.Colors.BLUE_400), ft.Text("CONFIGURAÇÃO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Icon(ft.Icons.INFO, size=16, color=ft.Colors.BLUE_400),
                    ft.Text(f"Nota de corte configurada: {nota_corte_atual}", size=13, color=ft.Colors.GREY_400),
                ], alignment=ft.MainAxisAlignment.CENTER),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=500,
        ),
    )
    
    # Card de resumo
    resumo_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=resumo_text,
            padding=15,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=550,
        ),
    )
    
    # Container de loading
    loading_container = ft.Container(
        content=ft.Column([
            ft.Row([loading_ring], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=5),
            ft.Row([loading_text], alignment=ft.MainAxisAlignment.CENTER),
        ], spacing=5, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        padding=10,
    )
    
    # Carregar resumo inicial
    atualizar_resumo()
    
    return ft.Container(
        content=ft.Column([
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.ASSIGNMENT, size=40, color=ft.Colors.BLUE_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=25),
            info_card,
            ft.Container(height=15),
            config_card,
            ft.Container(height=15),
            resumo_card,
            ft.Container(height=10),
            status_text,
            loading_container,
            ft.Row([btn_classificar, btn_limpar], alignment=ft.MainAxisAlignment.CENTER, spacing=30),
            ft.Container(height=15),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True),
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )