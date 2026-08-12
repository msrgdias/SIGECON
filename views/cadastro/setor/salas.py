import flet as ft
from services.setor_service import listar_salas_por_setor, excluir_sala
from functools import partial

def salas_list(page, conn, set_content, id_setor, nome_setor, voltar_setores, id_concurso):
    
    def recarregar_salas():
        print("RECARREGANDO LISTA DE SALAS...")
        nova_lista = salas_list(page, conn, set_content, id_setor, nome_setor, voltar_setores, id_concurso)
        set_content(nova_lista)
    
    def excluir_sala_click(e, id_sala, sequencial):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=380,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=20,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=28, color=ft.Colors.ORANGE_400), ft.Text("CONFIRMAR EXCLUSÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"TEM CERTEZA QUE DESEJA EXCLUIR A SALA {sequencial:02d}?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda e: fechar_overlay(), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600)), expand=True),
                    ft.FilledButton("EXCLUIR", on_click=lambda e: confirmar_exclusao(), bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        def fechar_overlay():
            page.overlay.remove(overlay_container)
            page.update()
        
        def confirmar_exclusao():
            excluir_sala(conn, id_sala)
            fechar_overlay()
            # Voltar para a lista de setores (atualiza o contador)
            voltar_setores()
            page.snack_bar = ft.SnackBar(ft.Text(f"✓ SALA {sequencial:02d} EXCLUÍDA!"), bgcolor=ft.Colors.GREEN_700, duration=3000)
            page.snack_bar.open = True
            page.update()
        
        page.overlay.append(overlay_container)
        page.update()
    
    def editar_sala_click(e, id_sala):
        from views.cadastro.setor.editar_sala import editar_sala_view
        set_content(editar_sala_view(page, conn, id_sala, id_setor, recarregar_salas, id_concurso))
    
    def nova_sala_click(e):
        from views.cadastro.setor.editar_sala import nova_sala_view
        set_content(nova_sala_view(page, conn, recarregar_salas, id_setor, id_concurso))
    
    salas = listar_salas_por_setor(conn, id_setor)
    total_carteiras = sum(sala[5] for sala in salas) if salas else 0
    
    list_view = ft.ListView(spacing=8, expand=True)
    
    if not salas:
        list_view.controls.append(ft.Container(content=ft.Text("NENHUMA SALA CADASTRADA NESTE SETOR.", size=16, color=ft.Colors.GREY_400), padding=50))
    else:
        for sala in salas:
            id_sala = sala[0]
            sequencial = sala[1] or 0
            descricao = sala[2] or "-"
            referencia = sala[3] or "-"
            localizacao = sala[4] or "-"
            quant_carteira = sala[5] or 0
            reservar = sala[6] or "NÃO"
            tipo_reserva = sala[7] if len(sala) > 7 and sala[7] else ""
            
            elementos_card = [
                ft.Row([
                    ft.Text(f"SALA {sequencial:02d}", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                    ft.Row([
                        ft.IconButton(icon=ft.Icons.EDIT, icon_color=ft.Colors.BLUE_400, icon_size=18, tooltip="EDITAR SALA", on_click=partial(editar_sala_click, id_sala=id_sala)),
                        ft.IconButton(icon=ft.Icons.DELETE, icon_color=ft.Colors.RED_400, icon_size=18, tooltip="EXCLUIR SALA", on_click=partial(excluir_sala_click, id_sala=id_sala, sequencial=sequencial)),
                    ], spacing=5),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Text(f"REF: {referencia}", size=12, color=ft.Colors.GREY_300),
                ft.Text(descricao, size=12, color=ft.Colors.WHITE),
                ft.Text(f"LOCALIZAÇÃO: {localizacao}", size=11, color=ft.Colors.GREY_400),
                ft.Row([ft.Icon(ft.Icons.CHAIR, size=16, color=ft.Colors.GREEN_400), ft.Text(f"CARTEIRAS: {quant_carteira}", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)], spacing=5),
                ft.Text(f"RESERVAR: {reservar}", size=11, color=ft.Colors.RED_400 if reservar == "SIM" else ft.Colors.GREY_400),
            ]
            
            if tipo_reserva and tipo_reserva != "-":
                elementos_card.append(ft.Text(f"TIPO RESERVA: {tipo_reserva}", size=11, color=ft.Colors.PURPLE_400))
            
            card = ft.Card(
                content=ft.Container(content=ft.Column(elementos_card, spacing=8), padding=15, bgcolor="#1E1E2E", border_radius=10),
                elevation=2,
                margin=ft.Margin.symmetric(vertical=5, horizontal=10),
            )
            list_view.controls.append(card)
    
    titulo = ft.Text(f"SALAS - {nome_setor}", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
    total_carteiras_text = ft.Text(f"TOTAL DE CARTEIRAS: {total_carteiras}", size=12, color=ft.Colors.GREEN_400)
    btn_voltar = ft.IconButton(icon=ft.Icons.ARROW_BACK, icon_color=ft.Colors.ORANGE_400, tooltip="VOLTAR AOS SETORES", on_click=lambda e: voltar_setores())
    btn_novo = ft.FilledButton("NOVA SALA", icon=ft.Icons.ADD, bgcolor=ft.Colors.GREEN_400, color=ft.Colors.WHITE, on_click=nova_sala_click, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=12))
    
    cabecalho = ft.Row([btn_voltar, ft.Column([titulo, total_carteiras_text], spacing=2), btn_novo], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
    
    return ft.Column([cabecalho, ft.Container(height=10), list_view], expand=True)