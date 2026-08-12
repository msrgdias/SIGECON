import flet as ft
from services.setor_service import listar_setores, excluir_setor, obter_id_concurso_atual
from functools import partial

def setor_list(page, conn, set_content, id_concurso=None):
    
    # Buscar o ID do concurso atual se não foi passado
    if id_concurso is None:
        id_concurso = obter_id_concurso_atual(conn)
    
    print(f"ID do Concurso atual: {id_concurso}")
    
    def recarregar():
        print("RECARREGANDO LISTA DE SETORES...")
        set_content(setor_list(page, conn, set_content, id_concurso))
    
    def excluir_setor_click(e, id_setor, nome_setor, quant_sala):
        print(f"=== CLIQUE EXCLUIR SETOR ===")
        print(f"ID Setor: {id_setor}, Nome: {nome_setor}, Salas: {quant_sala}")
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        if quant_sala > 0:
            mensagem = f"TEM CERTEZA QUE DESEJA EXCLUIR O SETOR '{nome_setor}'?\n\n⚠️ ATENÇÃO: ESTE SETOR POSSUI {quant_sala} SALA(S) QUE TAMBÉM SERÃO EXCLUÍDAS!"
        else:
            mensagem = f"TEM CERTEZA QUE DESEJA EXCLUIR O SETOR '{nome_setor}'?"
        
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
            resultado = excluir_setor(conn, id_setor)
            fechar_overlay()
            recarregar()
            if resultado:
                if quant_sala > 0:
                    msg = f"✓ SETOR '{nome_setor}' E SUAS {quant_sala} SALA(S) FORAM EXCLUÍDOS COM SUCESSO!"
                else:
                    msg = f"✓ SETOR '{nome_setor}' EXCLUÍDO COM SUCESSO!"
                page.snack_bar = ft.SnackBar(ft.Text(msg), bgcolor=ft.Colors.GREEN_700, duration=4000)
            else:
                page.snack_bar = ft.SnackBar(ft.Text(f"⚠️ SETOR '{nome_setor}' NÃO ENCONTRADO OU JÁ FOI EXCLUÍDO!"), bgcolor=ft.Colors.ORANGE_700, duration=3000)
            page.snack_bar.open = True
            page.update()
        
        page.overlay.append(overlay_container)
        page.update()
    
    def editar_setor_click(e, id_setor):
        from views.cadastro.setor.editar import editar_setor_view
        set_content(editar_setor_view(page, conn, id_setor, recarregar, id_concurso))
    
    def ver_salas_click(e, id_setor, nome_setor):
        from views.cadastro.setor.salas import salas_list
        set_content(salas_list(page, conn, set_content, id_setor, nome_setor, recarregar, id_concurso))
    
    def novo_setor_click(e):
        from views.cadastro.setor.editar import novo_setor_view
        set_content(novo_setor_view(page, conn, recarregar, id_concurso))
    
    setores = listar_setores(conn)
    
    list_view = ft.ListView(spacing=8, expand=True)
    
    if not setores:
        list_view.controls.append(ft.Container(content=ft.Text("NENHUM SETOR CADASTRADO.", size=16, color=ft.Colors.GREY_400), padding=50))
    else:
        for setor in setores:
            id_setor = setor[0]
            codigo = setor[1] or "-"
            descricao = setor[2] or "-"
            endereco = setor[3] or "-"
            cidade = setor[4] or "-"
            uf = setor[5] or "-"
            quant_sala = setor[6] or 0
            turno_val = setor[7] if len(setor) > 7 else 0
            total_carteiras = setor[8] if len(setor) > 8 else 0
            
            # Mapear turno para texto e cor
            turno_text = {0: "MANHÃ", 1: "TARDE", 2: "NOITE"}.get(turno_val, "MANHÃ")
            turno_color = {
                0: ft.Colors.ORANGE_400,
                1: ft.Colors.BLUE_400,
                2: ft.Colors.PURPLE_400,
            }.get(turno_val, ft.Colors.ORANGE_400)
            
            card = ft.Card(
                content=ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Text(f"ID: {id_setor}", size=12, color=ft.Colors.GREY_400),
                            ft.Row([
                                ft.IconButton(icon=ft.Icons.EDIT, icon_color=ft.Colors.BLUE_400, icon_size=18, tooltip="EDITAR SETOR", on_click=partial(editar_setor_click, id_setor=id_setor)),
                                ft.IconButton(icon=ft.Icons.DELETE, icon_color=ft.Colors.RED_400, icon_size=18, tooltip="EXCLUIR SETOR", on_click=partial(excluir_setor_click, id_setor=id_setor, nome_setor=descricao, quant_sala=quant_sala)),
                            ], spacing=5),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.Text(f"CÓDIGO: {codigo}", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        ft.Text(descricao, size=14, color=ft.Colors.WHITE),
                        ft.Text(f"ENDEREÇO: {endereco} - {cidade}/{uf}", size=11, color=ft.Colors.GREY_400),
                        ft.Row([
                            ft.Icon(ft.Icons.MEETING_ROOM, size=16, color=ft.Colors.BLUE_400),
                            ft.Text(f"{quant_sala} SALA(S)", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                        ], spacing=5),
                        ft.Row([
                            ft.Icon(ft.Icons.CHAIR, size=16, color=ft.Colors.GREEN_400),
                            ft.Text(f"{total_carteiras} CARTEIRA(S)", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400),
                        ], spacing=5),
                        ft.Row([
                            ft.Icon(ft.Icons.ACCESS_TIME, size=16, color=turno_color),
                            ft.Text(f"TURNO: {turno_text}", size=12, weight=ft.FontWeight.BOLD, color=turno_color),
                        ], spacing=5),
                        ft.Divider(height=1, color=ft.Colors.GREY_800),
                        ft.FilledButton("VER SALAS", icon=ft.Icons.LIST, bgcolor=ft.Colors.PURPLE_400, color=ft.Colors.WHITE, on_click=partial(ver_salas_click, id_setor=id_setor, nome_setor=descricao), style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=8)),
                    ], spacing=8),
                    padding=15,
                    bgcolor="#1E1E2E",
                    border_radius=10,
                ),
                elevation=2,
                margin=ft.Margin.symmetric(vertical=5, horizontal=10),
            )
            list_view.controls.append(card)
    
    titulo = ft.Text("SETORES DE PROVA", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)
    btn_novo = ft.FilledButton("NOVO SETOR", icon=ft.Icons.ADD, bgcolor=ft.Colors.GREEN_400, color=ft.Colors.WHITE, on_click=novo_setor_click, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=12))
    cabecalho = ft.Row([titulo, btn_novo], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
    
    return ft.Column([cabecalho, ft.Container(height=10), list_view], expand=True)