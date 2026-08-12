import flet as ft
from services.mapa_notas_service import gerar_pdf_mapa_notas
import os
import tempfile
from datetime import datetime


def mapa_notas_view(page, conn, set_content, titulo_concurso):
    
    # =========================================================
    # VARIÁVEIS DE ESTADO
    # =========================================================
    nivel_selecionado = ft.Ref[ft.Dropdown]()
    status_text = ft.Text("", size=13)
    
    # =========================================================
    # FUNÇÃO PARA CARREGAR NÍVEIS DO BANCO
    # =========================================================
    def carregar_niveis():
        """Carrega os níveis disponíveis da tabela CURSOS"""
        try:
            cursor = conn.cursor()
            
            # Extrair ID do concurso do título
            id_concurso = titulo_concurso.split(' - ')[0] if ' - ' in titulo_concurso else titulo_concurso
            
            cursor.execute("""
                SELECT DISTINCT NIVEL 
                FROM CURSOS 
                WHERE ID_CONCURSO = ?
                AND NIVEL IS NOT NULL 
                AND NIVEL != ''
                ORDER BY NIVEL
            """, (id_concurso,))
            resultados = cursor.fetchall()
            
            niveis = []
            for row in resultados:
                if row[0]:
                    niveis.append(row[0])
            
            return niveis
        except Exception as e:
            print(f"Erro ao carregar níveis: {e}")
            return []
    
    # =========================================================
    # FUNÇÃO PARA FECHAR OVERLAY
    # =========================================================
    def fechar_overlay(overlay):
        if overlay in page.overlay:
            page.overlay.remove(overlay)
            page.update()
    
    # =========================================================
    # FUNÇÃO PARA MOSTRAR MENSAGEM DE ERRO APENAS
    # =========================================================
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
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), ft.Text("ATENÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    # =========================================================
    # FUNÇÃO PARA MOSTRAR CONFIRMAÇÃO
    # =========================================================
    def mostrar_confirmacao_geracao(e):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        data_relatorio = datetime.now().strftime("%d/%m/%Y")
        nivel = nivel_selecionado.current.value if nivel_selecionado.current.value else "TODOS"
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=32, color=ft.Colors.BLUE_400), ft.Text("CONFIRMAR GERAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Nível selecionado: {nivel}", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text("Deseja gerar o mapa de notas da prova objetiva?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text("O relatório mostra as notas detalhadas por prova e candidato.", size=11, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar_overlay(overlay_container), confirmar_geracao()], bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        def fechar_overlay(overlay):
            page.overlay.remove(overlay_container)
            page.update()
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    # =========================================================
    # FUNÇÃO PARA CONFIRMAR E GERAR PDF (SEM MENSAGEM DE SUCESSO)
    # =========================================================
    def confirmar_geracao():
        data_relatorio = datetime.now().strftime("%d/%m/%Y")
        nivel_filtro = nivel_selecionado.current.value if nivel_selecionado.current.value else "TODOS"
        
        try:
            temp_dir = tempfile.gettempdir()
            
            # Construir nome do arquivo com filtro
            nome_limpo = titulo_concurso.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
            
            if nivel_filtro != "TODOS":
                nome_arquivo = f"mapa_notas_{nome_limpo[:40]}_{nivel_filtro}.pdf"
            else:
                nome_arquivo = f"mapa_notas_{nome_limpo[:50]}.pdf"
            
            caminho_pdf = os.path.join(temp_dir, nome_arquivo)
            
            # Chamar a função de geração com filtro
            sucesso = gerar_pdf_mapa_notas(
                conn, 
                titulo_concurso, 
                caminho_pdf, 
                data_relatorio, 
                nivel_filtro
            )
            
            if sucesso and os.path.exists(caminho_pdf):
                # Apenas abre o PDF, sem mensagem de sucesso
                os.startfile(caminho_pdf)
            else:
                mostrar_mensagem_erro("Nenhum dado encontrado para o filtro selecionado!")
            
        except Exception as ex:
            print(f"Erro: {str(ex)}")
            import traceback
            traceback.print_exc()
            mostrar_mensagem_erro(f"Erro ao gerar relatório: {str(ex)[:50]}")
    
    # =========================================================
    # FUNÇÃO PARA LIMPAR FILTRO
    # =========================================================
    def limpar_filtro(e):
        if nivel_selecionado.current:
            nivel_selecionado.current.value = "TODOS"
            page.update()
    
    # =========================================================
    # CARREGAR NÍVEIS DO BANCO
    # =========================================================
    niveis_disponiveis = carregar_niveis()
    
    # Opções do dropdown (incluindo TODOS)
    dropdown_options = [
        ft.dropdown.Option("TODOS", "TODOS")
    ]
    for nivel in niveis_disponiveis:
        dropdown_options.append(ft.dropdown.Option(nivel, nivel))
    
    # =========================================================
    # COMPONENTES DA TELA
    # =========================================================
    
    # Título principal
    titulo_tela = ft.Text("MAPA DE NOTAS", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Dropdown de filtro por nível
    filtro_nivel = ft.Dropdown(
        ref=nivel_selecionado,
        label="FILTRAR POR NÍVEL",
        hint_text="Selecione um nível",
        options=dropdown_options,
        value="TODOS",
        width=300,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.padding.all(15),
        border_radius=10,
    )
    
    # Botão limpar filtro
    btn_limpar = ft.IconButton(
        icon=ft.Icons.CLEAR,
        icon_color=ft.Colors.GREY_400,
        tooltip="Limpar filtro",
        on_click=limpar_filtro,
    )
    
    # Container de filtros
    filtros_container = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.FILTER_LIST, size=20, color=ft.Colors.BLUE_400), ft.Text("FILTROS", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Text("Nível:", size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                    filtro_nivel,
                    btn_limpar,
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=10, wrap=True),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=550,
        ),
    )
    
    # Card de informações
    info_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), ft.Text("INFORMAÇÕES DO RELATÓRIO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "📋 O relatório MAPA DE NOTAS apresenta:\n\n"
                    "• Notas detalhadas por disciplina\n"
                    "• Quantidade de acertos por prova\n"
                    "• Organizado por cargo\n"
                    "• Classificação por nota total\n\n"
                    "💡 Dica: Utilize o filtro por nível para gerar relatórios específicos.",
                    size=12,
                    color=ft.Colors.GREY_400,
                    text_align=ft.TextAlign.CENTER,
                ),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=550,
        ),
    )
    
    # Botão GERAR
    btn_gerar = ft.ElevatedButton(
        "GERAR RELATÓRIO PDF",
        icon=ft.Icons.DOWNLOAD,
        bgcolor=ft.Colors.RED_400,
        color=ft.Colors.WHITE,
        on_click=mostrar_confirmacao_geracao,
        width=280,
        height=45,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
    )
    
    # Conteúdo principal
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.BAR_CHART, size=40, color=ft.Colors.BLUE_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=30),
            
            # Card de filtros
            filtros_container,
            
            ft.Container(height=20),
            
            # Card de informações
            info_card,
            
            ft.Container(height=30),
            
            # Botão GERAR
            btn_gerar,
            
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