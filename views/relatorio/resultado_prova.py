# views/relatorio/resultado_prova.py
import flet as ft
from services.resultado_prova_service import gerar_pdf_resultado_prova
import os
import tempfile
from datetime import datetime


def resultado_prova_view(page: ft.Page, conn, set_content, titulo_concurso_recebido):
    
    id_concurso = None
    nome_concurso = None
    titulo_concurso = None
    
    # Primeiro, tentar extrair ID do título recebido
    if titulo_concurso_recebido and ' - ' in titulo_concurso_recebido:
        partes = titulo_concurso_recebido.split(' - ')
        if len(partes) >= 2 and partes[0].isdigit():
            id_concurso = partes[0]
            nome_concurso = ' - '.join(partes[1:])
            titulo_concurso = titulo_concurso_recebido
            print(f"✅ Título extraído do parâmetro: {titulo_concurso}")
    
    # Se não conseguiu extrair, buscar no banco
    if not id_concurso:
        try:
            cursor = conn.cursor()
            
            # Buscar o concurso na tabela CONCURSO
            cursor.execute("""
                SELECT ID_CONCURSO, DESCRICAO 
                FROM CONCURSO 
                ORDER BY ID_CONCURSO 
                ROWS 1
            """)
            resultado = cursor.fetchone()
            
            if resultado:
                id_concurso = str(resultado[0])
                nome_concurso = resultado[1] if resultado[1] else "Concurso sem descrição"
                titulo_concurso = f"{id_concurso} - {nome_concurso}"
                print(f"✅ Concurso encontrado: ID={id_concurso}, Descrição={nome_concurso}")
            else:
                print(f"❌ Nenhum concurso encontrado!")
                mostrar_mensagem_erro("Nenhum concurso cadastrado! Cadastre um concurso antes de gerar relatórios.")
                return ft.Container()
                
        except Exception as e:
            print(f"❌ Erro ao buscar concurso: {e}")
            mostrar_mensagem_erro(f"Erro ao buscar concurso: {str(e)[:100]}")
            return ft.Container()
    
    print(f"\n📌 Concurso para relatório:")
    print(f"   ID: {id_concurso}")
    print(f"   Nome: {nome_concurso}")
    print(f"   Título completo: {titulo_concurso}")
    
    # Dropdown para tipo de relação
    dropdown_tipo = ft.Dropdown(
        label="TIPO DE RELAÇÃO",
        value="PRELIMINAR",
        options=[
            ft.dropdown.Option("PRELIMINAR", "RESULTADO PRELIMINAR"),
            ft.dropdown.Option("OFICIAL", "RESULTADO OFICIAL"),
            ft.dropdown.Option("PRELIMINAR_RETIFICADO", "RESULTADO PRELIMINAR (RETIFICADO)"),
            ft.dropdown.Option("OFICIAL_RETIFICADO", "RESULTADO OFICIAL (RETIFICADO)"),
        ],
        width=350,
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
        
        overlay_container.content = ft.Column([
            ft.Container(expand=True), 
            ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), 
            ft.Container(expand=True)
        ], expand=True)
        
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
            width=450,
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
        
        overlay_container.content = ft.Column([
            ft.Container(expand=True), 
            ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), 
            ft.Container(expand=True)
        ], expand=True)
        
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
        
        overlay_container.content = ft.Column([
            ft.Container(expand=True), 
            ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), 
            ft.Container(expand=True)
        ], expand=True)
        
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
        try:
            if data_relatorio:
                partes = data_relatorio.split('/')
                if len(partes) == 3:
                    datetime(int(partes[2]), int(partes[1]), int(partes[0]))
        except:
            data_relatorio = datetime.now().strftime("%d/%m/%Y")
        
        tipo_relacao = dropdown_tipo.value
        
        tipo_texto_map = {
            "PRELIMINAR": "RESULTADO PRELIMINAR",
            "OFICIAL": "RESULTADO OFICIAL",
            "PRELIMINAR_RETIFICADO": "RESULTADO PRELIMINAR (RETIFICADO)",
            "OFICIAL_RETIFICADO": "RESULTADO OFICIAL (RETIFICADO)"
        }
        tipo_texto = tipo_texto_map.get(tipo_relacao, "RESULTADO PRELIMINAR")
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=32, color=ft.Colors.BLUE_400), 
                       ft.Text("CONFIRMAR GERAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Tipo: {tipo_texto}", size=13, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD),
                ft.Text(f"Data: {data_relatorio}", size=13, color=ft.Colors.WHITE),
                ft.Text(f"Concurso: {nome_concurso}", size=13, color=ft.Colors.WHITE),
                ft.Container(height=10),
                ft.Text("Deseja gerar o relatório de resultado da prova objetiva?", 
                       size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), 
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), 
                                     expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar_overlay(overlay_container), confirmar_geracao()], 
                                   bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, 
                                   style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([
            ft.Container(expand=True), 
            ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), 
            ft.Container(expand=True)
        ], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def confirmar_geracao():
        data_relatorio = data_field.value
        try:
            if data_relatorio:
                partes = data_relatorio.split('/')
                if len(partes) == 3:
                    datetime(int(partes[2]), int(partes[1]), int(partes[0]))
        except:
            data_relatorio = datetime.now().strftime("%d/%m/%Y")
        
        tipo_relacao = dropdown_tipo.value
        
        if not id_concurso or id_concurso == "Concurso":
            mostrar_mensagem_erro(f"Erro: Título do concurso inválido!\n\nNão foi possível identificar o concurso.\n\nID: {id_concurso}\nNome: {nome_concurso}")
            return
        
        titulo_completo = titulo_concurso
        
        try:
            temp_dir = tempfile.gettempdir()
            nome_limpo = nome_concurso.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
            nome_arquivo = f"resultado_prova_{tipo_relacao}_{nome_limpo[:50]}.pdf"
            caminho_pdf = os.path.join(temp_dir, nome_arquivo)
            
            print(f"\n📄 Gerando PDF...")
            print(f"   Caminho: {caminho_pdf}")
            print(f"   Concurso: {titulo_completo}")
            print(f"   Tipo: {tipo_relacao}")
            print(f"   Data: {data_relatorio}")
            
            sucesso = gerar_pdf_resultado_prova(conn, titulo_completo, caminho_pdf, data_relatorio, tipo_relacao)
            
            if sucesso and os.path.exists(caminho_pdf):
                mostrar_mensagem_sucesso("✅ Relatório gerado com sucesso!\n\nO PDF será aberto automaticamente.")
                os.startfile(caminho_pdf)
            else:
                mostrar_mensagem_aviso("Nenhum candidato classificado encontrado para gerar o relatório!\n\nVerifique se a LISTAGEM_CANDIDATOS contém dados para este concurso.")
            
        except Exception as ex:
            print(f"❌ Erro: {str(ex)}")
            import traceback
            traceback.print_exc()
            mostrar_mensagem_erro(f"Erro ao gerar relatório:\n{str(ex)[:100]}")
    
    # Título centralizado
    titulo_tela = ft.Text("RESULTADO PROVA OBJETIVA", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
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
                    "O relatório inclui: sequencial, nome do candidato, CPF, situação, nota objetiva e cargo.\n\n"
                    "• RESULTADO PRELIMINAR - Versão inicial\n"
                    "• RESULTADO OFICIAL - Versão final\n"
                    "• RESULTADO PRELIMINAR (RETIFICADO) - Versão corrigida preliminar\n"
                    "• RESULTADO OFICIAL (RETIFICADO) - Versão corrigida oficial",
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
    
    # Card de seleção
    config_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.SETTINGS, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("CONFIGURAÇÃO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Text("TIPO:", size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                    dropdown_tipo,
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=10, wrap=True),
                ft.Container(height=10),
                ft.Row([
                    ft.Text("DATA:", size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                    data_field,
                    btn_selecionar_data,
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=10, wrap=True),
                ft.Container(height=10),
                ft.Row([
                    ft.Text("CONCURSO:", size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                    ft.Text(nome_concurso if nome_concurso else "Carregando...", size=13, color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=10),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=600,
        ),
    )
    
    # Botão GERAR
    btn_gerar = ft.FilledButton(
        "GERAR RELATÓRIO PDF",
        icon=ft.Icons.PICTURE_AS_PDF,
        bgcolor=ft.Colors.RED_400,
        color=ft.Colors.WHITE,
        on_click=mostrar_confirmacao_geracao,
        width=280,
        height=45,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
    )
    
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.PICTURE_AS_PDF, size=40, color=ft.Colors.RED_400), titulo_tela], 
                   alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Container(height=20),
            instrucoes_card,
            ft.Container(height=20),
            config_card,
            ft.Container(height=30),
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