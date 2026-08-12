import flet as ft
from services.candidato_service import (
    listar_candidatos_db_paginado, 
    atualizar_candidato, 
    listar_cargos_para_candidato,
    contar_candidatos
)

def candidato_list(page, conn, set_content):
    # Recarregar cargos
    cargos = listar_cargos_para_candidato(conn)
    cargos_dict = {c[0]: c[1] for c in cargos}
    
    # Estado da paginação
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
    
    # Criar componentes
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
            ft.Row([filtro_nome_field, filtro_cargo_field], spacing=10, expand=True),
            ft.Row([btn_aplicar, btn_limpar], alignment=ft.MainAxisAlignment.END, spacing=10),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            paginacao_row,
        ], spacing=10),
        padding=15,
        bgcolor="#1E1E2E",
        border_radius=10,
        margin=ft.Margin(0, 0, 0, 10),
    )
    
    # Container principal que será recriado
    main_column = ft.Column(expand=True, spacing=0)
    list_view = ft.ListView(spacing=8, expand=True)
    main_column.controls.append(filtros_container)
    main_column.controls.append(list_view)
    
    def carregar_pagina():
        nonlocal total_candidatos, total_paginas
        filtro_nome = filtro_nome_field.value or ""
        filtro_cargo_val = filtro_cargo_field.value or "TODOS"
        
        print(f"Carregando página {pagina_atual}")  # Debug
        
        # Contar total
        total_candidatos = contar_candidatos(conn, filtro_nome, filtro_cargo_val)
        total_paginas = (total_candidatos + itens_por_pagina - 1) // itens_por_pagina if total_candidatos > 0 else 1
        
        # Atualizar texto do contador
        texto_contador.value = f"Página {pagina_atual} de {total_paginas} | Total: {total_candidatos} candidatos"
        
        # Atualizar botões de paginação
        btn_anterior.disabled = (pagina_atual == 1)
        btn_proximo.disabled = (pagina_atual == total_paginas or total_paginas == 0)
        
        # Carregar dados da página atual
        candidatos = listar_candidatos_db_paginado(
            conn, pagina_atual, itens_por_pagina, 
            filtro_nome, filtro_cargo_val
        )
        
        print(f"Encontrados {len(candidatos)} candidatos")  # Debug
        
        # Limpar e preencher a lista
        list_view.controls.clear()
        
        if not candidatos:
            list_view.controls.append(
                ft.Container(
                    content=ft.Text("Nenhum candidato encontrado.", size=16, color=ft.Colors.GREY_400),
                    padding=50,
                )
            )
        else:
            for candidato in candidatos:
                id_insc = candidato[0]
                nome = candidato[1] or "Não informado"
                telefone = formatar_telefone(candidato[2])
                celular = formatar_telefone(candidato[3])
                email = candidato[4] or "Não informado"
                cartao_insc = candidato[5] or "Não informado"
                cpf = formatar_cpf(candidato[6])
                cargo = candidato[7] or "Não informado"
                
                # Criar tupla com todos os dados do candidato para edição
                candidato_completo = (
                    id_insc,
                    nome,
                    formatar_telefone(candidato[2]),
                    formatar_telefone(candidato[3]),
                    email,
                    cartao_insc,
                    cpf,
                    cargo,
                    candidato[8] or "Não informado",  # sexo
                    formatar_data(candidato[9]) if candidato[9] else "Não informado",  # datanasc
                    candidato[10] or "Não informado",  # rg_numero
                    candidato[11] or "Não informado",  # deficiencia
                    candidato[12] or "Não informado",  # necessidade
                    candidato[13] if len(candidato) > 13 else None  # id_curso
                )
                
                # Definir cor do sexo
                sexo = candidato[8] or "Não informado"
                sexo_color = ft.Colors.BLUE_400 if sexo == "M" else ft.Colors.PINK_400 if sexo == "F" else ft.Colors.GREY_400
                
                # Badge para deficiência
                def_badge = None
                if candidato[11] == "Desejo concorrer às vagas destinadas a candidatos com deficiência":
                    def_badge = ft.Container(
                        content=ft.Text("PCD", size=10, color=ft.Colors.WHITE),
                        bgcolor=ft.Colors.ORANGE_700,
                        padding=ft.Padding(8, 2, 8, 2),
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
                                    on_click=lambda e, data=candidato_completo: abrir_tela_edicao(data),
                                ),
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            
                            # Linha 2: Nome
                            ft.Text(nome, size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            
                            # Linha 3: Cargo
                            ft.Text(f"Cargo: {cargo}", size=12, color=ft.Colors.GREY_400),
                            
                            # Linha 4: Telefone, Celular e Email
                            ft.Row([
                                ft.Row([ft.Icon(ft.Icons.PHONE, size=14, color=ft.Colors.GREEN_400), ft.Text(telefone, size=12, color=ft.Colors.GREY_300)], spacing=5),
                                ft.Row([ft.Icon(ft.Icons.PHONE_ANDROID, size=14, color=ft.Colors.BLUE_400), ft.Text(celular, size=12, color=ft.Colors.GREY_300)], spacing=5),
                                ft.Row([ft.Icon(ft.Icons.EMAIL, size=14, color=ft.Colors.ORANGE_400), ft.Text(email, size=12, color=ft.Colors.GREY_300)], spacing=5),
                            ], spacing=10, wrap=True),
                            
                            # Linha 5: Cartão, CPF e Badges
                            ft.Row([
                                ft.Row([ft.Icon(ft.Icons.ASSIGNMENT, size=14, color=ft.Colors.PURPLE_400), ft.Text(f"Cartão: {cartao_insc}", size=12, color=ft.Colors.GREY_300)], spacing=5),
                                ft.Row([ft.Icon(ft.Icons.BADGE, size=14, color=ft.Colors.RED_400), ft.Text(f"CPF: {cpf}", size=12, color=ft.Colors.GREY_300)], spacing=5),
                                def_badge if def_badge else ft.Container(),
                                ft.Container(
                                    content=ft.Text(sexo, size=12, color=sexo_color),
                                    padding=ft.Padding(8, 2, 8, 2),
                                    bgcolor=ft.Colors.with_opacity(0.2, sexo_color),
                                    border_radius=12,
                                ) if sexo != "Não informado" else ft.Container(),
                            ], spacing=10, wrap=True),
                            
                        ], spacing=8),
                        padding=12,
                        bgcolor="#1E1E2E",
                        border_radius=10,
                    ),
                    elevation=2,
                    margin=ft.Margin(0, 5, 0, 5),
                )
                list_view.controls.append(card)
        
        page.update()
    
    def abrir_tela_edicao(candidato_data):
        """Abre a tela de edição do candidato com todos os campos"""
        from views.candidato.editar import editar_candidato_view
        
        def voltar_para_lista():
            print("Voltando para lista - recriando tela")
            # Recriar a tela de lista completamente
            nova_lista = candidato_list(page, conn, set_content)
            page.controls.clear()
            page.add(nova_lista)
            page.update()
        
        set_content(editar_candidato_view(page, conn, candidato_data, voltar_para_lista, cargos, None))
    
    def abrir_modal_edicao(id_insc):
        """Abre modal de edição simples"""
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT NOME, TELEFONE, CELULAR, EMAIL, CARTAO_INSC, CPF, ID_CURSO,
                       SEXO, DATANASC, RG_NUMERO, DEFICIENCIA, NESSECIDADE
                FROM CANDIDATO_INSCRICAO WHERE ID_INSC = ?
            """, (id_insc,))
            dados = cursor.fetchone()
            
            if not dados:
                return
            
            # Encontrar nome do cargo
            cargo_atual = ""
            for c in cargos:
                if c[0] == dados[6]:
                    cargo_atual = c[1]
                    break
            
            # Campos do formulário
            campo_nome = ft.TextField(
                value=dados[0] or "", 
                label="Nome Completo", 
                width=450, 
                bgcolor="#2A2A3E", 
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            campo_telefone = ft.TextField(
                value=dados[1] or "", 
                label="Telefone", 
                width=160, 
                bgcolor="#2A2A3E", 
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            campo_celular = ft.TextField(
                value=dados[2] or "", 
                label="Celular", 
                width=160, 
                bgcolor="#2A2A3E", 
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            campo_email = ft.TextField(
                value=dados[3] or "", 
                label="E-mail", 
                width=250, 
                bgcolor="#2A2A3E", 
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            campo_cartao = ft.TextField(
                value=dados[4] or "", 
                label="Cartão de Inscrição", 
                width=160, 
                bgcolor="#2A2A3E", 
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            campo_cpf = ft.TextField(
                value=dados[5] or "", 
                label="CPF", 
                width=160, 
                bgcolor="#2A2A3E", 
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            
            dropdown_sexo = ft.Dropdown(
                label="Sexo",
                value=dados[7] if dados[7] else "",
                options=[
                    ft.dropdown.Option("M", "Masculino"),
                    ft.dropdown.Option("F", "Feminino"),
                ],
                width=120,
                bgcolor="#2A2A3E",
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            
            campo_datanasc = ft.TextField(
                value=dados[8].strftime("%d/%m/%Y") if dados[8] else "",
                label="Data Nascimento",
                hint_text="DD/MM/AAAA",
                width=140,
                bgcolor="#2A2A3E",
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            
            campo_rg = ft.TextField(
                value=dados[9] or "",
                label="RG",
                width=160,
                bgcolor="#2A2A3E",
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            
            dropdown_deficiencia = ft.Dropdown(
                label="Deficiência",
                value=dados[10] if dados[10] else "NÃO",
                options=[
                    ft.dropdown.Option("NÃO", "Não"),
                    ft.dropdown.Option("Desejo concorrer às vagas destinadas a candidatos com deficiência", "Sim - PCD"),
                ],
                expand=True,
                bgcolor="#2A2A3E",
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            
            campo_necessidade = ft.TextField(
                value=dados[11] or "",
                label="Necessidade Especial",
                hint_text="Descreva a necessidade especial",
                expand=True,
                bgcolor="#2A2A3E",
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            
            dropdown_cargo = ft.Dropdown(
                label="Cargo",
                value=cargo_atual,
                options=[ft.dropdown.Option(c[1]) for c in cargos],
                width=300,
                bgcolor="#2A2A3E",
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
            )
            
            def salvar(e):
                # Encontrar ID do cargo selecionado
                id_curso = None
                for c in cargos:
                    if c[1] == dropdown_cargo.value:
                        id_curso = c[0]
                        break
                
                # Converter data
                data_nasc = None
                if campo_datanasc.value:
                    try:
                        partes = campo_datanasc.value.split('/')
                        if len(partes) == 3:
                            from datetime import datetime
                            data_nasc = datetime(int(partes[2]), int(partes[1]), int(partes[0])).date()
                    except:
                        pass
                
                sucesso = atualizar_candidato(
                    conn, id_insc, 
                    campo_nome.value, 
                    campo_telefone.value,
                    campo_celular.value, 
                    campo_email.value, 
                    campo_cartao.value,
                    campo_cpf.value, 
                    id_curso,
                    dropdown_sexo.value, 
                    data_nasc,
                    campo_rg.value, 
                    dropdown_deficiencia.value, 
                    campo_necessidade.value
                )
                
                if sucesso:
                    dialog.open = False
                    page.update()
                    carregar_pagina()
                    page.snack_bar = ft.SnackBar(
                        ft.Text(f"✓ Candidato #{id_insc} atualizado!"), 
                        bgcolor=ft.Colors.GREEN_700
                    )
                    page.snack_bar.open = True
                    page.update()
                else:
                    page.snack_bar = ft.SnackBar(
                        ft.Text(f"❌ Erro ao atualizar candidato!"), 
                        bgcolor=ft.Colors.RED_700
                    )
                    page.snack_bar.open = True
                    page.update()
            
            def cancelar(e):
                dialog.open = False
                page.update()
            
            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text(f"Editar Candidato #{id_insc}", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                content=ft.Container(
                    content=ft.Column([
                        campo_nome,
                        ft.Row([campo_telefone, campo_celular, dropdown_sexo], spacing=10),
                        ft.Row([campo_email, campo_cartao], spacing=10),
                        ft.Row([campo_cpf, campo_rg, campo_datanasc], spacing=10),
                        ft.Row([dropdown_cargo], spacing=10),
                        dropdown_deficiencia,
                        campo_necessidade,
                    ], spacing=15),
                    width=700,
                    padding=15,
                    bgcolor="#1E1E2E",
                    border_radius=10,
                ),
                actions=[
                    ft.TextButton("Cancelar", on_click=cancelar),
                    ft.FilledButton("Salvar", on_click=salvar, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            page.dialog = dialog
            dialog.open = True
            page.update()
            
        except Exception as ex:
            print(f"Erro ao abrir modal: {ex}")
            import traceback
            traceback.print_exc()
            page.snack_bar = ft.SnackBar(ft.Text(f"❌ Erro: {str(ex)[:50]}"), bgcolor=ft.Colors.RED_700)
            page.snack_bar.open = True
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
    
    # Atribuir eventos
    btn_anterior.on_click = pagina_anterior
    btn_proximo.on_click = pagina_proxima
    btn_aplicar.on_click = aplicar_filtros
    btn_limpar.on_click = limpar_filtros
    
    # Carregar primeira página
    carregar_pagina()
    
    return main_column