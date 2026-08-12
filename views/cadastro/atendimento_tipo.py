import flet as ft
from services.atendimento_tipo_service import (
    listar_tipos_atendimento,
    salvar_tipo_atendimento,
    excluir_tipo_atendimento,
    buscar_tipo_atendimento,
    obter_id_concurso
)

def atendimento_tipo_view(page, conn, set_content, titulo_concurso):
    """Tela de cadastro de tipos de atendimento especial"""
    
    # Obter ID do concurso atual
    id_concurso = obter_id_concurso(conn)
    print(f"ID do Concurso atual: {id_concurso}")
    
    # Container para lista de tipos
    list_view = ft.ListView(spacing=8, expand=True)
    
    def fechar_overlay(overlay):
        if overlay in page.overlay:
            page.overlay.remove(overlay)
            page.update()
    
    def recarregar():
        """Recarrega a lista de tipos"""
        carregar_tipos()
        page.update()
    
    def abrir_dialogo_adicionar(e):
        """Abre diálogo para adicionar novo tipo de atendimento"""
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        campo_descricao = ft.TextField(
            label="DESCRIÇÃO",
            hint_text="Ex: TEMPO ADICIONAL, LEDOR, TRANSCRITOR...",
            width=450,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
            text_style=ft.TextStyle(size=14),
            multiline=True,
            min_lines=2,
            max_lines=4,
            on_change=lambda e: setattr(e.control, 'value', e.control.value.upper()),
        )
        
        # Dropdown para RESERVAR
        dropdown_reservar = ft.Dropdown(
            label="RESERVAR SALA ESPECIAL?",
            value="NÃO",
            options=[
                ft.dropdown.Option("SIM", "SIM - Reservar sala especial"),
                ft.dropdown.Option("NÃO", "NÃO - Não reservar sala especial"),
            ],
            width=450,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
            label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
            text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
            content_padding=ft.Padding(12, 12, 12, 12),
            border_radius=10,
        )
        
        def salvar(e):
            if not campo_descricao.value:
                mostrar_erro("Informe a descrição do tipo de atendimento!")
                return
            
            dados = {
                'descricao': campo_descricao.value.upper(),
                'reservar': dropdown_reservar.value
            }
            
            if salvar_tipo_atendimento(conn, id_concurso, dados):
                fechar_overlay(overlay_container)
                carregar_tipos()
                mostrar_sucesso("Tipo de atendimento adicionado com sucesso!")
            else:
                mostrar_erro("Erro ao salvar tipo de atendimento!")
        
        confirm_card = ft.Container(
            width=500,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.ADD, size=32, color=ft.Colors.BLUE_400), ft.Text("NOVO TIPO DE ATENDIMENTO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                campo_descricao,
                ft.Container(height=10),
                dropdown_reservar,
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("SALVAR", on_click=salvar, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def abrir_dialogo_editar(e, id_tipo, descricao_atual, reservar_atual):
        """Abre diálogo para editar tipo de atendimento"""
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        campo_descricao = ft.TextField(
            label="DESCRIÇÃO",
            value=descricao_atual,
            width=450,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
            text_style=ft.TextStyle(size=14),
            multiline=True,
            min_lines=2,
            max_lines=4,
            on_change=lambda e: setattr(e.control, 'value', e.control.value.upper()),
        )
        
        # Dropdown para RESERVAR
        dropdown_reservar = ft.Dropdown(
            label="RESERVAR SALA ESPECIAL?",
            value=reservar_atual if reservar_atual else "NÃO",
            options=[
                ft.dropdown.Option("SIM", "SIM - Reservar sala especial"),
                ft.dropdown.Option("NÃO", "NÃO - Não reservar sala especial"),
            ],
            width=450,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
            label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
            text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
            content_padding=ft.Padding(12, 12, 12, 12),
            border_radius=10,
        )
        
        def salvar(e):
            if not campo_descricao.value:
                mostrar_erro("Informe a descrição do tipo de atendimento!")
                return
            
            dados = {
                'id_tipo': id_tipo,
                'descricao': campo_descricao.value.upper(),
                'reservar': dropdown_reservar.value
            }
            
            if salvar_tipo_atendimento(conn, id_concurso, dados):
                fechar_overlay(overlay_container)
                carregar_tipos()
                mostrar_sucesso("Tipo de atendimento atualizado com sucesso!")
            else:
                mostrar_erro("Erro ao atualizar tipo de atendimento!")
        
        confirm_card = ft.Container(
            width=500,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.EDIT, size=32, color=ft.Colors.ORANGE_400), ft.Text("EDITAR TIPO DE ATENDIMENTO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                campo_descricao,
                ft.Container(height=10),
                dropdown_reservar,
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("SALVAR", on_click=salvar, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def excluir_tipo_confirmar(e, id_tipo, descricao):
        """Confirma exclusão do tipo de atendimento"""
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        mensagem = f"TEM CERTEZA QUE DESEJA EXCLUIR O TIPO '{descricao}'?"
        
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
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("EXCLUIR", on_click=lambda ev: confirmar_exclusao(ev, id_tipo, descricao), bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def confirmar_exclusao(e, id_tipo, descricao):
        """Confirma e executa a exclusão"""
        if excluir_tipo_atendimento(conn, id_tipo, id_concurso):
            # Fechar overlay
            for overlay in page.overlay:
                if isinstance(overlay, ft.Container) and hasattr(overlay, 'width') and overlay.width == page.window.width:
                    page.overlay.remove(overlay)
                    break
            carregar_tipos()
            mostrar_sucesso(f"Tipo '{descricao}' excluído com sucesso!")
        else:
            mostrar_erro("Erro ao excluir tipo de atendimento!")
        page.update()
    
    def mostrar_erro(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"❌ {mensagem}"), bgcolor=ft.Colors.RED_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def mostrar_sucesso(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"✓ {mensagem}"), bgcolor=ft.Colors.GREEN_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def carregar_tipos():
        """Carrega a lista de tipos de atendimento"""
        list_view.controls.clear()
        
        tipos = listar_tipos_atendimento(conn, id_concurso)
        
        if not tipos:
            list_view.controls.append(
                ft.Container(
                    content=ft.Text("NENHUM TIPO DE ATENDIMENTO CADASTRADO.", size=16, color=ft.Colors.GREY_400),
                    padding=50,
                )
            )
        else:
            for tipo in tipos:
                id_tipo = tipo[0]
                descricao = tipo[1]
                reservar = tipo[2] if len(tipo) > 2 else "NÃO"
                
                # Badge para RESERVAR
                reservar_badge = ft.Container(
                    content=ft.Text("RESERVA SALA", size=9, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    bgcolor=ft.Colors.GREEN_700 if reservar == "SIM" else ft.Colors.GREY_700,
                    padding=ft.Padding(8, 3, 8, 3),
                    border_radius=10,
                )
                
                # Card estilo setores
                card = ft.Card(
                    content=ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Row([
                                    ft.Text(f"ID: {id_tipo}", size=12, color=ft.Colors.GREY_400),
                                    reservar_badge,
                                ], spacing=10),
                                ft.Row([
                                    ft.IconButton(
                                        icon=ft.Icons.EDIT,
                                        icon_color=ft.Colors.BLUE_400,
                                        icon_size=18,
                                        tooltip="EDITAR TIPO",
                                        on_click=lambda e, tid=id_tipo, desc=descricao, res=reservar: abrir_dialogo_editar(e, tid, desc, res)
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE,
                                        icon_color=ft.Colors.RED_400,
                                        icon_size=18,
                                        tooltip="EXCLUIR TIPO",
                                        on_click=lambda e, tid=id_tipo, desc=descricao: excluir_tipo_confirmar(e, tid, desc)
                                    ),
                                ], spacing=5),
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            ft.Text(descricao, size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            ft.Divider(height=1, color=ft.Colors.GREY_800),
                        ], spacing=8),
                        padding=15,
                        bgcolor="#1E1E2E",
                        border_radius=10,
                    ),
                    elevation=2,
                    margin=ft.Margin(0, 5, 0, 5),
                )
                list_view.controls.append(card)
        
        page.update()
    
    # Título centralizado em CAIXA ALTA
    titulo_tela = ft.Text("TIPOS DE ATENDIMENTO ESPECIAL", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
    
    # Botão NOVO
    btn_novo = ft.FilledButton(
        "NOVO TIPO",
        icon=ft.Icons.ADD,
        bgcolor=ft.Colors.GREEN_400,
        color=ft.Colors.WHITE,
        on_click=abrir_dialogo_adicionar,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=12),
    )
    
    # Cabeçalho
    cabecalho = ft.Row([titulo_tela, btn_novo], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
    
    # Carregar tipos
    carregar_tipos()
    
    def voltar():
        from views.dashboard import dashboard_view
        set_content(dashboard_view(page, conn, set_content, titulo_concurso))
    
    # Botão VOLTAR
    btn_voltar = ft.FilledButton(
        "VOLTAR AO DASHBOARD",
        icon=ft.Icons.ARROW_BACK,
        bgcolor=ft.Colors.GREY_800,
        color=ft.Colors.WHITE,
        on_click=lambda e: voltar(),
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=12),
    )
    
    return ft.Container(
        content=ft.Column([
            cabecalho,
            ft.Container(height=10),
            list_view,
            ft.Container(height=20),
            ft.Row([btn_voltar], alignment=ft.MainAxisAlignment.CENTER),
        ], expand=True),
        padding=20,
        bgcolor="#0A0E14",
        expand=True,
    )