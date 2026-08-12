import flet as ft
from services.candidato_service import atualizar_candidato
from datetime import datetime

def editar_candidato_view(page, conn, candidato_data, voltar_callback, cargos, atualizar_header_callback=None):
    """
    Tela de edição de candidato
    candidato_data: (id_insc, nome, telefone, celular, email, cartao_insc, cpf, cargo, 
                     sexo, datanasc, rg_numero, deficiencia, necessidade)
    voltar_callback: função para voltar para a lista
    cargos: lista de cargos disponíveis
    atualizar_header_callback: função para atualizar o header (opcional)
    """
    (id_insc, nome, telefone, celular, email, cartao_insc, cpf, cargo,
     sexo, datanasc, rg_numero, deficiencia, necessidade) = candidato_data
    
    print(f"Editando candidato ID: {id_insc}")
    
    # Status da operação
    status_text = ft.Text("", size=13)
    
    # Função para converter texto para CAIXA ALTA
    def para_maiusculas(texto):
        if texto:
            return texto.upper()
        return texto
    
    # Função para converter data de exibição (DD/MM/YYYY) para o formato do banco (YYYY-MM-DD)
    def converter_data_para_banco(data_str):
        if not data_str or data_str == "Não informado":
            return None
        try:
            partes = data_str.split('/')
            if len(partes) == 3:
                return datetime(int(partes[2]), int(partes[1]), int(partes[0])).date()
        except:
            pass
        return None
    
    # Função para formatar data do banco para exibição
    def formatar_data_exibicao(data):
        if not data or data == "Não informado":
            return ""
        if isinstance(data, datetime):
            return data.strftime("%d/%m/%Y")
        if isinstance(data, str):
            if '-' in data:
                partes = data.split('-')
                if len(partes) == 3:
                    return f"{partes[2]}/{partes[1]}/{partes[0]}"
            return data
        return ""
    
    # Função para converter nome para maiúsculas em tempo real
    def on_nome_change(e):
        if campo_nome.value:
            campo_nome.value = campo_nome.value.upper()
            campo_nome.update()
    
    # Campos do formulário
    campo_nome = ft.TextField(
        value=para_maiusculas(nome) if nome != "Não informado" else "",
        label="Nome Completo",
        hint_text="Digite o nome completo do candidato",
        expand=True,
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
        max_lines=3,
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
        on_change=on_nome_change,  # Evento para converter para maiúsculas
    )
    
    campo_telefone = ft.TextField(
        value=telefone if telefone != "Não informado" else "",
        label="Telefone",
        hint_text="(99) 9999-9999",
        width=160,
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
    
    campo_celular = ft.TextField(
        value=celular if celular != "Não informado" else "",
        label="Celular",
        hint_text="(99) 99999-9999",
        width=160,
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
    
    campo_email = ft.TextField(
        value=email if email != "Não informado" else "",
        label="E-mail",
        hint_text="exemplo@dominio.com",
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
    
    campo_cartao = ft.TextField(
        value=cartao_insc if cartao_insc != "Não informado" else "",
        label="Cartão de Inscrição",
        width=160,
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
    
    campo_cpf = ft.TextField(
        value=cpf if cpf != "Não informado" else "",
        label="CPF",
        hint_text="123.456.789-00",
        width=160,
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
    
    # Dropdown Sexo
    dropdown_sexo = ft.Dropdown(
        label="Sexo",
        value=sexo if sexo != "Não informado" else "",
        options=[
            ft.dropdown.Option("M", "Masculino"),
            ft.dropdown.Option("F", "Feminino"),
        ],
        width=120,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        content_padding=ft.Padding(12, 12, 12, 12),
        border_radius=10,
    )
    
    campo_datanasc = ft.TextField(
        value=formatar_data_exibicao(datanasc) if datanasc != "Não informado" else "",
        label="Data Nascimento",
        hint_text="DD/MM/AAAA",
        width=140,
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
    
    campo_rg = ft.TextField(
        value=rg_numero if rg_numero != "Não informado" else "",
        label="RG",
        hint_text="Número do RG",
        width=160,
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
    
    # Dropdown Deficiência
    dropdown_deficiencia = ft.Dropdown(
        label="Deficiência",
        value=deficiencia if deficiencia != "Não informado" else "NÃO",
        options=[
            ft.dropdown.Option("NÃO", "Não"),
            ft.dropdown.Option("Desejo concorrer às vagas destinadas a candidatos com deficiência", "Sim - Desejo concorrer às vagas PCD"),
        ],
        expand=True,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(12, 12, 12, 12),
        border_radius=10,
    )
    
    campo_necessidade = ft.TextField(
        value=necessidade if necessidade != "Não informado" else "",
        label="Necessidade Especial",
        hint_text="Descreva a necessidade especial",
        expand=True,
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
    
    # Dropdown Cargo
    dropdown_cargo = ft.Dropdown(
        label="Cargo",
        value=cargo,
        options=[ft.dropdown.Option(c[1]) for c in cargos],
        expand=True,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=14),
        content_padding=ft.Padding(12, 12, 12, 12),
        border_radius=10,
    )
    
    # Informações adicionais
    info_container = ft.Container(
        content=ft.Column([
            ft.Text("Informações Adicionais", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_400),
            ft.Row([
                ft.Container(
                    content=ft.Text(f"Inscrição: {id_insc}", size=13, color=ft.Colors.BLUE_400),
                    bgcolor="#1E1E2E",
                    padding=ft.Padding(12, 6, 12, 6),
                    border_radius=20,
                ),
            ], spacing=10),
        ], spacing=10),
        margin=ft.Margin(0, 0, 0, 20),
    )
    
    def salvar_edicao(e):
        """Salva as alterações do candidato"""
        novo_nome = campo_nome.value.upper() if campo_nome.value else ""  # Garantir maiúsculas
        novo_telefone = campo_telefone.value
        novo_celular = campo_celular.value
        novo_email = campo_email.value
        novo_cartao = campo_cartao.value
        novo_cpf = campo_cpf.value
        novo_sexo = dropdown_sexo.value
        nova_datanasc_str = campo_datanasc.value
        novo_rg = campo_rg.value
        nova_deficiencia = dropdown_deficiencia.value
        nova_necessidade = campo_necessidade.value
        novo_cargo = dropdown_cargo.value
        
        # Validações
        if not novo_nome or not novo_nome.strip():
            status_text.value = "❌ O nome do candidato é obrigatório!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        # Encontrar ID do cargo selecionado
        id_curso = None
        for c in cargos:
            if c[1] == novo_cargo:
                id_curso = c[0]
                break
        
        # Converter data para o formato do banco (YYYY-MM-DD)
        data_nasc_formatada = converter_data_para_banco(nova_datanasc_str)
        
        # Mostrar status de carregamento
        status_text.value = "⏳ Salvando alterações..."
        status_text.color = ft.Colors.BLUE_400
        page.update()
        
        # Tentar salvar
        sucesso = atualizar_candidato(conn, id_insc, novo_nome.strip(), novo_telefone,
                                      novo_celular, novo_email, novo_cartao,
                                      novo_cpf, id_curso, novo_sexo, data_nasc_formatada,
                                      novo_rg, nova_deficiencia, nova_necessidade)
        
        if sucesso:
            status_text.value = "✓ Candidato atualizado com sucesso!"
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
            status_text.value = "❌ Erro ao salvar o candidato! Verifique os dados e tente novamente."
            status_text.color = ft.Colors.RED_400
            page.update()
    
    def cancelar_edicao(e):
        """Cancela a edição e volta para a lista"""
        print("Cancelando edição - voltando para lista")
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
    
    # Conteúdo do formulário
    form_content = ft.Column(
        [
            ft.Row(
                [
                    ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400),
                    ft.Text(
                        "Dados Pessoais",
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
            campo_nome,
            ft.Container(height=15),
            ft.Row([campo_telefone, campo_celular], spacing=15),
            ft.Container(height=10),
            ft.Row([campo_email, campo_cartao], spacing=15),
            ft.Container(height=10),
            ft.Row([campo_cpf, dropdown_sexo, campo_datanasc], spacing=15),
            ft.Container(height=10),
            ft.Row([campo_rg, dropdown_deficiencia], spacing=15),
            ft.Container(height=10),
            campo_necessidade,
            ft.Container(height=15),
            ft.Text("Vínculo com o Concurso", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
            ft.Divider(color=ft.Colors.GREY_800, thickness=1),
            ft.Container(height=5),
            dropdown_cargo,
            ft.Container(height=20),
            ft.Container(content=status_text, padding=ft.Padding(0, 5, 0, 5)),
            ft.Divider(color=ft.Colors.GREY_800, thickness=1),
            ft.Row([btn_cancelar, btn_salvar], alignment=ft.MainAxisAlignment.END, spacing=15),
        ],
        spacing=15,
    )
    
    # Layout principal com ListView para scroll
    return ft.Container(
        content=ft.Column(
            [
                # Cabeçalho
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Container(
                                content=ft.Icon(ft.Icons.PERSON, size=40, color=ft.Colors.BLUE_400),
                                bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.BLUE_400),
                                padding=15,
                                border_radius=30,
                            ),
                            ft.Column(
                                [
                                    ft.Text(
                                        f"Editar Candidato",
                                        size=24,
                                        weight=ft.FontWeight.BOLD,
                                        color=ft.Colors.WHITE,
                                    ),
                                    ft.Text(
                                        f"Inscrição: {id_insc} | Alterando dados do candidato",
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
                    margin=ft.Margin(0, 0, 0, 20),
                ),
                
                # Card com ListView para scroll
                ft.Card(
                    content=ft.Container(
                        content=ft.ListView(
                            controls=[form_content],
                            spacing=10,
                            padding=25,
                            expand=True,
                        ),
                        bgcolor="#1E1E2E",
                        border_radius=20,
                        expand=True,
                    ),
                    elevation=5,
                    expand=True,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )