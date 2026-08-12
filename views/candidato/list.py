import flet as ft
from services.candidato_service import (
    listar_candidatos_db_paginado, 
    listar_cargos_para_candidato,
    contar_candidatos
)

def candidato_list(page, conn, set_content):
    cargos = listar_cargos_para_candidato(conn)
    cargos_dict = {c[0]: c[1] for c in cargos}
    
    pagina_atual = 1
    itens_por_pagina = 50
    total_candidatos = 0
    total_paginas = 0
    
    def formatar_telefone(numero):
        if not numero or numero == "Não informado" or len(str(numero)) < 10:
            return numero or "Não informado"
        num_str = str(numero).replace("-", "").replace("(", "").replace(")", "").replace(" ", "")
        if len(num_str) == 10:
            return f"({num_str[:2]}) {num_str[2:6]}-{num_str[6:]}"
        elif len(num_str) == 11:
            return f"({num_str[:2]}) {num_str[2:7]}-{num_str[7:]}"
        return numero
    
    def formatar_cpf(cpf_num):
        if not cpf_num or cpf_num == "Não informado" or len(str(cpf_num)) != 11:
            return cpf_num or "Não informado"
        cpf_str = str(cpf_num).replace(".", "").replace("-", "")
        if len(cpf_str) == 11:
            return f"{cpf_str[:3]}.{cpf_str[3:6]}.{cpf_str[6:9]}-{cpf_str[9:]}"
        return cpf_num
    
    def formatar_data(data):
        if not data or data == "Não informado":
            return "Não informado"
        data_str = str(data)
        if len(data_str) == 10 and '-' in data_str:
            partes = data_str.split('-')
            return f"{partes[2]}/{partes[1]}/{partes[0]}"
        return data_str
    
    # Função para criar uma nova instância da lista (usada ao voltar da edição)
    def criar_tela_lista():
        return candidato_list(page, conn, set_content)
    
    def abrir_edicao(candidato):
        """Abre a tela de edição do candidato"""
        from views.candidato.editar import editar_candidato_view
        
        def voltar_para_lista():
            print("Voltando para lista - recriando tela")
            set_content(criar_tela_lista())
        
        set_content(editar_candidato_view(page, conn, candidato, voltar_para_lista, cargos, None))
    
    # Filtros
    filtro_nome_field = ft.TextField(
        label="Filtrar por nome", 
        hint_text="Digite o nome", 
        expand=True, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE, 
        border_color=ft.Colors.BLUE_400,
    )
    
    opcoes_cargo_filtro = ["TODOS"] + list(cargos_dict.values())
    filtro_cargo_field = ft.Dropdown(
        label="Filtrar por cargo", 
        options=[ft.dropdown.Option(o) for o in opcoes_cargo_filtro], 
        value="TODOS", 
        width=250, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE, 
        border_color=ft.Colors.BLUE_400,
    )
    
    btn_anterior = ft.IconButton(icon=ft.Icons.ARROW_BACK)
    texto_contador = ft.Text("Carregando...", size=12, color=ft.Colors.GREY_400)
    btn_proximo = ft.IconButton(icon=ft.Icons.ARROW_FORWARD)
    btn_aplicar = ft.ElevatedButton("Aplicar", icon=ft.Icons.SEARCH, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE)
    btn_limpar = ft.IconButton(icon=ft.Icons.CLEAR, icon_color=ft.Colors.RED_400)
    
    paginacao_row = ft.Row(
        [btn_anterior, texto_contador, btn_proximo],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=20,
    )
    
    filtros_container = ft.Container(
        content=ft.Column([
            ft.Row([filtro_nome_field, filtro_cargo_field], spacing=10, expand=True),
            ft.Row([btn_aplicar, btn_limpar], alignment=ft.MainAxisAlignment.END, spacing=10),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            paginacao_row,
        ], spacing=10),
        padding=15,
        bgcolor="#1E1E2E",
        border_radius=10,
        margin=ft.margin.only(bottom=10, left=10, right=10),
    )
    
    list_view = ft.ListView(spacing=8, expand=True)
    main_container = ft.Column([filtros_container, list_view], expand=True, spacing=0)
    
    def carregar_pagina():
        nonlocal total_candidatos, total_paginas
        filtro_nome = filtro_nome_field.value or ""
        filtro_cargo_val = filtro_cargo_field.value or "TODOS"
        
        total_candidatos = contar_candidatos(conn, filtro_nome, filtro_cargo_val)
        total_paginas = (total_candidatos + itens_por_pagina - 1) // itens_por_pagina if total_candidatos > 0 else 1
        texto_contador.value = f"Página {pagina_atual} de {total_paginas} | Total: {total_candidatos} candidatos"
        btn_anterior.disabled = (pagina_atual == 1)
        btn_proximo.disabled = (pagina_atual == total_paginas or total_paginas == 0)
        
        candidatos = listar_candidatos_db_paginado(conn, pagina_atual, itens_por_pagina, filtro_nome, filtro_cargo_val)
        list_view.controls.clear()
        
        if not candidatos:
            list_view.controls.append(ft.Container(content=ft.Text("Nenhum candidato encontrado.", size=16, color=ft.Colors.GREY_400), padding=50))
        else:
            for c in candidatos:
                id_insc = c[0]
                nome = c[1] or "Não informado"
                telefone = formatar_telefone(c[2])
                celular = formatar_telefone(c[3])
                email = c[4] or "Não informado"
                cartao_insc = c[5] or "Não informado"
                cpf = formatar_cpf(c[6])
                cargo = c[7] or "Não informado"
                sexo = c[8] or "Não informado"
                datanasc = formatar_data(c[9]) if c[9] else "Não informado"
                rg_numero = c[10] or "Não informado"
                deficiencia = c[11] or "Não informado"
                necessidade = c[12] or "Não informado"
                
                # Criar tupla com todos os dados do candidato para edição
                candidato_data = (id_insc, nome, telefone, celular, email, cartao_insc, cpf, cargo,
                                 sexo, datanasc, rg_numero, deficiencia, necessidade)
                
                # Definir cor do sexo
                sexo_color = ft.Colors.BLUE_400 if sexo == "M" else ft.Colors.PINK_400 if sexo == "F" else ft.Colors.GREY_400
                
                # Badge para deficiência
                def_badge = None
                if deficiencia == "Desejo concorrer às vagas destinadas a candidatos com deficiência":
                    def_badge = ft.Container(
                        content=ft.Text("PCD - Desejo concorrer às vagas", size=10, color=ft.Colors.WHITE),
                        bgcolor=ft.Colors.ORANGE_700,
                        padding=ft.padding.symmetric(horizontal=8, vertical=2),
                        border_radius=10,
                    )
                
                # Badge para necessidade especial
                need_badge = None
                if necessidade and necessidade != "Não informado" and necessidade != "NÃO" and necessidade != "NAO":
                    need_badge = ft.Container(
                        content=ft.Text("Necessidade Especial", size=10, color=ft.Colors.WHITE),
                        bgcolor=ft.Colors.GREEN_700,
                        padding=ft.padding.symmetric(horizontal=8, vertical=2),
                        border_radius=10,
                    )
                
                card = ft.Card(
                    content=ft.Container(
                        content=ft.Column([
                            # Linha 1: ID e botão editar
                            ft.Row([
                                ft.Text(f"#{id_insc}", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                                ft.IconButton(
                                    icon=ft.Icons.EDIT,
                                    icon_color=ft.Colors.BLUE_400,
                                    icon_size=18,
                                    tooltip="Editar candidato",
                                    on_click=lambda e, data=candidato_data: abrir_edicao(data),
                                ),
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            
                            # Linha 2: Nome e Sexo
                            ft.Row([
                                ft.Text(nome, size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, expand=True),
                                ft.Container(
                                    content=ft.Text(sexo, size=12, color=sexo_color),
                                    padding=ft.padding.symmetric(horizontal=8, vertical=2),
                                    bgcolor=ft.Colors.with_opacity(0.2, sexo_color),
                                    border_radius=12,
                                ),
                            ], alignment=ft.MainAxisAlignment.START),
                            
                            # Linha 3: Cargo
                            ft.Text(f"Cargo: {cargo}", size=12, color=ft.Colors.GREY_400),
                            
                            # Linha 4: Data Nascimento e RG
                            ft.Row([
                                ft.Row([ft.Icon(ft.Icons.CAKE, size=14, color=ft.Colors.PURPLE_400), 
                                        ft.Text(f"Nasc: {datanasc}", size=11, color=ft.Colors.GREY_300)], spacing=5),
                                ft.Row([ft.Icon(ft.Icons.ASSIGNMENT_IND, size=14, color=ft.Colors.CYAN_400), 
                                        ft.Text(f"RG: {rg_numero}", size=11, color=ft.Colors.GREY_300)], spacing=5),
                            ], spacing=15, wrap=True),
                            
                            # Linha 5: Telefone, Celular e Email
                            ft.Row([
                                ft.Row([ft.Icon(ft.Icons.PHONE, size=14, color=ft.Colors.GREEN_400), ft.Text(telefone, size=12, color=ft.Colors.GREY_300)], spacing=5),
                                ft.Row([ft.Icon(ft.Icons.PHONE_ANDROID, size=14, color=ft.Colors.BLUE_400), ft.Text(celular, size=12, color=ft.Colors.GREY_300)], spacing=5),
                                ft.Row([ft.Icon(ft.Icons.EMAIL, size=14, color=ft.Colors.ORANGE_400), ft.Text(email, size=12, color=ft.Colors.GREY_300)], spacing=5),
                            ], spacing=10, wrap=True),
                            
                            # Linha 6: Cartão, CPF e Badges
                            ft.Row([
                                ft.Row([ft.Icon(ft.Icons.ASSIGNMENT, size=14, color=ft.Colors.PURPLE_400), ft.Text(f"Cartão: {cartao_insc}", size=12, color=ft.Colors.GREY_300)], spacing=5),
                                ft.Row([ft.Icon(ft.Icons.BADGE, size=14, color=ft.Colors.RED_400), ft.Text(f"CPF: {cpf}", size=12, color=ft.Colors.GREY_300)], spacing=5),
                                def_badge if def_badge else ft.Container(),
                                need_badge if need_badge else ft.Container(),
                            ], spacing=10, wrap=True),
                            
                        ], spacing=6),
                        padding=12,
                        bgcolor="#1E1E2E",
                        border_radius=10,
                    ),
                    elevation=2,
                    margin=ft.margin.symmetric(vertical=4, horizontal=10),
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
        filtro_cargo_field.value = "TODOS"
        pagina_atual = 1
        page.update()
        carregar_pagina()
    
    btn_anterior.on_click = pagina_anterior
    btn_proximo.on_click = pagina_proxima
    btn_aplicar.on_click = aplicar_filtros
    btn_limpar.on_click = limpar_filtros
    
    carregar_pagina()
    return main_container