import flet as ft
from services.gabarito_publicacao_service import (
    gerar_pdf_gabarito_publicacao,
    buscar_todos_gabaritos_por_curso,
    buscar_gabarito_publicacao_por_tipo
)
from services.setor_service import obter_id_concurso_atual
import os
import tempfile
from datetime import datetime


def gabarito_relatorio_view(page, conn, set_content, titulo_concurso):
    
    id_concurso = obter_id_concurso_atual(conn)
    
    status_text = ft.Text("", size=13)
    
    # Dropdown para tipo de gabarito
    dropdown_tipo = ft.Dropdown(
        label="TIPO DE GABARITO",
        value="PRELIMINAR",
        options=[
            ft.dropdown.Option("PRELIMINAR", "GABARITO PRELIMINAR"),
            ft.dropdown.Option("OFICIAL", "GABARITO OFICIAL"),
        ],
        width=300,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.padding.symmetric(horizontal=12, vertical=12),
        border_radius=10,
    )
    
    # Campo de data
    data_field = ft.TextField(
        label="DATA DO RELATÓRIO",
        hint_text="DD/MM/AAAA",
        value=datetime.now().strftime("%d/%m/%Y"),
        width=250,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.padding.all(15),
        border_radius=10,
        read_only=True,
    )
    
    # DatePicker
    date_picker = ft.DatePicker(
        on_change=lambda e: data_field.update(),
        first_date=datetime(2000, 1, 1),
        last_date=datetime(2030, 12, 31),
        help_text="Selecione a data do relatório",
        cancel_text="Cancelar",
        confirm_text="Confirmar",
    )
    page.overlay.append(date_picker)
    
    def selecionar_data(e):
        date_picker.open = True
        page.update()
    
    def on_date_change(e):
        if date_picker.value:
            data_field.value = date_picker.value.strftime("%d/%m/%Y")
            data_field.update()
    
    date_picker.on_change = on_date_change
    
    btn_selecionar_data = ft.IconButton(
        icon=ft.Icons.CALENDAR_TODAY,
        icon_color=ft.Colors.BLUE_400,
        tooltip="Selecionar data",
        on_click=selecionar_data,
    )
    
    def fechar_overlay(overlay):
        page.overlay.remove(overlay)
        page.update()
    
    def mostrar_mensagem_sem_dados(mensagem):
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
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def mostrar_confirmacao_geracao(e):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        data_relatorio = data_field.value
        tipo_gabarito = dropdown_tipo.value
        tipo_texto = "GABARITO PRELIMINAR" if tipo_gabarito == "PRELIMINAR" else "GABARITO OFICIAL"
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=32, color=ft.Colors.BLUE_400), ft.Text("CONFIRMAR GERAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Tipo: {tipo_texto}", size=13, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD),
                ft.Text(f"Data: {data_relatorio}", size=13, color=ft.Colors.WHITE),
                ft.Container(height=10),
                ft.Text("Deseja gerar o relatório de gabaritos?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: confirmar_geracao(overlay_container), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def confirmar_geracao(overlay):
        fechar_overlay(overlay)
        
        data_relatorio = data_field.value
        tipo_gabarito = dropdown_tipo.value
        tipo_texto = "GABARITO PRELIMINAR" if tipo_gabarito == "PRELIMINAR" else "GABARITO OFICIAL"
        
        try:
            temp_dir = tempfile.gettempdir()
            nome_limpo = titulo_concurso.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
            nome_arquivo = f"gabaritos_{tipo_gabarito}_{nome_limpo[:50]}.pdf"
            caminho_pdf = os.path.join(temp_dir, nome_arquivo)
            
            # Buscar gabaritos do banco
            gabaritos = buscar_todos_gabaritos_por_curso(conn, id_concurso)
            
            if not gabaritos or len(gabaritos) == 0:
                mostrar_mensagem_sem_dados("Nenhum gabarito cadastrado para gerar o relatório!")
                return
            
            sucesso = gerar_pdf_gabarito_publicacao(
                conn, id_concurso, titulo_concurso, gabaritos, tipo_texto, data_relatorio, caminho_pdf
            )
            
            if sucesso and os.path.exists(caminho_pdf):
                os.startfile(caminho_pdf)
            else:
                mostrar_mensagem_sem_dados("Erro ao gerar o relatório!")
            
        except Exception as ex:
            print(f"Erro: {str(ex)}")
            import traceback
            traceback.print_exc()
            mostrar_mensagem_sem_dados(f"Erro ao gerar relatório: {str(ex)[:50]}")
    
    # Título centralizado
    titulo_tela = ft.Text("GABARITOS", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Container principal
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.GRADE, size=40, color=ft.Colors.GREEN_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=30),
            
            # Card de informações
            ft.Card(
                elevation=2,
                content=ft.Container(
                    content=ft.Column([
                        ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), ft.Text("INFORMAÇÕES DO RELATÓRIO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                        ft.Divider(color=ft.Colors.GREY_800),
                        ft.Text(
                            "📋 GABARITO PRELIMINAR: Gabarito divulgado antes dos recursos\n"
                            "📋 GABARITO OFICIAL: Gabarito final após análise de recursos\n\n"
                            "O relatório organiza os gabaritos por nível e cargo,\n"
                            "com as questões numeradas de 1 a N e suas respectivas respostas.",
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
            ),
            
            ft.Container(height=25),
            
            # Card de configuração
            ft.Card(
                elevation=2,
                content=ft.Container(
                    content=ft.Column([
                        ft.Row([ft.Icon(ft.Icons.SETTINGS, size=20, color=ft.Colors.BLUE_400), ft.Text("CONFIGURAÇÃO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                        ft.Divider(color=ft.Colors.GREY_800),
                        ft.Row([
                            ft.Text("TIPO DE GABARITO:", size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                            dropdown_tipo,
                        ], alignment=ft.MainAxisAlignment.CENTER, spacing=10, wrap=True),
                        ft.Container(height=5),
                        ft.Row([
                            ft.Text("DATA DO RELATÓRIO:", size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                            data_field,
                            btn_selecionar_data,
                        ], alignment=ft.MainAxisAlignment.CENTER, spacing=10, wrap=True),
                    ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    padding=20,
                    bgcolor="#1E1E2E",
                    border_radius=10,
                    width=550,
                ),
            ),
            
            ft.Container(height=30),
            
            # Botão GERAR
            ft.ElevatedButton(
                "GERAR RELATÓRIO PDF",
                icon=ft.Icons.PICTURE_AS_PDF,
                bgcolor=ft.Colors.RED_400,
                color=ft.Colors.WHITE,
                on_click=mostrar_confirmacao_geracao,
                width=280,
                height=45,
                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
            ),
            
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