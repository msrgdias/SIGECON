import flet as ft
from services.atendimento_especial_service import (
    listar_cursos_com_candidatos_especiais,
    listar_candidatos_atendimento_por_curso,
    atualizar_status_atendimento,
    obter_id_concurso,
    obter_resumo_avaliacoes,
    buscar_candidato_por_cpf,
    listar_cursos_para_atendimento,
    listar_tipos_atendimento_disponiveis,
    verificar_existencia_tipos_atendimento,
    obter_descricao_tipo_atendimento
)


def atendimento_especial_view(page, conn, set_content, titulo_concurso):
    """Tela para gerenciar candidatos com atendimento especial"""
    
    # Obter ID do concurso atual
    id_concurso = obter_id_concurso(conn)
    print(f"ID do Concurso atual: {id_concurso}")
    
    # Estado
    cargo_selecionado = None
    candidatos_atual = []
    tipos_atendimento = []
    tem_tipos_cadastrados = False
    
    # Carregar tipos de atendimento da tabela
    def carregar_tipos_atendimento():
        nonlocal tipos_atendimento, tem_tipos_cadastrados
        tipos_atendimento = listar_tipos_atendimento_disponiveis(conn, id_concurso)
        tem_tipos_cadastrados = verificar_existencia_tipos_atendimento(conn, id_concurso)
        
        if not tem_tipos_cadastrados:
            print("⚠️ Nenhum tipo de atendimento cadastrado!")
    
    # Componentes
    dropdown_cargo = ft.Dropdown(
        label="SELECIONE O CARGO",
        hint_text="Escolha um cargo que possui candidatos com atendimento especial",
        width=550,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(12, 12, 12, 12),
        border_radius=10,
    )
    
    # Botão para carregar candidatos
    btn_carregar = ft.FilledButton(
        "CARREGAR",
        icon=ft.Icons.SEARCH,
        bgcolor=ft.Colors.BLUE_400,
        color=ft.Colors.WHITE,
        on_click=lambda e: carregar_candidatos(),
        width=160,
        height=45,
    )
    
    # Container para a lista de candidatos
    lista_candidatos = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)
    
    # Texto de status e informações
    status_text = ft.Text("", size=13, color=ft.Colors.GREY_400)
    info_text = ft.Text("", size=12, color=ft.Colors.BLUE_400)
    total_text = ft.Text("", size=12, color=ft.Colors.GREEN_400)
    
    # Resumo de avaliações
    resumo_deferidos = ft.Text("0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)
    resumo_indeferidos = ft.Text("0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_400)
    resumo_pendentes = ft.Text("0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_400)
    resumo_total = ft.Text("0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    def atualizar_resumo_geral():
        """Atualiza o resumo geral do concurso"""
        try:
            resumo = obter_resumo_avaliacoes(conn, id_concurso)
            resumo_deferidos.value = str(resumo['deferidos'])
            resumo_indeferidos.value = str(resumo['indeferidos'])
            resumo_pendentes.value = str(resumo['pendentes'])
            resumo_total.value = str(resumo['total'])
            page.update()
            print(f"Resumo atualizado: {resumo}")
        except Exception as e:
            print(f"Erro ao atualizar resumo geral: {e}")
            import traceback
            traceback.print_exc()
    
    def fechar_overlay(overlay):
        if overlay in page.overlay:
            page.overlay.remove(overlay)
            page.update()
    
    def mostrar_mensagem_sem_tipos():
        """Mostra diálogo informando que é necessário cadastrar tipos de atendimento"""
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        def ir_para_cadastro(e):
            fechar_overlay(overlay_container)
            from views.cadastro.atendimento_tipo import atendimento_tipo_view
            set_content(atendimento_tipo_view(page, conn, set_content, titulo_concurso))
        
        def cancelar(e):
            fechar_overlay(overlay_container)
        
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
                ft.Text("Nenhum tipo de atendimento especial cadastrado!", size=14, 
                       color=ft.Colors.ORANGE_400, text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.BOLD),
                ft.Text("Para deferir um candidato, é necessário cadastrar os tipos de atendimento primeiro.", 
                       size=12, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=cancelar, 
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600)), 
                                     expand=True),
                    ft.FilledButton("CADASTRAR TIPOS", on_click=ir_para_cadastro, 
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
    
    def abrir_dialogo_adicionar_manual(e):
        """Abre diálogo para adicionar candidato manualmente"""
        
        # Verificar se existem tipos cadastrados
        if not tem_tipos_cadastrados:
            mostrar_mensagem_sem_tipos()
            return
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        # Campo para CPF
        campo_cpf = ft.TextField(
            label="CPF DO CANDIDATO",
            hint_text="Digite apenas números (ex: 12345678900)",
            width=350,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
            input_filter=ft.NumbersOnlyInputFilter(),
            max_length=11,
        )
        
        # Container para informações do candidato
        info_candidato = ft.Column(spacing=5, visible=False)
        texto_nome = ft.Text("", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
        texto_curso = ft.Text("", size=12, color=ft.Colors.GREY_400)
        texto_necessidade = ft.Text("", size=12, color=ft.Colors.BLUE_400)
        
        info_candidato.controls.extend([texto_nome, texto_curso, texto_necessidade])
        
        # Dropdown para selecionar tipo de atendimento (da tabela)
        opcoes_tipos = [ft.dropdown.Option(str(t[0]), t[1]) for t in tipos_atendimento]
        dropdown_deficiencia = ft.Dropdown(
            label="TIPO DE ATENDIMENTO",
            hint_text="Selecione o tipo de atendimento",
            options=opcoes_tipos,
            width=350,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
        )
        
        # Botões de ação
        btn_buscar = ft.FilledButton(
            "BUSCAR",
            icon=ft.Icons.SEARCH,
            bgcolor=ft.Colors.BLUE_400,
            color=ft.Colors.WHITE,
        )
        
        btn_deferir = ft.FilledButton(
            "DEFERIR",
            icon=ft.Icons.CHECK_CIRCLE,
            bgcolor=ft.Colors.GREEN_700,
            color=ft.Colors.WHITE,
            disabled=True,
            width=150,
        )
        
        btn_indeferir = ft.FilledButton(
            "INDEFERIR",
            icon=ft.Icons.CANCEL,
            bgcolor=ft.Colors.RED_700,
            color=ft.Colors.WHITE,
            disabled=True,
            width=150,
        )
        
        # Variáveis para armazenar dados do candidato
        candidato_encontrado = {"id_insc": None, "nome": None, "cpf": None, "necessidade": None, "id_curso": None}
        
        def buscar_candidato(e):
            cpf = campo_cpf.value
            if not cpf or len(cpf) != 11:
                mostrar_erro("Digite um CPF válido com 11 dígitos!")
                return
            
            # Limpar dados anteriores
            info_candidato.visible = False
            btn_deferir.disabled = True
            btn_indeferir.disabled = True
            page.update()
            
            # Buscar candidato
            candidato = buscar_candidato_por_cpf(conn, cpf, id_concurso)
            
            if candidato:
                id_insc = candidato[0]
                nome = candidato[1]
                cpf_ret = candidato[2]
                necessidade_original = candidato[3] or "Não informada"
                id_curso = candidato[4]
                nome_curso = candidato[5] or "Não informado"
                atendimento_existente = candidato[6] if len(candidato) > 6 and candidato[6] else ""
                status_existente = candidato[7] if len(candidato) > 7 and candidato[7] else ""
                
                candidato_encontrado["id_insc"] = id_insc
                candidato_encontrado["nome"] = nome
                candidato_encontrado["cpf"] = cpf_ret
                candidato_encontrado["necessidade"] = necessidade_original
                candidato_encontrado["id_curso"] = id_curso
                
                # Montar texto da necessidade
                texto_necessidade_valor = necessidade_original
                
                # Verificar se já existe atendimento cadastrado
                if atendimento_existente:
                    texto_necessidade_valor = f"(Atendimento já cadastrado: {atendimento_existente})"
                    # Se já tem atendimento, preencher o dropdown automaticamente
                    for tipo in tipos_atendimento:
                        if tipo[1] == atendimento_existente:
                            dropdown_deficiencia.value = str(tipo[0])
                            break
                
                texto_nome.value = f"Nome: {nome}"
                texto_curso.value = f"Curso: {nome_curso}"
                texto_necessidade.value = f"Necessidade: {texto_necessidade_valor}"
                
                info_candidato.visible = True
                
                # Se já foi deferido ou indeferido, desabilitar botões apropriadamente
                if status_existente == "SIM":
                    btn_deferir.disabled = True
                    btn_indeferir.disabled = False
                    page.snack_bar = ft.SnackBar(
                        ft.Text(f"⚠️ Candidato já DEFERIDO! Atendimento: {atendimento_existente}"),
                        bgcolor=ft.Colors.ORANGE_700,
                        duration=3000,
                    )
                elif status_existente == "NAO":
                    btn_deferir.disabled = False
                    btn_indeferir.disabled = True
                    page.snack_bar = ft.SnackBar(
                        ft.Text(f"⚠️ Candidato já INDEFERIDO!"),
                        bgcolor=ft.Colors.ORANGE_700,
                        duration=3000,
                    )
                else:
                    btn_deferir.disabled = False
                    btn_indeferir.disabled = False
                    page.snack_bar = ft.SnackBar(
                        ft.Text(f"✓ Candidato encontrado!"),
                        bgcolor=ft.Colors.GREEN_700,
                        duration=2000,
                    )
            else:
                texto_nome.value = "Candidato não encontrado!"
                texto_curso.value = "Verifique o CPF e tente novamente"
                info_candidato.visible = True
                page.snack_bar = ft.SnackBar(
                    ft.Text("✗ Candidato não encontrado!"),
                    bgcolor=ft.Colors.RED_700,
                    duration=3000,
                )
            
            page.snack_bar.open = True
            page.update()
        
        def processar_deferimento_manual(status):
            if not dropdown_deficiencia.value and status == "SIM":
                mostrar_erro("Selecione o tipo de atendimento!")
                return
            
            id_insc = candidato_encontrado["id_insc"]
            cpf = candidato_encontrado["cpf"]
            id_curso = candidato_encontrado["id_curso"]
            
            # Obter a DESCRIÇÃO do tipo de atendimento selecionado
            tipo_descricao = ""
            for tipo in tipos_atendimento:
                if str(tipo[0]) == dropdown_deficiencia.value:
                    tipo_descricao = tipo[1]
                    break
            
            if not id_insc:
                mostrar_erro("Candidato não encontrado!")
                return
            
            if status == "SIM":
                deficiencia = tipo_descricao
                necessidade = tipo_descricao
            else:
                deficiencia = ""
                necessidade = ""
            
            sucesso = atualizar_status_atendimento(conn, id_insc, id_concurso, cpf, id_curso, 
                                                    status, deficiencia, necessidade)
            
            if sucesso:
                fechar_overlay(overlay_container)
                atualizar_resumo_geral()
                if cargo_selecionado:
                    carregar_candidatos()
                mostrar_sucesso(f"Candidato {'DEFERIDO' if status == 'SIM' else 'INDEFERIDO'} com sucesso!")
            else:
                mostrar_erro("Erro ao processar candidato!")
        
        btn_buscar.on_click = buscar_candidato
        btn_deferir.on_click = lambda e: processar_deferimento_manual("SIM")
        btn_indeferir.on_click = lambda e: processar_deferimento_manual("NAO")
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.PERSON_ADD, size=32, color=ft.Colors.BLUE_400), 
                       ft.Text("ADICIONAR CANDIDATO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                campo_cpf,
                btn_buscar,
                ft.Divider(color=ft.Colors.GREY_800),
                info_candidato,
                dropdown_deficiencia,
                ft.Container(height=10),
                ft.Row([
                    btn_deferir,
                    btn_indeferir,
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
                ft.Row([
                    ft.OutlinedButton("FECHAR", on_click=lambda ev: fechar_overlay(overlay_container), 
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600)), 
                                     expand=True),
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
    
    def carregar_cargos():
        try:
            cargos = listar_cursos_com_candidatos_especiais(conn, id_concurso)
            print(f"Total de cargos com candidatos especiais: {len(cargos)}")
            
            opcoes = [ft.dropdown.Option("", "📋 SELECIONE UM CARGO...")]
            for cargo in cargos:
                opcoes.append(ft.dropdown.Option(str(cargo[0]), f"{cargo[0]} - {cargo[1]}"))
                print(f"Cargo: {cargo[0]} - {cargo[1]}")
            
            dropdown_cargo.options = opcoes
            dropdown_cargo.value = ""
            page.update()
            
            if len(cargos) == 0:
                status_text.value = "⚠️ Nenhum cargo com candidatos de atendimento especial encontrado!"
                status_text.color = ft.Colors.ORANGE_400
                page.update()
                
        except Exception as e:
            print(f"Erro ao carregar cargos: {e}")
            status_text.value = f"❌ Erro ao carregar cargos: {str(e)[:50]}"
            status_text.color = ft.Colors.RED_400
            page.update()
    
    def carregar_candidatos():
        nonlocal cargo_selecionado, candidatos_atual
        
        if not dropdown_cargo.value or dropdown_cargo.value == "":
            mostrar_erro("Selecione um cargo primeiro!")
            return
        
        cargo_selecionado = int(dropdown_cargo.value)
        
        # Buscar o nome completo do cargo
        cargo_nome_completo = ""
        for opt in dropdown_cargo.options:
            if opt.key == dropdown_cargo.value:
                texto_completo = opt.text
                cargo_nome_completo = texto_completo.split(" - ", 1)[1] if " - " in texto_completo else texto_completo
                break
        
        status_text.value = f"⏳ Carregando candidatos com atendimento especial..."
        status_text.color = ft.Colors.BLUE_400
        info_text.value = f"📌 Cargo selecionado: {cargo_nome_completo}"
        total_text.value = ""
        lista_candidatos.controls.clear()
        page.update()
        
        try:
            candidatos_atual = listar_candidatos_atendimento_por_curso(conn, id_concurso, cargo_selecionado)
            print(f"Candidatos encontrados: {len(candidatos_atual)}")
            
            if len(candidatos_atual) > 0:
                total_text.value = f"📊 Total: {len(candidatos_atual)} candidato(s)"
                total_text.color = ft.Colors.GREEN_400
                status_text.value = "✓ Carregado com sucesso!"
                status_text.color = ft.Colors.GREEN_400
            else:
                total_text.value = "📊 Nenhum candidato encontrado"
                total_text.color = ft.Colors.ORANGE_400
                status_text.value = "ℹ️ Nenhum candidato com atendimento especial para este cargo"
                status_text.color = ft.Colors.ORANGE_400
            
            atualizar_lista(cargo_nome_completo)
            
        except Exception as e:
            print(f"Erro ao carregar candidatos: {e}")
            import traceback
            traceback.print_exc()
            status_text.value = f"❌ Erro ao carregar candidatos: {str(e)[:50]}"
            status_text.color = ft.Colors.RED_400
            total_text.value = ""
            page.update()
    
    def mostrar_erro(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"❌ {mensagem}"), bgcolor=ft.Colors.RED_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def mostrar_sucesso(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"✓ {mensagem}"), bgcolor=ft.Colors.GREEN_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def abrir_dialogo_deferimento(candidato, id_insc, cpf, necessidade, status_atual):
        """Abre diálogo para selecionar o tipo de atendimento ao deferir"""
        
        # Verificar se existem tipos cadastrados
        if not tem_tipos_cadastrados:
            mostrar_mensagem_sem_tipos()
            return
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        # Dropdown com os tipos da tabela ATENDIMENTO_ESPECIAL_TIPOS
        opcoes_tipos = [ft.dropdown.Option(str(t[0]), t[1]) for t in tipos_atendimento]
        dropdown_deficiencia = ft.Dropdown(
            label="SELECIONE O TIPO DE ATENDIMENTO",
            hint_text="Escolha o tipo de atendimento especial",
            options=opcoes_tipos,
            width=400,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
        )
        
        def confirmar(e):
            if not dropdown_deficiencia.value:
                mostrar_erro("Selecione o tipo de atendimento especial!")
                return
            
            # Buscar a descrição do tipo selecionado
            tipo_descricao = ""
            for tipo in tipos_atendimento:
                if str(tipo[0]) == dropdown_deficiencia.value:
                    tipo_descricao = tipo[1]
                    break
            
            processar_deferimento(id_insc, cpf, necessidade, "SIM", status_atual, tipo_descricao)
            fechar_overlay(overlay_container)
        
        def cancelar(e):
            fechar_overlay(overlay_container)
        
        confirm_card = ft.Container(
            width=500,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=32, color=ft.Colors.GREEN_400), 
                       ft.Text("DEFERIR ATENDIMENTO ESPECIAL", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Candidato: {candidato['nome']}", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Text(f"INSCRIÇÃO: {id_insc} | CPF: {cpf}", size=12, color=ft.Colors.GREY_400),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Necessidade informada:", size=13, color=ft.Colors.BLUE_400),
                ft.Text(necessidade if necessidade else "Não informada", size=12, color=ft.Colors.WHITE),
                ft.Divider(color=ft.Colors.GREY_800),
                dropdown_deficiencia,
                ft.Container(height=10),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=cancelar, 
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600)), 
                                     expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=confirmar, 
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
    
    def abrir_dialogo_indeferimento(candidato, id_insc, cpf, necessidade, status_atual):
        """Abre diálogo para confirmar indeferimento"""
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        def confirmar(e):
            processar_deferimento(id_insc, cpf, necessidade, "NAO", status_atual, "")
            fechar_overlay(overlay_container)
        
        def cancelar(e):
            fechar_overlay(overlay_container)
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), 
                       ft.Text("INDEFERIR ATENDIMENTO ESPECIAL", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Candidato: {candidato['nome']}", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Text(f"INSCRIÇÃO: {id_insc} | CPF: {cpf}", size=12, color=ft.Colors.GREY_400),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Necessidade informada:", size=13, color=ft.Colors.BLUE_400),
                ft.Text(necessidade if necessidade else "Não informada", size=12, color=ft.Colors.WHITE),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Tem certeza que deseja INDEFERIR este atendimento?", size=14, 
                       color=ft.Colors.ORANGE_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=10),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=cancelar, 
                                     style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600)), 
                                     expand=True),
                    ft.FilledButton("INDEFERIR", on_click=confirmar, 
                                   bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, expand=True),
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
    
    def atualizar_lista(cargo_nome=""):
        lista_candidatos.controls.clear()
        
        if not candidatos_atual:
            lista_candidatos.controls.append(
                ft.Container(
                    content=ft.Text("Nenhum candidato com atendimento especial encontrado para este cargo.", 
                                   size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                    padding=50,
                    alignment=ft.alignment.center,
                )
            )
        else:
            for candidato in candidatos_atual:
                id_insc = candidato[0]
                nome = candidato[1] or "Não informado"
                carteira = candidato[2] or "-"
                cpf = candidato[3] or "Não informado"
                necessidade = candidato[4] or ""
                status_atual = candidato[5] if len(candidato) > 5 and candidato[5] else "PENDENTE"
                tipo_deficiencia = candidato[7] if len(candidato) > 7 and candidato[7] else ""
                
                # Definir cor do status
                if status_atual == "SIM":
                    status_color = ft.Colors.GREEN_400
                    status_text_val = "DEFERIDO"
                elif status_atual == "NAO":
                    status_color = ft.Colors.RED_400
                    status_text_val = "INDEFERIDO"
                else:
                    status_color = ft.Colors.ORANGE_400
                    status_text_val = "PENDENTE"
                
                candidato_obj = {"nome": nome, "inscricao": id_insc, "cpf": cpf}
                
                card = ft.Card(
                    elevation=2,
                    content=ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Column([
                                    ft.Text(nome.upper(), size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    ft.Text(f"INSCRIÇÃO: {id_insc} | CARTEIRA: {carteira} | CPF: {cpf}", size=11, color=ft.Colors.GREY_400),
                                    ft.Text(f"NECESSIDADE: {necessidade if necessidade else 'Não informada'}", size=11, color=ft.Colors.BLUE_400),
                                    ft.Text(f"ATENDIMENTO: {tipo_deficiencia if tipo_deficiencia else 'Não definido'}", size=11, color=ft.Colors.PURPLE_400) if status_atual == "SIM" else ft.Container(),
                                ], expand=True),
                                ft.Container(
                                    content=ft.Text(status_text_val, size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    bgcolor=status_color,
                                    padding=ft.Padding(12, 6, 12, 6),
                                    border_radius=15,
                                ),
                            ]),
                            ft.Divider(color=ft.Colors.GREY_800),
                            ft.Row([
                                ft.FilledButton(
                                    "DEFERIR",
                                    icon=ft.Icons.CHECK_CIRCLE,
                                    bgcolor=ft.Colors.GREEN_700,
                                    color=ft.Colors.WHITE,
                                    on_click=lambda e, i=id_insc, c=cpf, n=necessidade, s_atual=status_atual, obj=candidato_obj: 
                                        abrir_dialogo_deferimento(obj, i, c, n, s_atual) if s_atual != "SIM" else mostrar_erro("Candidato já deferido!"),
                                    expand=True,
                                    height=40,
                                    disabled=status_atual == "SIM",
                                ),
                                ft.FilledButton(
                                    "INDEFERIR",
                                    icon=ft.Icons.CANCEL,
                                    bgcolor=ft.Colors.RED_700,
                                    color=ft.Colors.WHITE,
                                    on_click=lambda e, i=id_insc, c=cpf, n=necessidade, s_atual=status_atual, obj=candidato_obj: 
                                        abrir_dialogo_indeferimento(obj, i, c, n, s_atual) if s_atual != "NAO" else mostrar_erro("Candidato já indeferido!"),
                                    expand=True,
                                    height=40,
                                    disabled=status_atual == "NAO",
                                ),
                            ], spacing=15),
                        ], spacing=10),
                        padding=15,
                        bgcolor="#1E1E2E",
                        border_radius=10,
                    ),
                )
                lista_candidatos.controls.append(card)
        
        page.update()
    
    def processar_deferimento(id_insc, cpf, necessidade, status, status_atual, tipo_deficiencia):
        if (status == "SIM" and status_atual == "SIM") or (status == "NAO" and status_atual == "NAO"):
            mostrar_erro(f"Candidato #{id_insc} já está {status}!")
            return
        
        print(f"Processando candidato {id_insc} com status {status} - Tipo: {tipo_deficiencia}")
        
        # Para DEFERIDO: DEFICIENCIA = tipo_deficiencia, NECESSIDADE = tipo_deficiencia
        # Para INDEFERIDO: DEFICIENCIA = "", NECESSIDADE = ""
        if status == "SIM":
            deficiencia = tipo_deficiencia
            necessidade_para_salvar = tipo_deficiencia
        else:
            deficiencia = ""
            necessidade_para_salvar = ""
        
        sucesso = atualizar_status_atendimento(conn, id_insc, id_concurso, cpf, cargo_selecionado, 
                                                status, deficiencia, necessidade_para_salvar)
        
        if sucesso:
            for i, candidato in enumerate(candidatos_atual):
                if candidato[0] == id_insc:
                    lista_candidato = list(candidato)
                    if len(lista_candidato) > 5:
                        lista_candidato[5] = status
                    else:
                        lista_candidato.append(status)
                    if len(lista_candidato) > 7:
                        lista_candidato[7] = tipo_deficiencia if status == "SIM" else ""
                    else:
                        lista_candidato.append(tipo_deficiencia if status == "SIM" else "")
                    candidatos_atual[i] = tuple(lista_candidato)
                    break
            
            cargo_nome_completo = ""
            for opt in dropdown_cargo.options:
                if opt.key == str(cargo_selecionado):
                    texto_completo = opt.text
                    cargo_nome_completo = texto_completo.split(" - ", 1)[1] if " - " in texto_completo else texto_completo
                    break
            
            atualizar_lista(cargo_nome_completo)
            atualizar_resumo_geral()
            
            if status == "SIM":
                mostrar_sucesso(f"Candidato #{id_insc} DEFERIDO com atendimento: {tipo_deficiencia}!")
            else:
                mostrar_sucesso(f"Candidato #{id_insc} INDEFERIDO com sucesso!")
        else:
            mostrar_erro(f"Erro ao processar candidato #{id_insc}!")
    
    # Carregar tipos de atendimento
    carregar_tipos_atendimento()
    
    # Título centralizado em CAIXA ALTA
    titulo_tela = ft.Text("ATENDIMENTO ESPECIAL", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Card de resumo de avaliações
    card_resumo = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.BAR_CHART, size=16, color=ft.Colors.BLUE_400), 
                       ft.Text("RESUMO DE AVALIAÇÕES DO CONCURSO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Container(
                        content=ft.Column([ft.Text("DEFERIDOS", size=11, color=ft.Colors.GREEN_400), resumo_deferidos], 
                                        spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=10,
                        bgcolor="#1E1E2E",
                        border_radius=8,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Column([ft.Text("INDEFERIDOS", size=11, color=ft.Colors.RED_400), resumo_indeferidos], 
                                        spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=10,
                        bgcolor="#1E1E2E",
                        border_radius=8,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Column([ft.Text("PENDENTES", size=11, color=ft.Colors.ORANGE_400), resumo_pendentes], 
                                        spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=10,
                        bgcolor="#1E1E2E",
                        border_radius=8,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Column([ft.Text("TOTAL", size=11, color=ft.Colors.WHITE), resumo_total], 
                                        spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=10,
                        bgcolor="#1E1E2E",
                        border_radius=8,
                        expand=True,
                    ),
                ], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
            ], spacing=10),
            padding=15,
            bgcolor="#1E1E2E",
            border_radius=10,
        ),
    )
    
    # Card de seleção de cargo
    card_selecao = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WORK, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("SELECIONAR CARGO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    dropdown_cargo,
                    btn_carregar,
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=800,
        ),
    )
    
    # Botão ADICIONAR MANUALMENTE
    btn_adicionar = ft.FilledButton(
        "ADICIONAR MANUALMENTE",
        icon=ft.Icons.PERSON_ADD,
        bgcolor=ft.Colors.PURPLE_400,
        color=ft.Colors.WHITE,
        on_click=abrir_dialogo_adicionar_manual,
        width=300,
        height=45,
    )
    
    # Carregar resumo geral e cargos
    atualizar_resumo_geral()
    carregar_cargos()
    
    return ft.Container(
        content=ft.Column([
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.ACCESSIBILITY, size=40, color=ft.Colors.PURPLE_400), titulo_tela], 
                   alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            
            ft.Row([card_resumo], alignment=ft.MainAxisAlignment.CENTER),
            
            ft.Container(height=20),
            
            ft.Row([card_selecao], alignment=ft.MainAxisAlignment.CENTER),
            
            ft.Container(height=15),
            
            ft.Row([btn_adicionar], alignment=ft.MainAxisAlignment.CENTER),
            
            ft.Container(height=15),
            
            ft.Row([info_text], alignment=ft.MainAxisAlignment.CENTER),
            
            ft.Container(height=5),
            
            ft.Row([total_text], alignment=ft.MainAxisAlignment.CENTER),
            
            ft.Container(height=5),
            
            ft.Row([status_text], alignment=ft.MainAxisAlignment.CENTER),
            
            ft.Container(height=15),
            
            ft.Container(
                content=lista_candidatos,
                expand=True,
                padding=10,
                bgcolor="#0A0E14",
                border_radius=10,
            ),
            
            ft.Container(height=10),
            
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True),
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )