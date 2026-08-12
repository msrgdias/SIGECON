import flet as ft
from services.setor_service import adicionar_setor, atualizar_setor_com_recriacao, obter_setor_por_id

def formatar_telefone(e):
    valor = e.control.value
    if not valor:
        return
    numeros = ''.join(filter(str.isdigit, valor))
    if len(numeros) >= 11:
        telefone_formatado = f"({numeros[:2]}) {numeros[2]} {numeros[3:7]}-{numeros[7:11]}"
    elif len(numeros) >= 10:
        telefone_formatado = f"({numeros[:2]}) {numeros[2:6]}-{numeros[6:10]}"
    else:
        telefone_formatado = numeros
    e.control.value = telefone_formatado.upper()
    e.control.update()


def formatar_codigo(e):
    valor = e.control.value
    if not valor:
        return
    numeros = ''.join(filter(str.isdigit, valor))
    if numeros:
        numero = int(numeros)
        if numero < 10:
            codigo_formatado = f"0{numero}"
        else:
            codigo_formatado = str(numero)
        e.control.value = codigo_formatado
        e.control.update()


def converter_para_maiusculo(e):
    if e.control.value:
        e.control.value = e.control.value.upper()
        e.control.update()


def editar_setor_view(page, conn, setor_id, voltar_callback, id_concurso):
    setor = obter_setor_por_id(conn, setor_id)
    if not setor:
        voltar_callback()
        return
    
    (id_setor, codigo, descricao, endereco, numero, bairro, complemento, 
     cidade, uf, cep, fone1, fone2, diretor, quant_sala, turno) = setor
    
    status_text = ft.Text("", size=13)
    
    if codigo and codigo.isdigit() and len(codigo) == 1:
        codigo = f"0{codigo}"
    
    campo_codigo = ft.TextField(value=codigo or "", label="CÓDIGO", width=200, bgcolor="#2A2A3E", color=ft.Colors.WHITE, keyboard_type=ft.KeyboardType.NUMBER, on_change=formatar_codigo, autofocus=True)
    campo_descricao = ft.TextField(value=(descricao or "").upper(), label="DESCRIÇÃO *", width=400, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_endereco = ft.TextField(value=(endereco or "").upper(), label="ENDEREÇO", width=400, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_numero = ft.TextField(value=numero or "", label="NÚMERO", width=150, bgcolor="#2A2A3E", color=ft.Colors.WHITE)
    campo_bairro = ft.TextField(value=(bairro or "").upper(), label="BAIRRO", width=200, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_complemento = ft.TextField(value=(complemento or "").upper(), label="COMPLEMENTO", width=200, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_cidade = ft.TextField(value=(cidade or "").upper(), label="CIDADE", width=200, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_uf = ft.TextField(value=(uf or "").upper(), label="UF", width=60, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_cep = ft.TextField(value=cep or "", label="CEP", width=120, bgcolor="#2A2A3E", color=ft.Colors.WHITE)
    campo_fone1 = ft.TextField(value=fone1 or "", label="TELEFONE 1", width=180, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=formatar_telefone)
    campo_fone2 = ft.TextField(value=fone2 or "", label="TELEFONE 2", width=180, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=formatar_telefone)
    campo_diretor = ft.TextField(value=(diretor or "").upper(), label="DIRETOR RESPONSÁVEL", width=300, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_quant_sala = ft.TextField(value=str(quant_sala) if quant_sala else "0", label="QUANTIDADE DE SALAS", width=180, bgcolor="#2A2A3E", color=ft.Colors.WHITE, keyboard_type=ft.KeyboardType.NUMBER)
    
    # Campo Turno
    opcoes_turno = [
        ft.dropdown.Option("0", "MANHÃ"),
        ft.dropdown.Option("1", "TARDE"),
        ft.dropdown.Option("2", "NOITE"),
    ]
    dropdown_turno = ft.Dropdown(
        label="TURNO",
        value=str(turno) if turno is not None else "0",
        options=opcoes_turno,
        width=150,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
    )
    
    aviso_text = ft.Text("", size=11, color=ft.Colors.ORANGE_400)
    
    def on_quant_change(e):
        if campo_quant_sala.value != str(quant_sala):
            aviso_text.value = "⚠️ ALTERAR A QUANTIDADE RECRIARÁ TODAS AS SALAS DESTE SETOR!"
        else:
            aviso_text.value = ""
        page.update()
    
    campo_quant_sala.on_change = on_quant_change
    
    def salvar_edicao(e):
        try:
            quant_sala_val = int(campo_quant_sala.value) if campo_quant_sala.value else 0
        except ValueError:
            quant_sala_val = 0
        
        turno_val = int(dropdown_turno.value) if dropdown_turno.value else 0
        
        sucesso = atualizar_setor_com_recriacao(
            conn, id_setor, campo_codigo.value, campo_descricao.value,
            campo_endereco.value, campo_numero.value, campo_bairro.value,
            campo_complemento.value, campo_cidade.value, campo_uf.value.upper(),
            campo_cep.value, campo_fone1.value, campo_fone2.value,
            campo_diretor.value, quant_sala_val, turno_val, id_concurso
        )
        
        if sucesso:
            status_text.value = "✓ SETOR ATUALIZADO COM SUCESSO!"
            status_text.color = ft.Colors.GREEN_400
            page.update()
            voltar_callback()
        else:
            status_text.value = "❌ ERRO AO ATUALIZAR SETOR!"
            status_text.color = ft.Colors.RED_400
            page.update()
    
    def cancelar_edicao(e):
        voltar_callback()
    
    btn_cancelar = ft.TextButton("CANCELAR", on_click=cancelar_edicao)
    btn_salvar = ft.FilledButton("SALVAR", on_click=salvar_edicao, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE)
    
    form_container = ft.Column([
        ft.Text("DADOS DO SETOR", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
        ft.Divider(),
        ft.Row([campo_codigo, campo_descricao], spacing=10, wrap=True),
        ft.Row([campo_endereco, campo_numero], spacing=10, wrap=True),
        ft.Row([campo_bairro, campo_complemento], spacing=10, wrap=True),
        ft.Row([campo_cidade, campo_uf, campo_cep], spacing=10, wrap=True),
        ft.Row([campo_fone1, campo_fone2], spacing=10, wrap=True),
        campo_diretor,
        ft.Row([campo_quant_sala, dropdown_turno], spacing=10, wrap=True),
        aviso_text,
        status_text,
        ft.Divider(),
        ft.Row([btn_cancelar, btn_salvar], alignment=ft.MainAxisAlignment.END, spacing=10),
    ], spacing=15, scroll=ft.ScrollMode.AUTO, expand=True)
    
    card = ft.Container(content=form_container, padding=30, bgcolor="#1E1E2E", border_radius=15, width=750)
    
    return ft.Container(
        content=ft.Column([ft.Row([ft.Icon(ft.Icons.LOCATION_ON, size=40, color=ft.Colors.BLUE_400), ft.Text(f"EDITAR SETOR #{id_setor}", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10), card], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True),
        expand=True, padding=20, bgcolor="#0A0E14",
    )


def novo_setor_view(page, conn, voltar_callback, id_concurso):
    status_text = ft.Text("", size=13)
    
    campo_codigo = ft.TextField(label="CÓDIGO", width=200, bgcolor="#2A2A3E", color=ft.Colors.WHITE, keyboard_type=ft.KeyboardType.NUMBER, on_change=formatar_codigo, autofocus=True)
    campo_descricao = ft.TextField(label="DESCRIÇÃO *", width=400, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_endereco = ft.TextField(label="ENDEREÇO", width=400, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_numero = ft.TextField(label="NÚMERO", width=150, bgcolor="#2A2A3E", color=ft.Colors.WHITE)
    campo_bairro = ft.TextField(label="BAIRRO", width=200, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_complemento = ft.TextField(label="COMPLEMENTO", width=200, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_cidade = ft.TextField(label="CIDADE", width=200, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_uf = ft.TextField(label="UF", width=60, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_cep = ft.TextField(label="CEP", width=120, bgcolor="#2A2A3E", color=ft.Colors.WHITE)
    campo_fone1 = ft.TextField(label="TELEFONE 1", width=180, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=formatar_telefone)
    campo_fone2 = ft.TextField(label="TELEFONE 2", width=180, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=formatar_telefone)
    campo_diretor = ft.TextField(label="DIRETOR RESPONSÁVEL", width=300, bgcolor="#2A2A3E", color=ft.Colors.WHITE, on_change=converter_para_maiusculo)
    campo_quant_sala = ft.TextField(label="QUANTIDADE DE SALAS", width=180, bgcolor="#2A2A3E", color=ft.Colors.WHITE, keyboard_type=ft.KeyboardType.NUMBER, value="0")
    
    # Campo Turno
    opcoes_turno = [
        ft.dropdown.Option("0", "MANHÃ"),
        ft.dropdown.Option("1", "TARDE"),
        ft.dropdown.Option("2", "NOITE"),
    ]
    dropdown_turno = ft.Dropdown(
        label="TURNO",
        value="0",
        options=opcoes_turno,
        width=150,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
    )
    
    info_text = ft.Text("AS SALAS SERÃO CRIADAS AUTOMATICAMENTE COM OS NOMES: SALA 01, SALA 02, ETC.", size=11, color=ft.Colors.BLUE_400)
    
    def salvar_novo(e):
        if not campo_descricao.value:
            status_text.value = "❌ A DESCRIÇÃO É OBRIGATÓRIA!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        try:
            quant_sala_val = int(campo_quant_sala.value) if campo_quant_sala.value else 0
        except ValueError:
            quant_sala_val = 0
        
        turno_val = int(dropdown_turno.value) if dropdown_turno.value else 0
        
        sucesso = adicionar_setor(
            conn, id_concurso, campo_codigo.value, campo_descricao.value,
            campo_endereco.value, campo_numero.value, campo_bairro.value,
            campo_complemento.value, campo_cidade.value, campo_uf.value.upper(),
            campo_cep.value, campo_fone1.value, campo_fone2.value,
            campo_diretor.value, quant_sala_val, turno_val
        )
        
        if sucesso:
            status_text.value = f"✓ SETOR ADICIONADO COM {quant_sala_val} SALA(S) CRIADA(S) AUTOMATICAMENTE!"
            status_text.color = ft.Colors.GREEN_400
            page.update()
            voltar_callback()
        else:
            status_text.value = "❌ ERRO AO ADICIONAR SETOR!"
            status_text.color = ft.Colors.RED_400
            page.update()
    
    def cancelar_novo(e):
        voltar_callback()
    
    btn_cancelar = ft.TextButton("CANCELAR", on_click=cancelar_novo)
    btn_salvar = ft.FilledButton("SALVAR", on_click=salvar_novo, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE)
    
    form_container = ft.Column([
        ft.Text("DADOS DO SETOR", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
        ft.Divider(),
        ft.Row([campo_codigo, campo_descricao], spacing=10, wrap=True),
        ft.Row([campo_endereco, campo_numero], spacing=10, wrap=True),
        ft.Row([campo_bairro, campo_complemento], spacing=10, wrap=True),
        ft.Row([campo_cidade, campo_uf, campo_cep], spacing=10, wrap=True),
        ft.Row([campo_fone1, campo_fone2], spacing=10, wrap=True),
        campo_diretor,
        ft.Row([campo_quant_sala, dropdown_turno], spacing=10, wrap=True),
        info_text,
        status_text,
        ft.Divider(),
        ft.Row([btn_cancelar, btn_salvar], alignment=ft.MainAxisAlignment.END, spacing=10),
    ], spacing=15, scroll=ft.ScrollMode.AUTO, expand=True)
    
    card = ft.Container(content=form_container, padding=30, bgcolor="#1E1E2E", border_radius=15, width=750)
    
    return ft.Container(
        content=ft.Column([
            ft.Row([ft.Icon(ft.Icons.ADD_LOCATION, size=40, color=ft.Colors.BLUE_400), ft.Text("NOVO SETOR", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10),
            card,
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True),
        expand=True, padding=20, bgcolor="#0A0E14",
    )