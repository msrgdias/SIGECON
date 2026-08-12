# views/cargo/editar.py
import flet as ft
from services.cargo_service import atualizar_cargo

def editar_cargo_view(page, conn, cargo_data, voltar_callback, atualizar_header_callback=None):
    """
    Tela de edição de cargo
    cargo_data: (id_curso, curso, numero_vagas, cota_inclusao, objetiva, pratica, titulos, nivel, cursotce)
    voltar_callback: função para voltar para a lista
    atualizar_header_callback: função para atualizar o header (opcional)
    """
    # Desempacotar com 9 campos (incluindo CURSOTCE)
    if len(cargo_data) >= 9:
        id_curso, curso, vagas, cota, objetiva, pratica, titulos, nivel, cursotce = cargo_data[:9]
    else:
        id_curso, curso, vagas, cota, objetiva, pratica, titulos, nivel = cargo_data
        cursotce = ""
    
    print(f"Editando cargo ID: {id_curso}")
    print(f"Objetiva: {objetiva}, Pratica: {pratica}, Titulos: {titulos}")
    print(f"CURSOTCE: {cursotce}")
    
    # Status da operação
    status_text = ft.Text("", size=13)
    
    # Campos do formulário
    campo_curso = ft.TextField(
        value=curso,
        label="Nome do Cargo",
        hint_text="Digite o nome completo do cargo",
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
        min_lines=2,
        max_lines=4,
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    campo_cursotce = ft.TextField(
        value=cursotce if cursotce else "",
        label="CÓDIGO TCE",
        hint_text="Código do cargo no TCE",
        width=350,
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
    
    campo_vagas = ft.TextField(
        value=str(vagas) if vagas else "0",
        label="Número de Vagas",
        hint_text="Quantidade de vagas",
        width=180,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        focused_bgcolor="#35354A",
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        hint_style=ft.TextStyle(color=ft.Colors.GREY_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        keyboard_type=ft.KeyboardType.NUMBER,
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    campo_cota = ft.TextField(
        value=str(cota) if cota else "0",
        label="Cota Inclusão",
        hint_text="Quantidade de vagas para cotas",
        width=180,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        focused_bgcolor="#35354A",
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        hint_style=ft.TextStyle(color=ft.Colors.GREY_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        keyboard_type=ft.KeyboardType.NUMBER,
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    campo_nivel = ft.TextField(
        value=nivel if nivel else "",
        label="Nível",
        hint_text="Ex: Fundamental, Médio, Superior",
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
    )
    
    # Dropdowns para os campos SIM/NÃO
    def criar_dropdown(valor_atual, label):
        return ft.Dropdown(
            label=label,
            value="SIM" if valor_atual else "NÃO",
            options=[
                ft.dropdown.Option("SIM"),
                ft.dropdown.Option("NÃO"),
            ],
            width=140,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            focused_border_color=ft.Colors.BLUE_300,
            label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
            text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
            content_padding=ft.Padding(12, 12, 12, 12),
            border_radius=10,
        )
    
    dropdown_objetiva = criar_dropdown(objetiva, "Prova Objetiva")
    dropdown_pratica = criar_dropdown(pratica, "Prova Prática")
    dropdown_titulos = criar_dropdown(titulos, "Títulos")
    
    # Informações adicionais
    info_container = ft.Container(
        content=ft.Column([
            ft.Text("Informações Adicionais", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_400),
            ft.Row([
                ft.Container(
                    content=ft.Text(f"ID: {id_curso}", size=13, color=ft.Colors.BLUE_400),
                    bgcolor="#1E1E2E",
                    padding=ft.Padding(12, 6, 12, 6),
                    border_radius=20,
                ),
            ], spacing=10),
        ], spacing=10),
        margin=ft.Margin(0, 0, 0, 20),
    )
    
    def salvar_edicao(e):
        """Salva as alterações do cargo"""
        novo_curso = campo_curso.value
        novo_nivel = campo_nivel.value
        novo_cursotce = campo_cursotce.value if campo_cursotce.value else ""
        
        # Validações
        if not novo_curso or not novo_curso.strip():
            status_text.value = "❌ O nome do cargo é obrigatório!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        # Converter valores
        try:
            novas_vagas = int(campo_vagas.value) if campo_vagas.value else 0
            nova_cota = int(campo_cota.value) if campo_cota.value else 0
        except ValueError:
            status_text.value = "❌ Vagas e Cota devem ser números inteiros!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        # Converter SIM/NÃO para booleano
        objetiva_bool = dropdown_objetiva.value == "SIM"
        pratica_bool = dropdown_pratica.value == "SIM"
        titulos_bool = dropdown_titulos.value == "SIM"
        
        # Mostrar status de carregamento
        status_text.value = "⏳ Salvando alterações..."
        status_text.color = ft.Colors.BLUE_400
        page.update()
        
        # Tentar salvar
        sucesso = atualizar_cargo(conn, id_curso, novo_curso.strip(), novas_vagas, nova_cota,
                                  objetiva_bool, pratica_bool, titulos_bool, 
                                  novo_nivel.strip() if novo_nivel else "", novo_cursotce)
        
        if sucesso:
            status_text.value = "✓ Cargo atualizado com sucesso!"
            status_text.color = ft.Colors.GREEN_400
            page.update()
            
            # Atualizar o header se necessário
            if atualizar_header_callback:
                atualizar_header_callback()
            
            # Voltar para a lista após 1 segundo
            import threading
            import time
            def voltar():
                time.sleep(1)
                voltar_callback()
            threading.Thread(target=voltar, daemon=True).start()
        else:
            status_text.value = "❌ Erro ao salvar o cargo! Verifique os dados e tente novamente."
            status_text.color = ft.Colors.RED_400
            page.update()
    
    def cancelar_edicao(e):
        """Cancela a edição e volta para a lista"""
        print("Botão Cancelar clicado - voltando para lista")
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
    
    # Layout principal COM BARRA DE ROLAGEM
    
    # Cabeçalho
    cabecalho = ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Icon(ft.Icons.WORK, size=40, color=ft.Colors.BLUE_400),
                    bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.BLUE_400),
                    padding=15,
                    border_radius=30,
                ),
                ft.Column(
                    [
                        ft.Text(
                            f"Editar Cargo",
                            size=24,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.WHITE,
                        ),
                        ft.Text(
                            f"ID: {id_curso} | Alterando informações do cargo",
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
    )
    
    # Card do formulário
    card_formulario = ft.Card(
        content=ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400),
                            ft.Text(
                                "Informações do Cargo",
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
                    campo_curso,
                    ft.Container(height=15),
                    campo_cursotce,  # NOVO CAMPO
                    ft.Container(height=15),
                    ft.Row([campo_vagas, campo_cota, campo_nivel], spacing=15, wrap=True),
                    ft.Container(height=10),
                    ft.Text("Tipos de Prova", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_400),
                    ft.Row([dropdown_objetiva, dropdown_pratica, dropdown_titulos], spacing=15, wrap=True),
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
    )
    
    # =========================================================
    # CONTEÚDO PRINCIPAL COM BARRA DE ROLAGEM
    # =========================================================
    conteudo = ft.Column(
        [
            cabecalho,
            card_formulario,
            ft.Container(height=30),  # Espaço extra no final
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        scroll=ft.ScrollMode.AUTO,  # ADICIONA BARRA DE ROLAGEM
        expand=True,
    )
    
    return ft.Container(
        content=conteudo,
        expand=True,
        padding=30,
        bgcolor="#0A0E14",
    )