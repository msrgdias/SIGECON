import flet as ft
from services.gabarito_service import (
    listar_cursos_para_gabarito,
    salvar_gabarito,
    verificar_gabarito_existente,
    excluir_gabarito,
    buscar_gabarito_existente
)
from datetime import datetime

def gabarito_view(page, conn, set_content, titulo_concurso):
    
    # Buscar ID do concurso atual
    cursor = conn.cursor()
    cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
    id_concurso = cursor.fetchone()[0]
    
    # Buscar todos os cursos
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            ID_CURSO,
            CURSO,
            CODIGO,
            NIVEL,
            TURNO
        FROM CURSOS
        WHERE ID_CONCURSO = ?
        ORDER BY CURSO
    """, (id_concurso,))
    todos_cursos = cursor.fetchall()
    
    print(f"Total de cursos encontrados: {len(todos_cursos)}")
    
    # Buscar níveis distintos
    cursor.execute("""
        SELECT DISTINCT NIVEL
        FROM CURSOS
        WHERE ID_CONCURSO = ? AND NIVEL IS NOT NULL AND NIVEL != '' AND NIVEL != ' '
        ORDER BY NIVEL
    """, (id_concurso,))
    niveis = cursor.fetchall()
    
    print(f"Níveis encontrados: {[nivel[0] for nivel in niveis]}")
    
    # Container para lista de cursos
    lista_cursos = ft.Column(spacing=15, scroll=ft.ScrollMode.AUTO)
    
    # Dicionários para armazenar os campos e botões
    gabaritos_fields = {}
    status_fields = {}
    char_count_fields = {}
    edit_buttons = {}
    delete_buttons = {}
    
    # Variável para controlar o filtro atual
    filtro_atual = "TODOS"
    
    def validar_gabarito(gabarito):
        """Valida se o gabarito contém apenas A,B,C,D,E,N"""
        if not gabarito or gabarito.strip() == "":
            return False, "Gabarito não pode estar vazio", 0
        
        gabarito_limpo = gabarito.strip().upper().replace(" ", "")
        
        caracteres_validos = set('ABCDEN')
        if not all(char in caracteres_validos for char in gabarito_limpo):
            return False, "Use apenas as letras: A, B, C, D, E, N", 0
        
        num_caracteres = len(gabarito_limpo)
        return True, gabarito_limpo, num_caracteres
    
    def atualizar_botoes_estado(id_curso, modo_edicao=False):
        """Atualiza a visibilidade dos botões conforme o estado"""
        btn_editar = edit_buttons.get(id_curso)
        btn_excluir = delete_buttons.get(id_curso)
        
        if btn_editar and btn_excluir:
            btn_editar.visible = not modo_edicao
            btn_excluir.visible = not modo_edicao
            page.update()
    
    def salvar_gabarito_automatico(id_curso):
        """Salva o gabarito automaticamente ao pressionar Enter"""
        campo = gabaritos_fields.get(id_curso)
        status_label = status_fields.get(id_curso)
        char_label = char_count_fields.get(id_curso)
        
        if not campo or not campo.value:
            if status_label:
                status_label.value = "❌ Informe o gabarito"
                status_label.color = ft.Colors.RED_400
                status_label.update()
            return
        
        valido, resultado, num_questoes = validar_gabarito(campo.value)
        
        if not valido:
            if status_label:
                status_label.value = f"❌ {resultado}"
                status_label.color = ft.Colors.RED_400
                status_label.update()
            return
        
        # Buscar o nome do curso
        curso_nome = ""
        for curso in todos_cursos:
            if curso[0] == id_curso:
                curso_nome = curso[1]
                break
        
        try:
            sucesso = salvar_gabarito(conn, id_curso, curso_nome, resultado, id_concurso, num_questoes)
            
            if sucesso:
                if status_label:
                    status_label.value = f"✓ Salvo! {num_questoes} questão(ões)"
                    status_label.color = ft.Colors.GREEN_400
                    status_label.update()
                if char_label:
                    char_label.value = f"📝 {num_questoes} questão(ões) salva(s)"
                    char_label.color = ft.Colors.BLUE_400
                    char_label.update()
                
                campo.read_only = True
                campo.bgcolor = "#1A1A2E"
                campo.update()
                
                atualizar_botoes_estado(id_curso, modo_edicao=False)
                
            else:
                if status_label:
                    status_label.value = "❌ Erro ao salvar"
                    status_label.color = ft.Colors.RED_400
                    status_label.update()
        except Exception as ex:
            print(f"Erro: {str(ex)}")
            if status_label:
                status_label.value = f"❌ Erro: {str(ex)[:50]}"
                status_label.color = ft.Colors.RED_400
                status_label.update()
    
    def on_gabarito_change(e, id_curso):
        """Evento chamado quando o texto do gabarito muda"""
        campo = gabaritos_fields.get(id_curso)
        char_label = char_count_fields.get(id_curso)
        
        if campo and char_label:
            texto = campo.value or ""
            texto_filtrado = ''.join([c for c in texto.upper() if c in 'ABCDEN'])
            if texto != texto_filtrado:
                campo.value = texto_filtrado
                campo.update()
            
            num_chars = len(texto_filtrado)
            if num_chars > 0:
                char_label.value = f"📝 {num_chars} questão(ões)"
                char_label.color = ft.Colors.GREEN_400
            else:
                char_label.value = "📝 Nenhum caractere"
                char_label.color = ft.Colors.GREY_500
            
            char_label.update()
    
    def excluir_gabarito_curso(e, id_curso):
        """Exclui o gabarito do curso"""
        try:
            sucesso = excluir_gabarito(conn, id_curso)
            
            if sucesso:
                campo = gabaritos_fields.get(id_curso)
                status_label = status_fields.get(id_curso)
                char_label = char_count_fields.get(id_curso)
                
                if campo:
                    campo.value = ""
                    campo.read_only = False
                    campo.bgcolor = "#2A2A3E"
                    campo.update()
                
                if status_label:
                    status_label.value = "⏳ Aguardando cadastro"
                    status_label.color = ft.Colors.GREY_400
                    status_label.update()
                
                if char_label:
                    char_label.value = "📝 Nenhum caractere"
                    char_label.color = ft.Colors.GREY_500
                    char_label.update()
                
                atualizar_botoes_estado(id_curso, modo_edicao=True)
                
                page.update()
        except Exception as ex:
            print(f"Erro ao excluir: {str(ex)}")
    
    def editar_gabarito(e, id_curso):
        """Permite editar o gabarito existente"""
        campo = gabaritos_fields.get(id_curso)
        status_label = status_fields.get(id_curso)
        char_label = char_count_fields.get(id_curso)
        
        if campo:
            campo.read_only = False
            campo.bgcolor = "#2A2A3E"
            campo.update()
            
            atualizar_botoes_estado(id_curso, modo_edicao=True)
        
        if status_label:
            status_label.value = "✎ Editando gabarito..."
            status_label.color = ft.Colors.BLUE_400
            status_label.update()
        
        if char_label:
            char_label.value = "📝 Editando..."
            char_label.color = ft.Colors.ORANGE_400
            char_label.update()
        
        page.update()
    
    def aplicar_filtro(e):
        """Aplica o filtro selecionado"""
        nonlocal filtro_atual
        filtro_atual = filtro_dropdown.value
        print(f"Aplicando filtro: {filtro_atual}")
        carregar_cursos_filtrados()
    
    def carregar_cursos_filtrados():
        """Carrega os cursos com base no filtro selecionado"""
        nivel_filtro = filtro_atual
        
        # Limpar lista atual
        lista_cursos.controls.clear()
        gabaritos_fields.clear()
        status_fields.clear()
        char_count_fields.clear()
        edit_buttons.clear()
        delete_buttons.clear()
        
        # Filtrar cursos
        cursos_filtrados = []
        for curso in todos_cursos:
            id_curso, nome_curso, codigo, nivel_curso, turno = curso
            
            nivel_curso_str = nivel_curso.strip().upper() if nivel_curso else ""
            
            if nivel_filtro == "TODOS" or nivel_curso_str == nivel_filtro.upper():
                cursos_filtrados.append(curso)
        
        # Se não encontrou cursos com o filtro, mostrar aviso
        if len(cursos_filtrados) == 0 and nivel_filtro != "TODOS":
            lista_cursos.controls.append(
                ft.Container(
                    content=ft.Text(
                        f"Nenhum curso encontrado com o nível '{nivel_filtro}'",
                        size=14,
                        color=ft.Colors.ORANGE_400,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    padding=20,
                    alignment=ft.alignment.center,
                )
            )
            page.update()
            return
        
        # Construir cards para cada curso filtrado (mantendo o design original)
        for curso in cursos_filtrados:
            id_curso = curso[0]
            nome_curso = curso[1]
            codigo = curso[2] or ""
            nivel_curso = curso[3] or "NÃO INFORMADO"
            turno_curso = curso[4] or ""
            
            existe = verificar_gabarito_existente(conn, id_curso)
            gabarito_existente, num_questoes_existente = buscar_gabarito_existente(conn, id_curso)
            
            gabarito_limpo = gabarito_existente if gabarito_existente else ""
            
            # Campo de texto para o gabarito - DESIGN ORIGINAL
            campo_gabarito = ft.TextField(
                label=f"Gabarito - {codigo}",
                hint_text="Digite e pressione ENTER para salvar",
                value=gabarito_limpo if existe else "",
                width=450,
                bgcolor="#2A2A3E" if not existe else "#1A1A2E",
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
                focused_border_color=ft.Colors.BLUE_300,
                text_style=ft.TextStyle(size=13, weight=ft.FontWeight.BOLD),
                text_align=ft.TextAlign.CENTER,
                read_only=existe,
                content_padding=ft.padding.all(10),
                on_change=lambda e, cid=id_curso: on_gabarito_change(e, cid),
                on_submit=lambda e, cid=id_curso: salvar_gabarito_automatico(cid),
                max_length=50,
            )
            
            # Botões de ação - DESIGN ORIGINAL
            btn_editar = ft.IconButton(
                icon=ft.Icons.EDIT,
                icon_color=ft.Colors.ORANGE_400,
                tooltip="Editar Gabarito",
                visible=existe,
                on_click=lambda e, cid=id_curso: editar_gabarito(e, cid)
            )
            
            btn_excluir = ft.IconButton(
                icon=ft.Icons.DELETE,
                icon_color=ft.Colors.RED_400,
                tooltip="Excluir Gabarito",
                visible=existe,
                on_click=lambda e, cid=id_curso: excluir_gabarito_curso(e, cid)
            )
            
            btn_salvar = ft.IconButton(
                icon=ft.Icons.SAVE,
                icon_color=ft.Colors.BLUE_400,
                tooltip="Salvar Gabarito (Enter)",
                visible=not existe,
                on_click=lambda e, cid=id_curso: salvar_gabarito_automatico(cid)
            )
            
            # Armazenar botões
            edit_buttons[id_curso] = btn_editar
            delete_buttons[id_curso] = btn_excluir
            
            # Label para mostrar número de caracteres
            if existe and num_questoes_existente > 0:
                char_label = ft.Text(
                    f"📝 {num_questoes_existente} questão(ões) salva(s)",
                    size=11,
                    color=ft.Colors.BLUE_400,
                )
            else:
                char_label = ft.Text(
                    "📝 Nenhum caractere",
                    size=11,
                    color=ft.Colors.GREY_500,
                )
            
            status_label = ft.Text(
                "✓ Gabarito cadastrado" if existe else "⏳ Aguardando cadastro",
                size=11,
                color=ft.Colors.GREEN_400 if existe else ft.Colors.GREY_400,
            )
            
            # Armazenar nos dicionários
            gabaritos_fields[id_curso] = campo_gabarito
            status_fields[id_curso] = status_label
            char_count_fields[id_curso] = char_label
            
            # Card do curso - DESIGN ORIGINAL
            card_curso = ft.Card(
                elevation=2,
                content=ft.Container(
                    bgcolor="#1E1E2E",
                    border_radius=10,
                    padding=15,
                    content=ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(
                                        f"{codigo} - {nome_curso[:60]}{'...' if len(nome_curso) > 60 else ''}",
                                        size=13,
                                        weight=ft.FontWeight.W_500,
                                        color=ft.Colors.WHITE,
                                    ),
                                    ft.Text(
                                        f"Nível: {nivel_curso}",
                                        size=10,
                                        color=ft.Colors.BLUE_400,
                                    ),
                                    status_label,
                                ],
                                spacing=3,
                                expand=True,
                            ),
                            ft.Column(
                                [
                                    ft.Row(
                                        [
                                            campo_gabarito,
                                            btn_salvar,
                                            btn_editar,
                                            btn_excluir,
                                        ],
                                        alignment=ft.MainAxisAlignment.END,
                                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    ),
                                    char_label,
                                ],
                                spacing=3,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ),
            )
            
            lista_cursos.controls.append(card_curso)
        
        page.update()
    
    # Criar o dropdown de filtro
    opcoes_filtro = [ft.dropdown.Option("TODOS", "📋 Todos os Níveis")]
    for nivel in niveis:
        if nivel[0]:
            opcoes_filtro.append(ft.dropdown.Option(nivel[0], f"📌 {nivel[0]}"))
    
    filtro_dropdown = ft.Dropdown(
        label="Selecione o Nível",
        options=opcoes_filtro,
        value="TODOS",
        width=280,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        content_padding=ft.padding.symmetric(horizontal=12, vertical=12),
        border_radius=10,
    )
    
    # Botão de aplicar filtro
    btn_aplicar_filtro = ft.ElevatedButton(
        "Aplicar Filtro",
        icon=ft.Icons.FILTER_LIST,
        bgcolor=ft.Colors.BLUE_400,
        color=ft.Colors.WHITE,
        on_click=aplicar_filtro,
        width=150,
    )
    
    # Carregar cursos inicialmente
    carregar_cursos_filtrados()
    
    def voltar():
        from views.dashboard import dashboard_view
        set_content(dashboard_view(page, conn, set_content, titulo_concurso))
    
    return ft.Container(
        content=ft.Column(
            [
                ft.Container(height=20),
                ft.Row(
                    [
                        ft.Icon(ft.Icons.QUESTION_ANSWER, size=40, color=ft.Colors.BLUE_400),
                        ft.Text(
                            "Cadastro de Gabaritos",
                            size=28,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.WHITE,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                ft.Container(height=10),
                ft.Text(
                    f"Concurso: {titulo_concurso}",
                    size=14,
                    color=ft.Colors.GREY_400,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Container(height=20),
                # Filtro por nível
                ft.Row(
                    [
                        ft.Icon(ft.Icons.FILTER_LIST, color=ft.Colors.BLUE_400),
                        ft.Text("Filtrar por Nível:", size=14, color=ft.Colors.WHITE),
                        filtro_dropdown,
                        btn_aplicar_filtro,
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=10,
                ),
                ft.Container(height=15),
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(
                                "Informe o gabarito para cada cargo:",
                                size=16,
                                weight=ft.FontWeight.W_500,
                                color=ft.Colors.BLUE_400,
                            ),
                            ft.Text(
                                "Digite apenas as letras: A, B, C, D, E, N e pressione ENTER para salvar",
                                size=12,
                                color=ft.Colors.GREY_500,
                            ),
                            ft.Text(
                                "O sistema conta automaticamente o número de questões e salva no banco",
                                size=11,
                                color=ft.Colors.GREY_600,
                            ),
                            ft.Text(
                                "Após salvar, clique nos botões ✏️ (editar) ou 🗑️ (excluir) ao lado do campo",
                                size=10,
                                color=ft.Colors.ORANGE_400,
                            ),
                        ],
                        spacing=5,
                    ),
                    padding=ft.padding.only(left=20),
                ),
                ft.Container(height=15),
                ft.Container(
                    content=lista_cursos,
                    expand=True,
                    padding=10,
                    bgcolor="#0A0E14",
                    border_radius=10,
                ),
                ft.Container(height=10),
                ft.Row(
                    [
                        ft.ElevatedButton(
                            "Voltar ao Dashboard",
                            icon=ft.Icons.ARROW_BACK,
                            bgcolor=ft.Colors.GREY_800,
                            color=ft.Colors.WHITE,
                            on_click=lambda e: voltar(),
                            width=200,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                ft.Container(height=20),
            ],
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        expand=True,
    )