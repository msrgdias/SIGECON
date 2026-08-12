import flet as ft
from services.pcd_service import (
    listar_cargos_com_cota_pcd,
    listar_candidatos_pcd_por_cargo,
    atualizar_status_pcd,
    obter_id_concurso,
    obter_resumo_avaliacoes_pcd
)

def candidatos_pcd_view(page, conn, set_content, titulo_concurso):
    
    # Obter ID do concurso atual
    id_concurso = obter_id_concurso(conn)
    print(f"ID do Concurso atual: {id_concurso}")
    
    # Estado
    cargo_selecionado = None
    candidatos_atual = []
    
    # Componentes
    dropdown_cargo = ft.Dropdown(
        label="SELECIONE O CARGO",
        hint_text="Escolha um cargo com vaga PCD",
        width=550,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.padding.symmetric(horizontal=12, vertical=12),
        border_radius=10,
    )
    
    # Botão para carregar candidatos
    btn_carregar = ft.ElevatedButton(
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
    
    # Resumo de avaliações - valores que serão atualizados
    resumo_deferidos = ft.Text("0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)
    resumo_indeferidos = ft.Text("0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_400)
    resumo_pendentes = ft.Text("0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_400)
    resumo_total = ft.Text("0", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    def atualizar_resumo_geral():
        """Atualiza o resumo geral do concurso para candidatos PCD"""
        try:
            resumo = obter_resumo_avaliacoes_pcd(conn, id_concurso)
            print(f"Resumo PCD obtido: {resumo}")
            resumo_deferidos.value = str(resumo['deferidos'])
            resumo_indeferidos.value = str(resumo['indeferidos'])
            resumo_pendentes.value = str(resumo['pendentes'])
            resumo_total.value = str(resumo['total'])
            page.update()
        except Exception as e:
            print(f"Erro ao atualizar resumo geral PCD: {e}")
    
    def carregar_cargos():
        try:
            cargos = listar_cargos_com_cota_pcd(conn)
            print(f"Total de cargos com cota PCD: {len(cargos)}")
            
            opcoes = [ft.dropdown.Option("", "📋 SELECIONE UM CARGO...")]
            for cargo in cargos:
                opcoes.append(ft.dropdown.Option(str(cargo[0]), f"{cargo[0]} - {cargo[1]}"))
                print(f"Cargo: {cargo[0]} - {cargo[1]}")
            
            dropdown_cargo.options = opcoes
            dropdown_cargo.value = ""
            page.update()
            
            if len(cargos) == 0:
                status_text.value = "⚠️ Nenhum cargo com vaga PCD encontrado!"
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
        
        status_text.value = f"⏳ Carregando candidatos PCD..."
        status_text.color = ft.Colors.BLUE_400
        info_text.value = f"📌 Cargo selecionado: {cargo_nome_completo}"
        total_text.value = ""
        lista_candidatos.controls.clear()
        page.update()
        
        try:
            candidatos_atual = listar_candidatos_pcd_por_cargo(conn, cargo_selecionado, id_concurso)
            print(f"Candidatos encontrados: {len(candidatos_atual)}")
            
            if len(candidatos_atual) > 0:
                total_text.value = f"📊 Total: {len(candidatos_atual)} candidato(s)"
                total_text.color = ft.Colors.GREEN_400
                status_text.value = "✓ Carregado com sucesso!"
                status_text.color = ft.Colors.GREEN_400
            else:
                total_text.value = "📊 Nenhum candidato encontrado"
                total_text.color = ft.Colors.ORANGE_400
                status_text.value = "ℹ️ Nenhum candidato PCD para este cargo"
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
    
    def fechar_overlay(overlay):
        page.overlay.remove(overlay)
        page.update()
    
    def abrir_dialogo_deferimento(candidato, id_insc, cpf, deficiencia, necessidade, status_atual):
        """Abre diálogo para confirmar deferimento PCD"""
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        def confirmar(e):
            processar_deferimento(id_insc, cpf, deficiencia, necessidade, "SIM", status_atual)
            fechar_overlay(overlay_container)
        
        def cancelar(e):
            fechar_overlay(overlay_container)
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=32, color=ft.Colors.GREEN_400), ft.Text("DEFERIR CANDIDATO PCD", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Candidato: {candidato['nome']}", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Text(f"INSCRIÇÃO: {id_insc} | CPF: {cpf}", size=12, color=ft.Colors.GREY_400),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Deficiência informada:", size=13, color=ft.Colors.BLUE_400),
                ft.Text(deficiencia if deficiencia else "Não informada", size=12, color=ft.Colors.WHITE),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Necessidade:", size=13, color=ft.Colors.BLUE_400),
                ft.Text(necessidade if necessidade else "Não informada", size=12, color=ft.Colors.WHITE),
                ft.Container(height=10),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=cancelar, style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=confirmar, bgcolor=ft.Colors.GREEN_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def abrir_dialogo_indeferimento(candidato, id_insc, cpf, deficiencia, necessidade, status_atual):
        """Abre diálogo para confirmar indeferimento PCD"""
        
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        def confirmar(e):
            processar_deferimento(id_insc, cpf, deficiencia, necessidade, "NAO", status_atual)
            fechar_overlay(overlay_container)
        
        def cancelar(e):
            fechar_overlay(overlay_container)
        
        confirm_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), ft.Text("INDEFERIR CANDIDATO PCD", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Candidato: {candidato['nome']}", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Text(f"INSCRIÇÃO: {id_insc} | CPF: {cpf}", size=12, color=ft.Colors.GREY_400),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Deficiência informada:", size=13, color=ft.Colors.BLUE_400),
                ft.Text(deficiencia if deficiencia else "Não informada", size=12, color=ft.Colors.WHITE),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Necessidade:", size=13, color=ft.Colors.BLUE_400),
                ft.Text(necessidade if necessidade else "Não informada", size=12, color=ft.Colors.WHITE),
                ft.Container(height=10),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=cancelar, style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), expand=True),
                    ft.FilledButton("INDEFERIR", on_click=confirmar, bgcolor=ft.Colors.RED_400, color=ft.Colors.WHITE, style=ft.ButtonStyle(padding=12), expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        page.overlay.append(overlay_container)
        page.update()
    
    def atualizar_lista(cargo_nome=""):
        lista_candidatos.controls.clear()
        
        if not candidatos_atual:
            lista_candidatos.controls.append(
                ft.Container(
                    content=ft.Text("Nenhum candidato PCD encontrado para este cargo.", 
                                   size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                    padding=50,
                    alignment=ft.alignment.center,
                )
            )
        else:
            for candidato in candidatos_atual:
                id_insc = candidato[0]
                nome = candidato[1] or "Não informado"
                cpf = candidato[2] or "Não informado"
                deficiencia = candidato[3] or ""
                necessidade = candidato[4] or ""
                status_atual = candidato[6] if len(candidato) > 6 and candidato[6] else "PENDENTE"
                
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
                
                # Objeto candidato para passar para o diálogo
                candidato_obj = {"nome": nome, "inscricao": id_insc, "cpf": cpf}
                
                # Card do candidato
                card = ft.Card(
                    elevation=2,
                    content=ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Column([
                                    ft.Text(nome.upper(), size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    ft.Text(f"INSCRIÇÃO: {id_insc} | CPF: {cpf}", size=11, color=ft.Colors.GREY_400),
                                    ft.Text(f"DEFICIÊNCIA: {deficiencia if deficiencia else 'Não informada'}", size=11, color=ft.Colors.BLUE_400),
                                    ft.Text(f"NECESSIDADE: {necessidade if necessidade else 'Não informada'}", size=11, color=ft.Colors.GREY_300),
                                ], expand=True),
                                ft.Container(
                                    content=ft.Text(status_text_val, size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    bgcolor=status_color,
                                    padding=ft.padding.symmetric(horizontal=12, vertical=6),
                                    border_radius=15,
                                ),
                            ]),
                            ft.Divider(color=ft.Colors.GREY_800),
                            ft.Row([
                                ft.ElevatedButton(
                                    "DEFERIR",
                                    icon=ft.Icons.CHECK_CIRCLE,
                                    bgcolor=ft.Colors.GREEN_700,
                                    color=ft.Colors.WHITE,
                                    on_click=lambda e, i=id_insc, c=cpf, d=deficiencia, n=necessidade, s_atual=status_atual, obj=candidato_obj: 
                                        abrir_dialogo_deferimento(obj, i, c, d, n, s_atual) if s_atual != "SIM" else mostrar_erro("Candidato já deferido!"),
                                    expand=True,
                                    height=40,
                                    disabled=status_atual == "SIM",
                                ),
                                ft.ElevatedButton(
                                    "INDEFERIR",
                                    icon=ft.Icons.CANCEL,
                                    bgcolor=ft.Colors.RED_700,
                                    color=ft.Colors.WHITE,
                                    on_click=lambda e, i=id_insc, c=cpf, d=deficiencia, n=necessidade, s_atual=status_atual, obj=candidato_obj: 
                                        abrir_dialogo_indeferimento(obj, i, c, d, n, s_atual) if s_atual != "NAO" else mostrar_erro("Candidato já indeferido!"),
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
    
    def processar_deferimento(id_insc, cpf, deficiencia, necessidade, status, status_atual):
        """Processa o deferimento/indeferimento do candidato"""
        if (status == "SIM" and status_atual == "SIM") or (status == "NAO" and status_atual == "NAO"):
            mostrar_erro(f"Candidato #{id_insc} já está {status}!")
            return
        
        print(f"Processando candidato {id_insc} com status {status} - ID_CONCURSO: {id_concurso}")
        
        sucesso = atualizar_status_pcd(conn, id_insc, id_concurso, cpf, cargo_selecionado, 
                                       status, deficiencia, necessidade)
        
        if sucesso:
            # Atualizar o status na lista local
            for i, candidato in enumerate(candidatos_atual):
                if candidato[0] == id_insc:
                    lista_candidato = list(candidato)
                    if len(lista_candidato) > 6:
                        lista_candidato[6] = status
                    else:
                        lista_candidato.append(status)
                    candidatos_atual[i] = tuple(lista_candidato)
                    break
            
            # Buscar nome completo novamente
            cargo_nome_completo = ""
            for opt in dropdown_cargo.options:
                if opt.key == str(cargo_selecionado):
                    texto_completo = opt.text
                    cargo_nome_completo = texto_completo.split(" - ", 1)[1] if " - " in texto_completo else texto_completo
                    break
            
            atualizar_lista(cargo_nome_completo)
            atualizar_resumo_geral()  # Atualizar o resumo geral
            
            if status == "SIM":
                mostrar_sucesso(f"Candidato #{id_insc} DEFERIDO com sucesso!")
            else:
                mostrar_sucesso(f"Candidato #{id_insc} INDEFERIDO com sucesso!")
        else:
            mostrar_erro(f"Erro ao processar candidato #{id_insc}!")
    
    # Título centralizado em CAIXA ALTA
    titulo_tela = ft.Text("CANDIDATOS PCD", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Card de resumo de avaliações (total do concurso)
    card_resumo = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.BAR_CHART, size=16, color=ft.Colors.BLUE_400), ft.Text("RESUMO DE AVALIAÇÕES DO CONCURSO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Container(
                        content=ft.Column([ft.Text("DEFERIDOS", size=11, color=ft.Colors.GREEN_400), resumo_deferidos], spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=10,
                        bgcolor="#1E1E2E",
                        border_radius=8,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Column([ft.Text("INDEFERIDOS", size=11, color=ft.Colors.RED_400), resumo_indeferidos], spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=10,
                        bgcolor="#1E1E2E",
                        border_radius=8,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Column([ft.Text("PENDENTES", size=11, color=ft.Colors.ORANGE_400), resumo_pendentes], spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=10,
                        bgcolor="#1E1E2E",
                        border_radius=8,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Column([ft.Text("TOTAL", size=11, color=ft.Colors.WHITE), resumo_total], spacing=3, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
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
                ft.Row([ft.Icon(ft.Icons.WORK, size=20, color=ft.Colors.BLUE_400), ft.Text("SELECIONAR CARGO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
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
    
    # Carregar cargos e resumo geral
    atualizar_resumo_geral()
    carregar_cargos()
    
    return ft.Container(
        content=ft.Column([
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.ACCESSIBILITY_NEW, size=40, color=ft.Colors.PURPLE_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            
            ft.Row([card_resumo], alignment=ft.MainAxisAlignment.CENTER),
            
            ft.Container(height=20),
            
            ft.Row([card_selecao], alignment=ft.MainAxisAlignment.CENTER),
            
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