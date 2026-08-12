# views/concurso/editar.py
import flet as ft
from services.concurso_service import atualizar_concurso, buscar_configuracoes_concurso

def editar_concurso_view(page, conn, concurso_data, voltar_callback, atualizar_header_callback=None):
    """
    Tela de edição de concurso
    concurso_data: (id_c, descricao, grupo, ponto_corte, multiplicador_vagas)
    voltar_callback: função para voltar para a lista
    atualizar_header_callback: função para atualizar o header do concurso
    """
    # Extrair dados
    if len(concurso_data) >= 5:
        id_c, descricao, grupo, ponto_corte_atual, multiplicador_vagas_atual = concurso_data[:5]
    else:
        id_c, descricao, grupo = concurso_data[:3]
        # Buscar configurações do banco
        config = buscar_configuracoes_concurso(conn, id_c)
        ponto_corte_atual = config['ponto_corte']
        multiplicador_vagas_atual = config['multiplicador_vagas']
    
    # Status da operação
    status_text = ft.Text("", size=13)
    
    # Campos do formulário
    campo_descricao = ft.TextField(
        value=descricao,
        label="Descrição do Concurso",
        hint_text="Digite a descrição completa do concurso",
        width=650,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        focused_bgcolor="#35354A",
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        hint_style=ft.TextStyle(color=ft.Colors.GREY_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        multiline=True,
        min_lines=3,
        max_lines=5,
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    campo_grupo = ft.TextField(
        value=grupo,
        label="Grupo",
        hint_text="Ex: CONCURSO, PROCESSO SELETIVO",
        width=450,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        focused_bgcolor="#35354A",
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        hint_style=ft.TextStyle(color=ft.Colors.GREY_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    # =========================================================
    # NOVOS CAMPOS: PONTO_CORTE e MULTIPLICADOR_VAGAS
    # =========================================================
    campo_ponto_corte = ft.TextField(
        value=str(ponto_corte_atual) if ponto_corte_atual is not None else "50",
        label="Ponto de Corte",
        hint_text="Nota mínima para aprovação (padrão: 50)",
        width=250,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        focused_bgcolor="#35354A",
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        hint_style=ft.TextStyle(color=ft.Colors.GREY_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
        keyboard_type=ft.KeyboardType.NUMBER,
    )
    
    campo_multiplicador_vagas = ft.TextField(
        value=str(multiplicador_vagas_atual) if multiplicador_vagas_atual is not None else "3",
        label="Multiplicador de Vagas",
        hint_text="Multiplicador para cálculo de vagas (padrão: 3)",
        width=250,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        focused_bgcolor="#35354A",
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        hint_style=ft.TextStyle(color=ft.Colors.GREY_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
        keyboard_type=ft.KeyboardType.NUMBER,
    )
    
    # Informações adicionais do concurso
    info_container = ft.Container(
        content=ft.Column([
            ft.Text("Informações Adicionais", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_400),
            ft.Row([
                ft.Container(
                    content=ft.Text(f"ID: {id_c}", size=13, color=ft.Colors.BLUE_400),
                    bgcolor="#1E1E2E",
                    padding=ft.Padding(12, 6, 12, 6),
                    border_radius=20,
                ),
                ft.Container(
                    content=ft.Text(f"Ponto Corte: {ponto_corte_atual}", size=13, color=ft.Colors.GREEN_400),
                    bgcolor="#1E1E2E",
                    padding=ft.Padding(12, 6, 12, 6),
                    border_radius=20,
                ),
                ft.Container(
                    content=ft.Text(f"Multiplicador: {multiplicador_vagas_atual}", size=13, color=ft.Colors.AMBER_400),
                    bgcolor="#1E1E2E",
                    padding=ft.Padding(12, 6, 12, 6),
                    border_radius=20,
                ),
            ], spacing=10, wrap=True),
        ], spacing=10),
        margin=ft.Margin(0, 0, 0, 20),
    )
    
    def salvar_edicao(e):
        """Salva as alterações do concurso"""
        nova_descricao = campo_descricao.value
        novo_grupo = campo_grupo.value
        novo_ponto_corte = campo_ponto_corte.value
        novo_multiplicador = campo_multiplicador_vagas.value
        
        # Validações
        if not nova_descricao or not nova_descricao.strip():
            status_text.value = "❌ A descrição do concurso é obrigatória!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        if not novo_grupo or not novo_grupo.strip():
            status_text.value = "❌ O grupo é obrigatório!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        # Validar Ponto de Corte
        try:
            ponto_corte_int = int(novo_ponto_corte) if novo_ponto_corte else 50
            if ponto_corte_int < 0 or ponto_corte_int > 100:
                status_text.value = "❌ O Ponto de Corte deve estar entre 0 e 100!"
                status_text.color = ft.Colors.RED_400
                page.update()
                return
        except ValueError:
            status_text.value = "❌ Ponto de Corte deve ser um número válido!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        # Validar Multiplicador de Vagas
        try:
            multiplicador_int = int(novo_multiplicador) if novo_multiplicador else 3
            if multiplicador_int < 1 or multiplicador_int > 10:
                status_text.value = "❌ O Multiplicador de Vagas deve estar entre 1 e 10!"
                status_text.color = ft.Colors.RED_400
                page.update()
                return
        except ValueError:
            status_text.value = "❌ Multiplicador de Vagas deve ser um número válido!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        # Mostrar status de carregamento
        status_text.value = "⏳ Salvando alterações..."
        status_text.color = ft.Colors.BLUE_400
        page.update()
        
        # Tentar salvar com os novos campos
        sucesso = atualizar_concurso(
            conn, 
            id_c, 
            nova_descricao.strip(), 
            novo_grupo.strip(),
            ponto_corte_int,
            multiplicador_int
        )
        
        if sucesso:
            status_text.value = "✓ Concurso atualizado com sucesso!"
            status_text.color = ft.Colors.GREEN_400
            page.update()
            
            # IMPORTANTE: Atualizar o header ANTES de voltar
            if atualizar_header_callback:
                print("Chamando atualizar_header_callback...")
                atualizar_header_callback()
            
            # Voltar para a lista após 1 segundo
            import threading
            import time
            def voltar():
                time.sleep(1)
                voltar_callback()
            threading.Thread(target=voltar, daemon=True).start()
        else:
            status_text.value = "❌ Erro ao salvar o concurso! Verifique os dados e tente novamente."
            status_text.color = ft.Colors.RED_400
            page.update()
    
    def cancelar_edicao(e):
        """Cancela a edição e volta para a lista"""
        voltar_callback()
    
    # Botões
    btn_cancelar = ft.OutlinedButton(
        "Cancelar",
        icon=ft.Icons.CLOSE,
        on_click=cancelar_edicao,
        style=ft.ButtonStyle(
            color=ft.Colors.GREY_400,
            side=ft.BorderSide(1, ft.Colors.GREY_600),
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding(20, 12, 20, 12),
        ),
    )
    
    btn_salvar = ft.FilledButton(
        "Salvar Alterações",
        icon=ft.Icons.SAVE,
        on_click=salvar_edicao,
        bgcolor=ft.Colors.BLUE_400,
        color=ft.Colors.WHITE,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding(25, 12, 25, 12),
        ),
    )
    
    # Layout principal
    return ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Container(
                                content=ft.Icon(ft.Icons.EDIT, size=40, color=ft.Colors.BLUE_400),
                                bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.BLUE_400),
                                padding=15,
                                border_radius=30,
                            ),
                            ft.Column(
                                [
                                    ft.Text(
                                        f"Editar Concurso",
                                        size=24,
                                        weight=ft.FontWeight.BOLD,
                                        color=ft.Colors.WHITE,
                                    ),
                                    ft.Text(
                                        f"ID: {id_c} | Alterando informações do concurso",
                                        size=13,
                                        color=ft.Colors.GREY_400,
                                    ),
                                ],
                                spacing=5,
                            ),
                        ],
                        spacing=15,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    margin=ft.Margin(0, 0, 0, 25),
                ),
                
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400),
                                        ft.Text(
                                            "Informações do Concurso",
                                            size=18,
                                            weight=ft.FontWeight.BOLD,
                                            color=ft.Colors.WHITE,
                                        ),
                                    ],
                                    spacing=10,
                                ),
                                ft.Divider(color=ft.Colors.GREY_800, thickness=1),
                                ft.Container(height=5),
                                info_container,
                                campo_descricao,
                                ft.Container(height=15),
                                campo_grupo,
                                ft.Container(height=15),
                                ft.Row(
                                    [
                                        campo_ponto_corte,
                                        campo_multiplicador_vagas,
                                    ],
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    spacing=20,
                                    wrap=True,
                                ),
                                ft.Container(height=20),
                                ft.Container(
                                    content=status_text,
                                    padding=ft.Padding(0, 5, 0, 5),
                                ),
                                ft.Divider(color=ft.Colors.GREY_800, thickness=1),
                                ft.Row(
                                    [
                                        btn_cancelar,
                                        btn_salvar,
                                    ],
                                    alignment=ft.MainAxisAlignment.END,
                                    spacing=15,
                                ),
                            ],
                            spacing=20,
                        ),
                        padding=35,
                        bgcolor="#1E1E2E",
                        border_radius=20,
                    ),
                    elevation=5,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        expand=True,
        padding=30,
        bgcolor="#0A0E14",
    )