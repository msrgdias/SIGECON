import flet as ft
from services.cargo_service import listar_cargos_db

def cargo_list(page, conn, set_content, atualizar_header_callback=None):
    # Estado da paginação
    pagina_atual = 1
    itens_por_pagina = 50
    total_cargos = 0
    total_paginas = 0
    
    # Recarregar dados
    todos_cargos = listar_cargos_db(conn)
    
    # Função para obter níveis únicos
    def obter_niveis_unicos():
        niveis = set()
        for cargo in todos_cargos:
            nivel = cargo[7] if cargo[7] else "Não informado"
            niveis.add(nivel)
        return sorted(list(niveis))
    
    # Filtros
    filtro_nome_field = ft.TextField(
        label="Filtrar por nome",
        hint_text="Digite o nome do cargo",
        expand=True,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
    )
    
    opcoes_niveis = ["TODOS"] + obter_niveis_unicos()
    filtro_nivel_field = ft.Dropdown(
        label="Filtrar por nível",
        options=[ft.dropdown.Option(n) for n in opcoes_niveis],
        value="TODOS",
        width=250,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
    )
    
    # Componentes de paginação
    btn_anterior = ft.IconButton(icon=ft.Icons.ARROW_BACK)
    texto_contador = ft.Text("Carregando...", size=12, color=ft.Colors.GREY_400)
    btn_proximo = ft.IconButton(icon=ft.Icons.ARROW_FORWARD)
    btn_aplicar = ft.FilledButton("Aplicar", icon=ft.Icons.SEARCH, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE)
    btn_limpar = ft.IconButton(icon=ft.Icons.CLEAR, icon_color=ft.Colors.RED_400)
    
    paginacao_row = ft.Row(
        [btn_anterior, texto_contador, btn_proximo],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=20,
    )
    
    filtros_container = ft.Container(
        content=ft.Column([
            ft.Row([filtro_nome_field, filtro_nivel_field], spacing=10, expand=True),
            ft.Row([btn_aplicar, btn_limpar], alignment=ft.MainAxisAlignment.END, spacing=10),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            paginacao_row,
        ], spacing=10),
        padding=15,
        bgcolor="#1E1E2E",
        border_radius=10,
        margin=ft.Margin(0, 0, 0, 10),
    )
    
    list_view = ft.ListView(spacing=8, expand=True)
    
    # Função para criar a tela de lista (usada para voltar da edição)
    def criar_tela_lista():
        """Cria uma nova instância da tela de lista"""
        return cargo_list(page, conn, set_content, atualizar_header_callback)
    
    def abrir_edicao(cargo):
        """Abre a tela de edição do cargo"""
        from views.cargo.editar import editar_cargo_view
        
        def voltar_para_lista():
            print("Voltando para lista - recriando tela")
            set_content(criar_tela_lista())
        
        set_content(editar_cargo_view(page, conn, cargo, voltar_para_lista, atualizar_header_callback))
    
    def carregar_pagina():
        nonlocal total_cargos, total_paginas
        filtro_nome = filtro_nome_field.value or ""
        filtro_nivel_val = filtro_nivel_field.value or "TODOS"
        
        # Filtrar dados
        cargos_filtrados = []
        for cargo in todos_cargos:
            nivel_cargo = cargo[7] if len(cargo) > 7 and cargo[7] else "Não informado"
            
            if filtro_nome and filtro_nome.lower() not in cargo[1].lower():
                continue
            if filtro_nivel_val != "TODOS" and filtro_nivel_val != nivel_cargo:
                continue
            cargos_filtrados.append(cargo)
        
        total_cargos = len(cargos_filtrados)
        total_paginas = (total_cargos + itens_por_pagina - 1) // itens_por_pagina if total_cargos > 0 else 1
        
        # Paginar
        inicio = (pagina_atual - 1) * itens_por_pagina
        fim = inicio + itens_por_pagina
        cargos_pagina = cargos_filtrados[inicio:fim]
        
        # Atualizar texto do contador
        texto_contador.value = f"Página {pagina_atual} de {total_paginas} | Total: {total_cargos} cargos"
        
        # Atualizar botões
        btn_anterior.disabled = (pagina_atual == 1)
        btn_proximo.disabled = (pagina_atual == total_paginas or total_paginas == 0)
        
        # Limpar e preencher a lista
        list_view.controls.clear()
        
        if not cargos_pagina:
            list_view.controls.append(
                ft.Container(
                    content=ft.Text("Nenhum cargo encontrado.", size=16, color=ft.Colors.GREY_400),
                    padding=50,
                )
            )
        else:
            for cargo in cargos_pagina:
                id_curso = cargo[0]
                curso = cargo[1]
                vagas = cargo[2] if cargo[2] else 0
                cota = cargo[3] if cargo[3] else 0
                objetiva = cargo[4]
                pratica = cargo[5]
                titulos = cargo[6]
                nivel = cargo[7] if len(cargo) > 7 and cargo[7] else "Não informado"
                cursotce = cargo[8] if len(cargo) > 8 and cargo[8] else ""
                
                # Definir cor do badge de nível
                nivel_color = {
                    'FUNDAMENTAL': ft.Colors.RED_400,
                    'MEDIO': ft.Colors.BLUE_400,
                    'SUPERIOR': ft.Colors.GREEN_400,
                    'SUPERIOR MAGISTERIO': ft.Colors.PURPLE_400,
                }.get(nivel.upper() if nivel else '', ft.Colors.GREY_500)
                
                # Badges para os tipos de prova
                badges = []
                if objetiva:
                    badges.append(
                        ft.Container(
                            content=ft.Text("Objetiva", size=11, color=ft.Colors.WHITE),
                            bgcolor=ft.Colors.BLUE_900,
                            padding=ft.Padding(8, 2, 8, 2),
                            border_radius=10,
                        )
                    )
                if pratica:
                    badges.append(
                        ft.Container(
                            content=ft.Text("Prática", size=11, color=ft.Colors.WHITE),
                            bgcolor=ft.Colors.BLUE_900,
                            padding=ft.Padding(8, 2, 8, 2),
                            border_radius=10,
                        )
                    )
                if titulos:
                    badges.append(
                        ft.Container(
                            content=ft.Text("Títulos", size=11, color=ft.Colors.WHITE),
                            bgcolor=ft.Colors.BLUE_900,
                            padding=ft.Padding(8, 2, 8, 2),
                            border_radius=10,
                        )
                    )
                # Badge CURSOTCE se existir
                if cursotce:
                    badges.append(
                        ft.Container(
                            content=ft.Text(f"TCE: {cursotce}", size=11, color=ft.Colors.WHITE),
                            bgcolor=ft.Colors.PURPLE_900,
                            padding=ft.Padding(8, 2, 8, 2),
                            border_radius=10,
                        )
                    )
                
                card = ft.Card(
                    content=ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Text(f"ID: {id_curso}", size=12, color=ft.Colors.GREY_400),
                                ft.IconButton(
                                    icon=ft.Icons.EDIT_OUTLINED,
                                    icon_color=ft.Colors.BLUE_400,
                                    icon_size=18,
                                    tooltip="Editar cargo",
                                    on_click=lambda e, c=cargo: abrir_edicao(c),
                                ),
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            ft.Text(curso, size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            ft.Row([
                                ft.Container(
                                    content=ft.Text(f"Nível: {nivel}", size=12, color=nivel_color),
                                    padding=ft.Padding(8, 3, 8, 3),
                                    bgcolor=ft.Colors.with_opacity(0.2, nivel_color),
                                    border_radius=12,
                                ),
                                ft.Text(f"Vagas: {vagas}", size=12, color=ft.Colors.GREY_400),
                                ft.Text(f"Cota: {cota}", size=12, color=ft.Colors.GREY_400),
                            ], spacing=10, wrap=True),
                            ft.Row(badges, spacing=8) if badges else ft.Container(height=0),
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
    
    def pagina_anterior(e):
        nonlocal pagina_atual
        if pagina_atual > 1:
            pagina_atual -= 1
            carregar_pagina()
    
    def pagina_proxima(e):
        nonlocal pagina_atual
        if pagina_atual < total_paginas:
            pagina_atual += 1
            carregar_pagina()
    
    def aplicar_filtros(e):
        nonlocal pagina_atual
        pagina_atual = 1
        carregar_pagina()
    
    def limpar_filtros(e):
        nonlocal pagina_atual
        filtro_nome_field.value = ""
        filtro_nivel_field.value = "TODOS"
        pagina_atual = 1
        page.update()
        carregar_pagina()
    
    btn_anterior.on_click = pagina_anterior
    btn_proximo.on_click = pagina_proxima
    btn_aplicar.on_click = aplicar_filtros
    btn_limpar.on_click = limpar_filtros
    
    # Carregar primeira página
    carregar_pagina()
    
    return ft.Column([filtros_container, list_view], expand=True, spacing=0)