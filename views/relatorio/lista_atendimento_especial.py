# views/relatorio/lista_atendimento_especial.py
import flet as ft
from services.lista_atendimento_especial_service import gerar_pdf_lista_atendimento_especial
import os
import tempfile
from datetime import datetime
import re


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


def lista_atendimento_especial_view(page: ft.Page, conn, set_content, titulo_concurso_recebido):
    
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
        content_padding=ft.padding.symmetric(horizontal=15, vertical=15),
        border_radius=10,
        read_only=True,
    )
    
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
    
    def mostrar_mensagem_sem_dados(mensagem):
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
        
        confirm_card = ft.Container(
            width=500,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=32, color=ft.Colors.BLUE_400), 
                       ft.Text("CONFIRMAR GERAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Data: {data_relatorio}", size=13, color=ft.Colors.WHITE),
                ft.Text(f"Concurso: {nome_concurso}", size=13, color=ft.Colors.WHITE),
                ft.Container(height=10),
                ft.Text(
                    "Deseja gerar a LISTA DE ATENDIMENTO ESPECIAL?\n\n"
                    "O relatório conterá:\n"
                    "• Apenas candidatos DEFERIDOS\n"
                    "• Separados por setor (cada setor em uma página)\n"
                    "• Ordenados por sala (crescente)\n"
                    "• Nome, CPF, tipo de atendimento, necessidade, sala e carteira\n"
                    "• Endereço completo de cada setor\n"
                    "• Formato paisagem",
                    size=12,
                    color=ft.Colors.WHITE,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), 
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), 
                                     expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: confirmar_geracao(overlay_container), 
                                   bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, 
                                   style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def confirmar_geracao(overlay):
        fechar_overlay(overlay)
        
        data_relatorio = data_field.value
        try:
            if data_relatorio:
                partes = data_relatorio.split('/')
                if len(partes) == 3:
                    datetime(int(partes[2]), int(partes[1]), int(partes[0]))
        except:
            data_relatorio = datetime.now().strftime("%d/%m/%Y")
        
        try:
            temp_dir = tempfile.gettempdir()
            nome_limpo = nome_concurso.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
            nome_arquivo = f"lista_atendimento_especial_{nome_limpo[:50]}.pdf"
            caminho_pdf = os.path.join(temp_dir, nome_arquivo)
            print(f"Caminho do PDF: {caminho_pdf}")
            
            titulo_completo = f"{id_concurso} - {nome_concurso}"
            sucesso = gerar_pdf_lista_atendimento_especial(conn, titulo_completo, caminho_pdf, data_relatorio)
            print(f"Resultado da geração: {sucesso}")
            
            if sucesso and os.path.exists(caminho_pdf):
                os.startfile(caminho_pdf)
            else:
                mostrar_mensagem_sem_dados(
                    "Nenhum candidato DEFERIDO alocado em setor encontrado!\n\n"
                    "Verifique se:\n"
                    "• Existem candidatos com atendimento especial DEFERIDOS\n"
                    "• Os candidatos estão alocados em setores"
                )
            
        except Exception as ex:
            print(f"Erro: {str(ex)}")
            import traceback
            traceback.print_exc()
            mostrar_mensagem_sem_dados(f"Erro ao gerar relatório: {str(ex)[:100]}")
    
    titulo_tela = ft.Text("LISTA DE ATENDIMENTO ESPECIAL", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.ACCESSIBILITY_NEW, size=40, color=ft.Colors.PURPLE_400), titulo_tela], 
                   alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {nome_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=30),
            
            ft.Card(
                elevation=2,
                content=ft.Container(
                    content=ft.Column([
                        ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), 
                               ft.Text("INFORMAÇÕES DO RELATÓRIO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                               spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                        ft.Divider(color=ft.Colors.GREY_800),
                        ft.Text(
                            "A LISTA DE ATENDIMENTOS ESPECIAIS DEFERIDOS\n\n"
                            "Os Candidatos devem estar alocados em setores para que o relatório seja gerado.\n\n",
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
            ),
            
            ft.Container(height=25),
            
            ft.Card(
                elevation=2,
                content=ft.Container(
                    content=ft.Column([
                        ft.Row([ft.Icon(ft.Icons.SETTINGS, size=20, color=ft.Colors.BLUE_400), 
                               ft.Text("CONFIGURAÇÃO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                               spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                        ft.Divider(color=ft.Colors.GREY_800),
                        ft.Row([
                            ft.Text("DATA DO RELATÓRIO:", size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                            data_field,
                            btn_selecionar_data,
                        ], alignment=ft.MainAxisAlignment.CENTER, spacing=10, wrap=True),
                    ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    padding=20,
                    bgcolor="#1E1E2E",
                    border_radius=10,
                    width=600,
                ),
            ),
            
            ft.Container(height=30),
            
            # BOTÃO VERMELHO
            ft.FilledButton(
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