import flet as ft
from services.folha_respostas_service import (
    alimentar_folha_respostas,
    limpar_folha_respostas,
    listar_setores_folha,
    atualizar_status_23_por_setor,
    atualizar_status_23_por_cartao,
    contar_registros_folha
)
from services.setor_service import obter_id_concurso_atual
import threading


def folha_respostas_view(page, conn, set_content, titulo_concurso):
    
    id_concurso = obter_id_concurso_atual(conn)
    
    # =========================================================
    # COMPONENTES DA INTERFACE
    # =========================================================
    status_text = ft.Text("", size=13)
    contador_text = ft.Text("0 registros na tabela", size=12, color=ft.Colors.GREY_400)
    
    # Dropdown para selecionar setor
    combo_setor = ft.Dropdown(
        label="SELECIONAR SETOR",
        hint_text="Selecione um setor",
        options=[],
        width=400,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    # Campo para digitar o cartão individual
    input_cartao = ft.TextField(
        label="NÚMERO DO CARTÃO",
        hint_text="Digite o CARTAO_INSC",
        width=250,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.AMBER_400,
        focused_border_color=ft.Colors.AMBER_300,
        label_style=ft.TextStyle(color=ft.Colors.AMBER_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    # Overlay de processamento
    overlay_processamento = None
    log_container = ft.Column(scroll=ft.ScrollMode.AUTO, height=250, spacing=5)
    log_ref = ft.Ref[ft.Column]()
    
    log_queue = []
    processamento_ativo = False
    
    # =========================================================
    # FUNÇÕES DE LOG
    # =========================================================
    def adicionar_log(mensagem, tipo="info"):
        cor = {
            "info": ft.Colors.GREY_400,
            "sucesso": ft.Colors.GREEN_400,
            "erro": ft.Colors.RED_400,
            "aviso": ft.Colors.ORANGE_400,
            "destaque": ft.Colors.BLUE_400
        }.get(tipo, ft.Colors.GREY_400)
        
        log_container.controls.append(ft.Text(f"{mensagem}", size=11, color=cor, selectable=True))
        
        if log_ref.current:
            try:
                log_ref.current.scroll_to(offset=-1, duration=200)
            except Exception:
                pass
    
    def processar_logs_pendentes():
        if log_queue:
            logs = log_queue.copy()
            log_queue.clear()
            for msg, tipo in logs:
                adicionar_log(msg, tipo)
            page.update()
    
    def adicionar_log_seguro(mensagem, tipo="info"):
        log_queue.append((mensagem, tipo))
        page.run_thread(processar_logs_pendentes)
    
    def limpar_log():
        log_container.controls.clear()
        page.update()
    
    # =========================================================
    # OVERLAY DE PROCESSAMENTO
    # =========================================================
    def mostrar_overlay(mensagem="Processando...", mostrar_log=False):
        nonlocal overlay_processamento
        overlay_processamento = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.85, ft.Colors.BLACK),
            visible=True,
        )
        
        if mostrar_log:
            log_container.ref = log_ref
            card = ft.Container(
                width=650,
                bgcolor="#1E1E2E",
                border_radius=15,
                padding=20,
                content=ft.Column([
                    ft.Row([ft.ProgressRing(width=40, height=40, stroke_width=4, color=ft.Colors.BLUE_400),
                           ft.Text("PROCESSANDO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)],
                          spacing=15, alignment=ft.MainAxisAlignment.CENTER),
                    ft.Divider(color=ft.Colors.GREY_800),
                    ft.Text(mensagem, size=12, color=ft.Colors.GREY_400),
                    ft.Container(height=10),
                    ft.Container(content=log_container, bgcolor="#0A0E14", border_radius=8, padding=10, height=280),
                    ft.Container(height=10),
                    ft.Text("⏳ Não feche o programa durante o processamento.", size=10, color=ft.Colors.AMBER),
                ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            )
        else:
            card = ft.Container(
                width=350,
                bgcolor="#1E1E2E",
                border_radius=15,
                padding=25,
                content=ft.Column([
                    ft.Row([ft.ProgressRing(width=40, height=40, stroke_width=4, color=ft.Colors.BLUE_400),
                           ft.Text("AGUARDE", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)],
                          spacing=15, alignment=ft.MainAxisAlignment.CENTER),
                    ft.Divider(color=ft.Colors.GREY_800),
                    ft.Text(mensagem, size=13, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            )
        
        overlay_processamento.content = ft.Column([
            ft.Container(expand=True),
            ft.Row([card], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(expand=True),
        ], expand=True)
        
        page.overlay.append(overlay_processamento)
        page.update()
    
    def fechar_overlay():
        nonlocal overlay_processamento, processamento_ativo
        processamento_ativo = False
        if overlay_processamento and overlay_processamento in page.overlay:
            page.overlay.remove(overlay_processamento)
            page.update()
            overlay_processamento = None
    
    # =========================================================
    # FUNÇÃO PARA CARREGAR SETORES DO COMBOBOX
    # =========================================================
    def carregar_setores():
        try:
            setores = listar_setores_folha(conn)
            opcoes = [ft.dropdown.Option("TODOS", "TODOS OS SETORES")]
            for setor in setores:
                if setor:
                    opcoes.append(ft.dropdown.Option(setor, setor))
            combo_setor.options = opcoes
            combo_setor.value = "TODOS"
            page.update()
        except Exception as e:
            print(f"Erro ao carregar setores: {e}")
    
    # =========================================================
    # FUNÇÃO PARA ATUALIZAR CONTADOR
    # =========================================================
    def atualizar_contador():
        try:
            total = contar_registros_folha(conn)
            contador_text.value = f"📊 {total} registros na tabela"
            page.update()
        except Exception as e:
            print(f"Erro ao atualizar contador: {e}")
    
    # =========================================================
    # FUNÇÃO PARA ALIMENTAR TABELA
    # =========================================================
    def executar_alimentar():
        nonlocal processamento_ativo
        
        limpar_log()
        mostrar_overlay("Alimentando tabela TELEFORM_FOLHA_RESPOSTA...\nAguarde enquanto os dados são processados.", mostrar_log=True)
        processamento_ativo = True
        
        def callback_log(msg, tipo="info"):
            if processamento_ativo:
                adicionar_log_seguro(msg, tipo)
        
        def processar():
            try:
                sucesso, mensagem = alimentar_folha_respostas(conn, id_concurso, callback_log)
                
                callback_log("=" * 60, "info")
                callback_log(f"{'✅' if sucesso else '❌'} {mensagem}", "sucesso" if sucesso else "erro")
                
                def finalizar():
                    carregar_setores()
                    atualizar_contador()
                    fechar_overlay()
                    status_text.value = f"{'✅' if sucesso else '❌'} {mensagem}"
                    status_text.color = ft.Colors.GREEN_400 if sucesso else ft.Colors.RED_400
                    page.update()
                
                page.run_thread(finalizar)
                
            except Exception as e:
                callback_log(f"❌ Erro crítico: {str(e)}", "erro")
                def erro():
                    fechar_overlay()
                    status_text.value = f"❌ Erro: {str(e)[:100]}"
                    status_text.color = ft.Colors.RED_400
                    page.update()
                page.run_thread(erro)
        
        threading.Thread(target=processar, daemon=True).start()
    
    # =========================================================
    # FUNÇÃO PARA LIMPAR TABELA
    # =========================================================
    def executar_limpar():
        nonlocal processamento_ativo
        
        limpar_log()
        mostrar_overlay("Limpando tabela TELEFORM_FOLHA_RESPOSTA...\nAguarde um momento.", mostrar_log=False)
        processamento_ativo = True
        
        def callback_log(msg, tipo="info"):
            if processamento_ativo:
                adicionar_log_seguro(msg, tipo)
        
        def processar():
            try:
                sucesso, mensagem = limpar_folha_respostas(conn, callback_log)
                
                def finalizar():
                    carregar_setores()
                    atualizar_contador()
                    fechar_overlay()
                    status_text.value = f"{'✅' if sucesso else '❌'} {mensagem}"
                    status_text.color = ft.Colors.GREEN_400 if sucesso else ft.Colors.RED_400
                    page.update()
                
                page.run_thread(finalizar)
                
            except Exception as e:
                def erro():
                    fechar_overlay()
                    status_text.value = f"❌ Erro: {str(e)[:100]}"
                    status_text.color = ft.Colors.RED_400
                    page.update()
                page.run_thread(erro)
        
        threading.Thread(target=processar, daemon=True).start()
    
    # =========================================================
    # FUNÇÃO PARA IMPRIMIR POR SETOR (ATUALIZAR STATUS PARA 23)
    # =========================================================
    def executar_imprimir_por_setor():
        if not combo_setor.value or combo_setor.value == "TODOS":
            mostrar_mensagem_aviso("Selecione um setor específico para imprimir!")
            return
        
        setor_selecionado = combo_setor.value
        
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
                ft.Row([ft.Icon(ft.Icons.PRINT, size=32, color=ft.Colors.BLUE_400), 
                       ft.Text("CONFIRMAR IMPRESSÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                      spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Deseja marcar os registros do setor como prontos para impressão?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text(f"📌 {setor_selecionado}", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400, text_align=ft.TextAlign.CENTER),
                ft.Text("O status será alterado para 23 (pronto para impressão).", size=12, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay_confirmacao(), expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar_overlay_confirmacao(), confirmar_imprimir_por_setor(setor_selecionado)], 
                                  bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        def fechar_overlay_confirmacao():
            if overlay_container in page.overlay:
                page.overlay.remove(overlay_container)
                page.update()
        
        page.overlay.append(overlay_container)
        page.update()
    
    def confirmar_imprimir_por_setor(setor):
        nonlocal processamento_ativo
        
        limpar_log()
        mostrar_overlay(f"Atualizando status do setor {setor} para 23...\nAguarde um momento.", mostrar_log=False)
        processamento_ativo = True
        
        def processar():
            try:
                sucesso, mensagem = atualizar_status_23_por_setor(conn, setor)
                
                def finalizar():
                    atualizar_contador()
                    fechar_overlay()
                    status_text.value = f"{'✅' if sucesso else '❌'} {mensagem}"
                    status_text.color = ft.Colors.GREEN_400 if sucesso else ft.Colors.RED_400
                    page.update()
                
                page.run_thread(finalizar)
                
            except Exception as e:
                def erro():
                    fechar_overlay()
                    status_text.value = f"❌ Erro: {str(e)[:100]}"
                    status_text.color = ft.Colors.RED_400
                    page.update()
                page.run_thread(erro)
        
        threading.Thread(target=processar, daemon=True).start()
    
    # =========================================================
    # FUNÇÃO PARA IMPRIMIR INDIVIDUAL (ATUALIZAR STATUS PARA 23)
    # =========================================================
    def executar_imprimir_individual():
        if not input_cartao.value or input_cartao.value.strip() == "":
            mostrar_mensagem_aviso("Digite um número de cartão válido!")
            return
        
        cartao = input_cartao.value.strip()
        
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
                ft.Row([ft.Icon(ft.Icons.PRINT, size=32, color=ft.Colors.AMBER_400), 
                       ft.Text("CONFIRMAR ATUALIZAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                      spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Deseja marcar o cartão como pronto para impressão?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text(f"📌 Cartão: {cartao}", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_400, text_align=ft.TextAlign.CENTER),
                ft.Text("O status será alterado para 23 (pronto para impressão).", size=12, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay_confirmacao(), expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar_overlay_confirmacao(), confirmar_imprimir_individual(cartao)], 
                                  bgcolor=ft.Colors.AMBER_400, color=ft.Colors.BLACK, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        def fechar_overlay_confirmacao():
            if overlay_container in page.overlay:
                page.overlay.remove(overlay_container)
                page.update()
        
        page.overlay.append(overlay_container)
        page.update()
    
    def confirmar_imprimir_individual(cartao):
        nonlocal processamento_ativo
        
        limpar_log()
        mostrar_overlay(f"Atualizando status do cartão {cartao} para 23...\nAguarde um momento.", mostrar_log=False)
        processamento_ativo = True
        
        def processar():
            try:
                sucesso, mensagem = atualizar_status_23_por_cartao(conn, cartao)
                
                def finalizar():
                    atualizar_contador()
                    fechar_overlay()
                    status_text.value = f"{'✅' if sucesso else '❌'} {mensagem}"
                    status_text.color = ft.Colors.GREEN_400 if sucesso else ft.Colors.RED_400
                    if sucesso:
                        input_cartao.value = ""
                    page.update()
                
                page.run_thread(finalizar)
                
            except Exception as e:
                def erro():
                    fechar_overlay()
                    status_text.value = f"❌ Erro: {str(e)[:100]}"
                    status_text.color = ft.Colors.RED_400
                    page.update()
                page.run_thread(erro)
        
        threading.Thread(target=processar, daemon=True).start()
    
    # =========================================================
    # FUNÇÃO PARA MOSTRAR MENSAGEM DE AVISO
    # =========================================================
    def mostrar_mensagem_aviso(mensagem):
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
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), ft.Text("ATENÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        
        def fechar_overlay():
            if overlay_container in page.overlay:
                page.overlay.remove(overlay_container)
                page.update()
        
        page.overlay.append(overlay_container)
        page.update()
    
    # =========================================================
    # INTERFACE
    # =========================================================
    titulo_tela = ft.Text("FOLHA DE RESPOSTAS", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    # Card de informações
    info_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), ft.Text("INFORMAÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "📋 Este módulo gerencia a tabela TELEFORM_FOLHA_RESPOSTA.\n\n"
                    "🔹 ALIMENTAR - Carrega os dados dos candidatos alocados para a tabela.\n"
                    "🔹 LIMPAR - Remove todos os registros da tabela.\n"
                    "🔹 IMPRIMIR - Atualiza o status (RECORD_STA) do setor selecionado ou cartão específico para 23.\n\n"
                    "📊 STATUS: 0 = Aguardando | 20 = Feito | 23 = Pronto para impressão",
                    size=12,
                    color=ft.Colors.GREY_400,
                    text_align=ft.TextAlign.CENTER,
                ),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
    )
    
    # Card de ações
    acoes_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.SETTINGS, size=20, color=ft.Colors.BLUE_400), ft.Text("AÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.FilledButton(
                        "ALIMENTAR TABELA",
                        icon=ft.Icons.UPLOAD,
                        bgcolor=ft.Colors.GREEN_400,
                        color=ft.Colors.WHITE,
                        on_click=lambda e: executar_alimentar(),
                        width=200,
                        height=45,
                    ),
                    ft.FilledButton(
                        "LIMPAR TABELA",
                        icon=ft.Icons.DELETE,
                        bgcolor=ft.Colors.RED_400,
                        color=ft.Colors.WHITE,
                        on_click=lambda e: executar_limpar(),
                        width=200,
                        height=45,
                    ),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=20, wrap=True),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
    )
    
    # Card de impressão (atualizado com duas seções)
    impressao_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.PRINT, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("IMPRESSÃO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                      spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                
                # Seção: Por Setor
                ft.Container(
                    content=ft.Column([
                        ft.Text("📋 POR SETOR", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_300, text_align=ft.TextAlign.CENTER),
                        ft.Row([combo_setor], alignment=ft.MainAxisAlignment.CENTER, wrap=True),
                        ft.Row([
                            ft.FilledButton(
                                "PRONTO PARA IMPRESSÃO",
                                icon=ft.Icons.PRINT,
                                bgcolor=ft.Colors.BLUE_400,
                                color=ft.Colors.WHITE,
                                on_click=lambda e: executar_imprimir_por_setor(),
                                width=300,
                                height=40,
                            ),
                        ], alignment=ft.MainAxisAlignment.CENTER),
                    ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    padding=ft.Padding(0, 5, 0, 5),
                ),
                
                ft.Divider(color=ft.Colors.GREY_800),
                
                # Seção: Individual
                ft.Container(
                    content=ft.Column([
                        ft.Text("🎯 INDIVIDUAL", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_300, text_align=ft.TextAlign.CENTER),
                        ft.Row([
                            input_cartao,
                            ft.FilledButton(
                                "ATUALIZAR CARTÃO",
                                icon=ft.Icons.PRINT,
                                bgcolor=ft.Colors.AMBER_400,
                                color=ft.Colors.BLACK,
                                on_click=lambda e: executar_imprimir_individual(),
                                width=200,
                                height=45,
                            ),
                        ], alignment=ft.MainAxisAlignment.CENTER, spacing=15, wrap=True),
                    ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    padding=ft.Padding(0, 5, 0, 5),
                ),
                
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=650,
        ),
    )
    
    # Conteúdo principal
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.ASSIGNMENT, size=40, color=ft.Colors.RED_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            
            info_card,
            ft.Container(height=20),
            acoes_card,
            ft.Container(height=20),
            impressao_card,
            ft.Container(height=15),
            ft.Row([contador_text], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(content=status_text, padding=10),
            ft.Container(height=20),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    
    # Carregar setores iniciais
    carregar_setores()
    atualizar_contador()
    
    # Adiciona atalho Enter no campo de cartão
    input_cartao.on_submit = lambda e: executar_imprimir_individual()
    
    return ft.Container(
        content=conteudo_principal,
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )