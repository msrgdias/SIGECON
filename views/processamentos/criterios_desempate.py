import flet as ft
from services.classificacao_service import (
    listar_niveis_do_concurso,
    listar_provas_do_concurso,
    obter_criterios_por_nivel,
    salvar_criterios,
    limpar_todos_criterios
)
from services.setor_service import obter_id_concurso_atual


def criterios_desempate_view(page, conn, set_content, titulo_concurso):
    
    id_concurso = obter_id_concurso_atual(conn)
    
    # Buscar níveis distintos da tabela CONCURSO_PROVA
    niveis_disponiveis = listar_niveis_do_concurso(conn, id_concurso)
    
    # Container para os cards de cada nível
    niveis_container = ft.Column(spacing=20, scroll=ft.ScrollMode.AUTO)
    
    # Dicionário para armazenar os controles de cada nível
    controles_niveis = {}
    
    # Opções de critérios fixos
    opcoes_criterios_fixos = [
        "IDADE >= 60 ANOS (LEI 10.741/2003)",
        "DESEMPATE PELA MAIOR IDADE"
    ]
    
    def atualizar_opcoes_disponiveis(nivel, criterios_controls):
        """Atualiza as opções dos dropdowns baseado nos valores já selecionados"""
        provas = listar_provas_do_concurso(conn, id_concurso, nivel)
        
        for i, control in enumerate(criterios_controls):
            # Coletar valores já selecionados em outros dropdowns (incluindo critérios fixos)
            valores_selecionados = []
            for j, c in enumerate(criterios_controls):
                if j != i and c.get('prova') and c['prova'].value:
                    valores_selecionados.append(c['prova'].value)
            
            # Criar opções disponíveis
            opcoes = [ft.dropdown.Option("", "Selecione uma prova...")]
            
            # Adicionar provas que não foram selecionadas
            for p in provas:
                if str(p[0]) not in valores_selecionados:
                    opcoes.append(ft.dropdown.Option(str(p[0]), f"{p[1]} ({p[2]})"))
            
            # Adicionar opções de critérios fixos que não foram selecionados
            for cf in opcoes_criterios_fixos:
                if cf not in valores_selecionados:
                    opcoes.append(ft.dropdown.Option(cf, cf))
            
            # Manter o valor atual se ainda for válido
            valor_atual = control['prova'].value if control.get('prova') else None
            
            control['prova'].options = opcoes
            
            # Verificar se o valor atual ainda está disponível
            if valor_atual:
                valores_disponiveis = [o.key for o in opcoes if o.key]
                if valor_atual in valores_disponiveis:
                    control['prova'].value = valor_atual
                else:
                    control['prova'].value = None
    
    def on_prova_change(e, nivel, criterios_controls):
        """Quando uma prova é selecionada, atualiza as opções dos outros dropdowns"""
        atualizar_opcoes_disponiveis(nivel, criterios_controls)
        page.update()
    
    def adicionar_criterio(e, nivel, criterios_controls, card):
        """Adiciona um novo critério ao nível"""
        novo_dropdown = ft.Dropdown(
            label=f"Critério {len(criterios_controls) + 1}",
            hint_text="Selecione a prova ou critério fixo",
            options=[],
            width=400,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
        )
        
        novo_dropdown.on_change = lambda ev, c=criterios_controls, n=nivel: on_prova_change(ev, n, c)
        
        criterios_controls.append({
            'prova': novo_dropdown,
        })
        
        # Atualizar a coluna de critérios no card
        for content in card.content.content.controls:
            if isinstance(content, ft.Column) and len(content.controls) > 0:
                if len(content.controls) > 0 and isinstance(content.controls[0], ft.Dropdown):
                    content.controls.append(novo_dropdown)
                    break
        
        atualizar_opcoes_disponiveis(nivel, criterios_controls)
        page.update()
    
    def criar_card_nivel(nivel):
        provas_base = listar_provas_do_concurso(conn, id_concurso, nivel)
        criterios_existentes = obter_criterios_por_nivel(conn, id_concurso, nivel)
        
        # Lista de controles
        criterios_controls = []
        
        # Carregar critérios existentes
        for i, crit in enumerate(criterios_existentes):
            id_prova = crit[2] if crit[2] else 0
            criterio_nome = crit[3] if crit[3] else ""
            
            # Verificar se é um critério fixo ou prova
            if id_prova > 0:
                valor_inicial = str(id_prova)
            else:
                valor_inicial = criterio_nome
            
            dropdown_prova = ft.Dropdown(
                label=f"Critério {i+1}",
                hint_text="Selecione a prova ou critério fixo",
                options=[],
                value=valor_inicial if valor_inicial else None,
                width=400,
                bgcolor="#2A2A3E",
                color=ft.Colors.WHITE,
            )
            
            dropdown_prova.on_change = lambda ev, c=criterios_controls, n=nivel: on_prova_change(ev, n, c)
            
            criterios_controls.append({
                'prova': dropdown_prova,
            })
        
        # Se não houver critérios, adicionar um vazio
        if len(criterios_controls) == 0:
            dropdown_prova = ft.Dropdown(
                label="Critério 1",
                hint_text="Selecione a prova ou critério fixo",
                options=[],
                width=400,
                bgcolor="#2A2A3E",
                color=ft.Colors.WHITE,
            )
            dropdown_prova.on_change = lambda ev, c=criterios_controls, n=nivel: on_prova_change(ev, n, c)
            criterios_controls.append({
                'prova': dropdown_prova,
            })
        
        # Atualizar opções baseado nos valores iniciais
        atualizar_opcoes_disponiveis(nivel, criterios_controls)
        
        # Criar a coluna de critérios
        criterios_column = ft.Column([c['prova'] for c in criterios_controls], spacing=10)
        
        def salvar_nivel(e):
            criterios_selecionados = []
            for control in criterios_controls:
                if control['prova'].value:
                    valor = control['prova'].value
                    # Verificar se é um ID de prova (número) ou critério fixo (texto)
                    if valor.isdigit():
                        # É um ID de prova
                        prova_nome = ""
                        for p in provas_base:
                            if str(p[0]) == valor:
                                prova_nome = p[1]
                                break
                        criterios_selecionados.append((int(valor), prova_nome))
                    else:
                        # É um critério fixo
                        criterios_selecionados.append((0, valor))
            
            sucesso = salvar_criterios(conn, id_concurso, nivel, criterios_selecionados)
            
            # Criar overlay de mensagem
            overlay_container = ft.Container(
                width=page.window.width,
                height=page.window.height,
                bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
                visible=True,
            )
            
            if sucesso:
                msg_card = ft.Container(
                    width=350,
                    bgcolor="#1E1E2E",
                    border_radius=15,
                    padding=25,
                    content=ft.Column([
                        ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=32, color=ft.Colors.GREEN_400), ft.Text("SUCESSO!", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                        ft.Divider(color=ft.Colors.GREY_800),
                        ft.Text(f"Critérios para o nível '{nivel}' salvos com sucesso!", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                        ft.Container(height=20),
                        ft.Row([
                            ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                        ], alignment=ft.MainAxisAlignment.CENTER),
                    ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                )
            else:
                msg_card = ft.Container(
                    width=350,
                    bgcolor="#1E1E2E",
                    border_radius=15,
                    padding=25,
                    content=ft.Column([
                        ft.Row([ft.Icon(ft.Icons.ERROR, size=32, color=ft.Colors.RED_400), ft.Text("ERRO!", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                        ft.Divider(color=ft.Colors.GREY_800),
                        ft.Text(f"Erro ao salvar critérios para o nível '{nivel}'", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                        ft.Container(height=20),
                        ft.Row([
                            ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                        ], alignment=ft.MainAxisAlignment.CENTER),
                    ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                )
            
            overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([msg_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
            
            def fechar_overlay():
                page.overlay.remove(overlay_container)
                page.update()
            
            page.overlay.append(overlay_container)
            page.update()
        
        def remover_nivel(e):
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
                    ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), ft.Text("CONFIRMAR REMOÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                    ft.Divider(color=ft.Colors.GREY_800),
                    ft.Text(f"Tem certeza que deseja remover os critérios do nível '{nivel}'?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                    ft.Container(height=25),
                    ft.Row([
                        ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                        ft.FilledButton("REMOVER", on_click=lambda ev: confirmar_remocao(), bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                    ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
                ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            )
            
            overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
            
            def fechar_overlay():
                page.overlay.remove(overlay_container)
                page.update()
            
            def confirmar_remocao():
                sucesso = salvar_criterios(conn, id_concurso, nivel, [])
                fechar_overlay()
                
                msg_overlay = ft.Container(
                    width=page.window.width,
                    height=page.window.height,
                    bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
                    visible=True,
                )
                
                if sucesso:
                    if nivel in controles_niveis:
                        del controles_niveis[nivel]
                    for card in niveis_container.controls[:]:
                        if hasattr(card, 'data') and card.data == nivel:
                            niveis_container.controls.remove(card)
                            break
                    
                    msg_card = ft.Container(
                        width=350,
                        bgcolor="#1E1E2E",
                        border_radius=15,
                        padding=25,
                        content=ft.Column([
                            ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=32, color=ft.Colors.GREEN_400), ft.Text("SUCESSO!", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                            ft.Divider(color=ft.Colors.GREY_800),
                            ft.Text(f"Critérios do nível '{nivel}' removidos com sucesso!", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                            ft.Container(height=20),
                            ft.Row([
                                ft.FilledButton("OK", on_click=lambda ev: fechar_msg_overlay(), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                            ], alignment=ft.MainAxisAlignment.CENTER),
                        ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    )
                else:
                    msg_card = ft.Container(
                        width=350,
                        bgcolor="#1E1E2E",
                        border_radius=15,
                        padding=25,
                        content=ft.Column([
                            ft.Row([ft.Icon(ft.Icons.ERROR, size=32, color=ft.Colors.RED_400), ft.Text("ERRO!", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                            ft.Divider(color=ft.Colors.GREY_800),
                            ft.Text(f"Erro ao remover critérios do nível '{nivel}'", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                            ft.Container(height=20),
                            ft.Row([
                                ft.FilledButton("OK", on_click=lambda ev: fechar_msg_overlay(), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                            ], alignment=ft.MainAxisAlignment.CENTER),
                        ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    )
                
                msg_overlay.content = ft.Column([ft.Container(expand=True), ft.Row([msg_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
                
                def fechar_msg_overlay():
                    page.overlay.remove(msg_overlay)
                    page.update()
                
                page.overlay.append(msg_overlay)
                page.update()
            
            page.overlay.append(overlay_container)
            page.update()
        
        # Criar o card
        card = ft.Card(
            elevation=2,
            content=ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Text(nivel, size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                        ft.Row([
                            ft.IconButton(
                                icon=ft.Icons.SAVE,
                                icon_color=ft.Colors.GREEN_400,
                                tooltip="Salvar critérios",
                                on_click=salvar_nivel,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE,
                                icon_color=ft.Colors.RED_400,
                                tooltip="Remover critérios",
                                on_click=remover_nivel,
                            ),
                        ], spacing=5),
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Divider(color=ft.Colors.GREY_800),
                    ft.Text("Critérios de desempate (em ordem de prioridade):", size=12, color=ft.Colors.GREY_400),
                    ft.Column([c['prova'] for c in criterios_controls], spacing=10),
                    ft.Row([
                        ft.TextButton(
                            "ADICIONAR CRITÉRIO",
                            icon=ft.Icons.ADD,
                            on_click=lambda e: adicionar_criterio(e, nivel, criterios_controls, card),
                        ),
                    ], alignment=ft.MainAxisAlignment.CENTER),
                ], spacing=15),
                padding=20,
                bgcolor="#1E1E2E",
                border_radius=10,
                width=550,
            ),
        )
        card.data = nivel
        controles_niveis[nivel] = criterios_controls
        niveis_container.controls.append(card)
    
    # Adicionar cards para níveis que já existem na CONCURSO_PROVA
    for nivel in niveis_disponiveis:
        criar_card_nivel(nivel)
    
    def limpar_todos(e):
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
                ft.Text("Tem certeza que deseja LIMPAR TODOS os critérios de desempate?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text("Esta ação removerá todos os critérios configurados para todos os níveis.", size=12, color=ft.Colors.ORANGE_400, text_align=ft.TextAlign.CENTER),
                ft.Text("Esta ação não pode ser desfeita.", size=11, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=25),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(), style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("LIMPAR TUDO", on_click=lambda ev: confirmar_limpeza(), bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        def fechar_overlay():
            page.overlay.remove(overlay_container)
            page.update()
        
        def confirmar_limpeza():
            sucesso, mensagem = limpar_todos_criterios(conn, id_concurso)
            fechar_overlay()
            
            msg_overlay = ft.Container(
                width=page.window.width,
                height=page.window.height,
                bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
                visible=True,
            )
            
            if sucesso:
                set_content(criterios_desempate_view(page, conn, set_content, titulo_concurso))
                
                msg_card = ft.Container(
                    width=400,
                    bgcolor="#1E1E2E",
                    border_radius=15,
                    padding=25,
                    content=ft.Column([
                        ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=32, color=ft.Colors.GREEN_400), ft.Text("SUCESSO!", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                        ft.Divider(color=ft.Colors.GREY_800),
                        ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                        ft.Container(height=20),
                        ft.Row([
                            ft.FilledButton("OK", on_click=lambda ev: fechar_msg_overlay(), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                        ], alignment=ft.MainAxisAlignment.CENTER),
                    ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                )
            else:
                msg_card = ft.Container(
                    width=400,
                    bgcolor="#1E1E2E",
                    border_radius=15,
                    padding=25,
                    content=ft.Column([
                        ft.Row([ft.Icon(ft.Icons.ERROR, size=32, color=ft.Colors.RED_400), ft.Text("ERRO!", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                        ft.Divider(color=ft.Colors.GREY_800),
                        ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                        ft.Container(height=20),
                        ft.Row([
                            ft.FilledButton("OK", on_click=lambda ev: fechar_msg_overlay(), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                        ], alignment=ft.MainAxisAlignment.CENTER),
                    ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                )
            
            msg_overlay.content = ft.Column([ft.Container(expand=True), ft.Row([msg_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
            
            def fechar_msg_overlay():
                page.overlay.remove(msg_overlay)
                page.update()
            
            page.overlay.append(msg_overlay)
            page.update()
        
        page.overlay.append(overlay_container)
        page.update()
    
    btn_limpar_todos = ft.FilledButton(
        "LIMPAR CRITÉRIOS DE DESEMPATE",
        icon=ft.Icons.DELETE_SWEEP,
        bgcolor=ft.Colors.RED_400,
        color=ft.Colors.WHITE,
        on_click=limpar_todos,
        width=330,
        height=45,
    )
    
    titulo_tela = ft.Text("CRITÉRIOS DE DESEMPATE", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    if not niveis_disponiveis:
        return ft.Container(
            content=ft.Column([
                ft.Container(height=20),
                ft.Row([ft.Icon(ft.Icons.SCALE, size=40, color=ft.Colors.BLUE_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
                ft.Container(height=10),
                ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=30),
                ft.Card(
                    elevation=2,
                    content=ft.Container(
                        content=ft.Column([
                            ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), ft.Text("ATENÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                            ft.Divider(color=ft.Colors.GREY_800),
                            ft.Text("Nenhum nível encontrado na tabela CONCURSO_PROVA.", size=14, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                            ft.Text("Cadastre as provas primeiro para definir os critérios de desempate.", size=12, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                        ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=30,
                        bgcolor="#1E1E2E",
                        border_radius=10,
                        width=500,
                    ),
                ),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True),
            expand=True,
            padding=20,
            bgcolor="#0A0E14",
        )
    
    return ft.Container(
        content=ft.Column([
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.SCALE, size=40, color=ft.Colors.BLUE_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            
            ft.Card(
                elevation=2,
                content=ft.Container(
                    content=ft.Column([
                        ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), ft.Text("INFORMAÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                        ft.Divider(color=ft.Colors.GREY_800),
                        ft.Text(
                            "📋 Configure os critérios de desempate para cada nível:\n\n"
                            "• Clique em 'ADICIONAR CRITÉRIO' para incluir novos critérios\n"
                            "• Selecione a prova ou critério fixo\n"
                            "• A ordem dos critérios segue a prioridade (1º, 2º, 3º...)\n"
                            "• Cada prova e cada critério fixo só pode ser usado uma vez",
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
            
            ft.Container(height=20),
            
            ft.Container(
                content=niveis_container,
                padding=10,
            ),
            
            ft.Container(height=20),
            
            ft.Row([btn_limpar_todos], alignment=ft.MainAxisAlignment.CENTER),
            
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True),
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )