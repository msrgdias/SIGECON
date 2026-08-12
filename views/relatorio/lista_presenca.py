import flet as ft
from services.relatorio_lista_presenca_service import gerar_pdf_lista_presenca
import os
import tempfile
from datetime import datetime

def lista_presenca_view(page, conn, set_content, titulo_concurso):
    
    # Buscar turnos disponíveis para o filtro
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT ID_GRUPO_DISTRIBUICAO 
        FROM CONCURSO_SETOR 
        ORDER BY ID_GRUPO_DISTRIBUICAO
    """)
    turnos_db = cursor.fetchall()
    
    turno_nomes = {0: "MANHÃ", 1: "TARDE", 2: "NOITE"}
    
    # Opções do dropdown de turno
    opcoes_turno = [ft.dropdown.Option("TODOS", "TODOS OS TURNOS")]
    for turno in turnos_db:
        turno_val = turno[0]
        if turno_val in turno_nomes:
            opcoes_turno.append(ft.dropdown.Option(str(turno_val), turno_nomes[turno_val]))
    
    # Dropdown para filtro de turno
    filtro_turno = ft.Dropdown(
        label="FILTRAR POR TURNO",
        options=opcoes_turno,
        value="TODOS",
        width=280,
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
        field_hint_text="DD/MM/AAAA",
        field_label_text="Data",
        error_format_text="Formato inválido. Use DD/MM/AAAA",
        error_invalid_text="Data inválida",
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
        """Mostra diálogo de aviso quando não há dados - padrão overlay"""
        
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
        """Mostra diálogo de confirmação antes de gerar o relatório"""
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        data_relatorio = data_field.value
        try:
            if data_relatorio:
                partes = data_relatorio.split('/')
                if len(partes) == 3:
                    datetime(int(partes[2]), int(partes[1]), int(partes[0]))
        except:
            data_relatorio = datetime.now().strftime("%d/%m/%Y")
        
        turno_filtro = filtro_turno.value
        turno_texto = "TODOS OS TURNOS" if turno_filtro == "TODOS" else turno_nomes.get(int(turno_filtro), "MANHÃ")
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=32, color=ft.Colors.BLUE_400), ft.Text("CONFIRMAR GERAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Turno: {turno_texto}", size=13, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD),
                ft.Text(f"Data: {data_relatorio}", size=13, color=ft.Colors.WHITE),
                ft.Container(height=10),
                ft.Text("Deseja gerar a lista de presença?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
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
        """Confirma e executa a geração do relatório"""
        fechar_overlay(overlay)
        
        data_relatorio = data_field.value
        try:
            if data_relatorio:
                partes = data_relatorio.split('/')
                if len(partes) == 3:
                    datetime(int(partes[2]), int(partes[1]), int(partes[0]))
        except:
            data_relatorio = datetime.now().strftime("%d/%m/%Y")
        
        turno_filtro = filtro_turno.value
        if turno_filtro == "TODOS":
            turno_filtro = None
        else:
            turno_filtro = int(turno_filtro)
        
        try:
            temp_dir = tempfile.gettempdir()
            nome_limpo = titulo_concurso.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
            nome_arquivo = f"lista_presenca_{nome_limpo[:50]}.pdf"
            caminho_pdf = os.path.join(temp_dir, nome_arquivo)
            print(f"Caminho do PDF: {caminho_pdf}")
            
            sucesso = gerar_pdf_lista_presenca(conn, titulo_concurso, caminho_pdf, data_relatorio, turno_filtro)
            print(f"Resultado da geração: {sucesso}")
            
            if sucesso and os.path.exists(caminho_pdf):
                os.startfile(caminho_pdf)
            else:
                mostrar_mensagem_sem_dados("Nenhum candidato encontrado para gerar a lista de presença!")
            
        except Exception as ex:
            print(f"Erro: {str(ex)}")
            import traceback
            traceback.print_exc()
            mostrar_mensagem_sem_dados(f"Erro ao gerar relatório: {str(ex)[:50]}")
    
    # Título centralizado em CAIXA ALTA
    titulo_tela = ft.Text("LISTA DE PRESENÇA", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Container principal com barra de rolagem
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.CHECKLIST, size=40, color=ft.Colors.RED_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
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
                            "Este relatório irá gerar um PDF com a lista de presença dos candidatos\n"
                            "organizados por setor e por sala de prova, contendo\n"
                            "números de inscrição, nome, CPF e espaço para assinatura.",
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
            
            # Card de seleção
            ft.Card(
                elevation=2,
                content=ft.Container(
                    content=ft.Column([
                        ft.Row([ft.Icon(ft.Icons.SETTINGS, size=20, color=ft.Colors.BLUE_400), ft.Text("CONFIGURAÇÃO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                        ft.Divider(color=ft.Colors.GREY_800),
                        ft.Row([
                            ft.Text("FILTRAR POR TURNO:", size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                            filtro_turno,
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
            
            # Botão GERAR na cor vermelha
            ft.ElevatedButton(
                "GERAR RELATÓRIO PDF",
                icon=ft.Icons.DOWNLOAD,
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