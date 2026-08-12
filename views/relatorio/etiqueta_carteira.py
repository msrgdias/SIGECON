import flet as ft
from services.relatorio_etiqueta_service import gerar_pdf_etiquetas
import os
import tempfile
from datetime import datetime

def etiqueta_carteira_view(page, conn, set_content, titulo_concurso):
    
    # =========================================================
    # VARIÁVEIS DE ESTADO
    # =========================================================
    setor_selecionado = ft.Ref[ft.Dropdown]()
    status_text = ft.Text("", size=13)
    
    # =========================================================
    # FUNÇÃO PARA CARREGAR SETORES
    # =========================================================
    def carregar_setores():
        try:
            cursor = conn.cursor()
            id_concurso = titulo_concurso.split(' - ')[0] if ' - ' in titulo_concurso else None
            
            if id_concurso is None:
                cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
                id_concurso = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT DISTINCT ID_SETOR, CODIGO, DESCRICAO 
                FROM CONCURSO_SETOR 
                WHERE ID_CONCURSO = ?
                ORDER BY CODIGO
            """, (id_concurso,))
            resultados = cursor.fetchall()
            setores = [{"id": row[0], "codigo": row[1], "descricao": row[2]} for row in resultados]
            return setores
        except Exception as e:
            print(f"Erro ao carregar setores: {e}")
            return []
    
    # =========================================================
    # FUNÇÕES DE OVERLAY
    # =========================================================
    def fechar_overlay(overlay):
        if overlay in page.overlay:
            page.overlay.remove(overlay)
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
    # FUNÇÃO PARA CONFIRMAR E GERAR PDF
    # =========================================================
    def confirmar_geracao():
        data_relatorio = datetime.now().strftime("%d/%m/%Y")
        
        id_setor = None
        if setor_selecionado.current.value and setor_selecionado.current.value != "TODOS":
            id_setor = int(setor_selecionado.current.value)
        
        try:
            temp_dir = tempfile.gettempdir()
            nome_limpo = titulo_concurso.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
            
            if id_setor:
                cursor = conn.cursor()
                cursor.execute("SELECT CODIGO FROM CONCURSO_SETOR WHERE ID_SETOR = ?", (id_setor,))
                codigo_setor = cursor.fetchone()
                codigo_setor = codigo_setor[0] if codigo_setor else "setor"
                nome_arquivo = f"etiquetas_carteira_{nome_limpo[:40]}_{codigo_setor}.pdf"
            else:
                nome_arquivo = f"etiquetas_carteira_{nome_limpo[:50]}.pdf"
            
            caminho_pdf = os.path.join(temp_dir, nome_arquivo)
            
            sucesso = gerar_pdf_etiquetas(conn, titulo_concurso, caminho_pdf, data_relatorio, id_setor)
            
            if sucesso and os.path.exists(caminho_pdf):
                os.startfile(caminho_pdf)
            else:
                mostrar_mensagem_erro("Nenhum candidato alocado encontrado para o setor selecionado!")
            
        except Exception as ex:
            print(f"Erro: {str(ex)}")
            import traceback
            traceback.print_exc()
            mostrar_mensagem_erro(f"Erro ao gerar relatório: {str(ex)[:50]}")
    
    def mostrar_confirmacao_geracao(e):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        setor_info = "TODOS OS SETORES"
        if setor_selecionado.current.value and setor_selecionado.current.value != "TODOS":
            for setor in setores_disponiveis:
                if str(setor["id"]) == setor_selecionado.current.value:
                    setor_info = f"Setor {setor['codigo']} - {setor['descricao']}"
                    break
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=32, color=ft.Colors.BLUE_400), ft.Text("CONFIRMAR GERAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Setor: {setor_info}", size=13, color=ft.Colors.WHITE),
                ft.Container(height=10),
                ft.Text("Deseja gerar as ETIQUETAS DE CARTEIRA?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text("As etiquetas terão tamanho 9,8cm x 2,5cm.", size=11, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar_overlay(overlay_container), confirmar_geracao()], bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def limpar_filtro(e):
        if setor_selecionado.current:
            setor_selecionado.current.value = "TODOS"
            page.update()
    
    # =========================================================
    # CARREGAR SETORES
    # =========================================================
    setores_disponiveis = carregar_setores()
    
    dropdown_options = [ft.dropdown.Option("TODOS", "TODOS OS SETORES")]
    for setor in setores_disponiveis:
        dropdown_options.append(ft.dropdown.Option(str(setor["id"]), f"{setor['codigo']} - {setor['descricao']}"))
    
    filtro_setor = ft.Dropdown(
        ref=setor_selecionado,
        label="FILTRAR POR SETOR",
        hint_text="Selecione um setor",
        options=dropdown_options,
        value="TODOS",
        width=400,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    btn_limpar = ft.IconButton(
        icon=ft.Icons.CLEAR,
        icon_color=ft.Colors.GREY_400,
        tooltip="Limpar filtro",
        on_click=limpar_filtro,
    )
    
    # =========================================================
    # COMPONENTES DA TELA
    # =========================================================
    titulo_tela = ft.Text("ETIQUETA DE CARTEIRA", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Container de filtros
    filtros_container = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.FILTER_LIST, size=20, color=ft.Colors.BLUE_400), ft.Text("FILTROS", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Text("Setor:", size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                    filtro_setor,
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
                    "📋 Este relatório gera ETIQUETAS DE CARTEIRA para cada candidato alocado,\n"
                    "contendo informações como nome do concurso, nome do candidato,\n"
                    "setor, cargo, número de inscrição, CPF, turno, sala e carteira.\n\n"
                    "📏 Tamanho da etiqueta: 9,8cm x 2,5cm\n\n"
                    "💡 Dica: Utilize o filtro por setor para gerar etiquetas apenas para um local específico.",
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
    
    btn_gerar = ft.FilledButton(
        "GERAR ETIQUETAS PDF",
        icon=ft.Icons.DOWNLOAD,
        bgcolor=ft.Colors.RED_400,
        color=ft.Colors.WHITE,
        on_click=mostrar_confirmacao_geracao,
        width=280,
        height=45,
    )
    
    # Conteúdo principal
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.LOCAL_PRINT_SHOP, size=40, color=ft.Colors.RED_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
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