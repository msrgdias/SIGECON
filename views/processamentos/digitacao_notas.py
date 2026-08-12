# views/processamentos/digitacao_notas.py
import flet as ft
import re
from services.notas_service import (
    buscar_cargos_por_tipo_nota,
    buscar_candidatos_para_digitacao,
    salvar_nota_pratica,
    salvar_nota_titulos,
    salvar_eliminado,
    recalcular_posicoes
)

def extrair_id_concurso(titulo_concurso):
    """Extrai o ID do concurso do título"""
    if not titulo_concurso:
        return None
    
    if str(titulo_concurso).isdigit():
        return int(titulo_concurso)
    
    match = re.match(r'^(\d+)\s*[-–]\s*', str(titulo_concurso))
    if match:
        return int(match.group(1))
    
    return None


def converter_para_float(valor_str):
    """Converte string para float aceitando vírgula ou ponto"""
    if not valor_str or valor_str == "":
        return None
    
    valor_str = valor_str.strip()
    valor_str = valor_str.replace(',', '.')
    
    try:
        return float(valor_str)
    except ValueError:
        print(f"❌ Erro ao converter: '{valor_str}'")
        return None


def formatar_nota_para_exibicao(valor):
    """Formata a nota para exibição"""
    if valor is None:
        return ""
    try:
        if float(valor).is_integer():
            return str(int(valor))
        else:
            return f"{valor:.2f}".replace('.', ',')
    except:
        return str(valor)


def digitacao_notas_view(page: ft.Page, conn, set_content, titulo_concurso):
    
    # =========================================================
    # VARIÁVEIS
    # =========================================================
    
    id_concurso = extrair_id_concurso(titulo_concurso)
    
    if not id_concurso:
        print(f"⚠️ Não foi possível extrair ID de: '{titulo_concurso}', tentando buscar do banco...")
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CURSOS ORDER BY ID_CONCURSO")
            resultado = cursor.fetchone()
            if resultado:
                id_concurso = resultado[0]
                print(f"✅ ID do concurso encontrado no banco: {id_concurso}")
            else:
                id_concurso = 181
        except Exception as e:
            print(f"❌ Erro ao buscar ID: {e}")
            id_concurso = 181
    
    print(f"📌 ID do concurso: {id_concurso}")
    
    cargos = []
    candidatos = []
    valores_temporarios = {}
    
    # Criar os controles
    titulo_tela = ft.Text("DIGITAÇÃO DE NOTAS - PRÁTICA/TÍTULOS", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    tipo_nota_radio_group = ft.RadioGroup(
        value="AMBOS",
        content=ft.Row([
            ft.Radio(value="PRATICA", label="Apenas Prova Prática"),
            ft.Radio(value="TITULOS", label="Apenas Títulos"),
            ft.Radio(value="AMBOS", label="Prática e Títulos"),
        ], spacing=20, alignment=ft.MainAxisAlignment.CENTER),
    )
    
    cargo_dropdown = ft.Dropdown(
        label="SELECIONE O CARGO",
        width=500,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
    )
    
    btn_carregar = ft.FilledButton(
        "CARREGAR CANDIDATOS",
        icon=ft.Icons.SEARCH,
        bgcolor=ft.Colors.BLUE_400,
        color=ft.Colors.WHITE,
        width=250,
    )
    
    titulo_cargo = ft.Text("CANDIDATOS", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    tabela_candidatos = ft.Column(spacing=5, scroll=ft.ScrollMode.AUTO, height=450)
    
    btn_recalcular = ft.FilledButton(
        "RECALCULAR CLASSIFICAÇÃO",
        icon=ft.Icons.REFRESH,
        bgcolor=ft.Colors.ORANGE_400,
        color=ft.Colors.WHITE,
        width=280,
    )
    
    # =========================================================
    # FUNÇÕES DE DIÁLOGO
    # =========================================================
    
    def fechar_overlay(overlay):
        if overlay in page.overlay:
            page.overlay.remove(overlay)
            page.update()
    
    def mostrar_dialogo_confirmacao(titulo, mensagem, cor_icone, cor_botao, ao_confirmar, ao_cancelar=None):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        icon_color = ft.Colors.BLUE_400
        if cor_icone == ft.Icons.WARNING:
            icon_color = ft.Colors.ORANGE_400
        elif cor_icone == ft.Icons.CHECK_CIRCLE:
            icon_color = ft.Colors.GREEN_400
        elif cor_icone == ft.Icons.ERROR:
            icon_color = ft.Colors.RED_400
        
        conteudo = ft.Column([
            ft.Row([ft.Icon(cor_icone, size=40, color=icon_color), 
                   ft.Text(titulo, size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                   spacing=15, alignment=ft.MainAxisAlignment.CENTER),
            ft.Divider(color=ft.Colors.GREY_800),
            ft.Text(mensagem, size=14, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            ft.Row([
                ft.OutlinedButton("CANCELAR", on_click=lambda ev: [fechar_overlay(overlay_container), ao_cancelar() if ao_cancelar else None], 
                                 style=ft.ButtonStyle(color=ft.Colors.GREY_400, side=ft.BorderSide(1, ft.Colors.GREY_600), padding=12), 
                                 expand=True),
                ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar_overlay(overlay_container), ao_confirmar()],
                               bgcolor=cor_botao, color=ft.Colors.WHITE, 
                               style=ft.ButtonStyle(padding=12), expand=True),
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
        ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        
        dialog_card = ft.Container(
            width=450,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=conteudo,
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([dialog_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def mostrar_dialogo_sucesso(mensagem):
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
                ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=40, color=ft.Colors.GREEN_400), 
                       ft.Text("SUCESSO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                   bgcolor=ft.Colors.GREEN_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def mostrar_dialogo_erro(mensagem):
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
                ft.Row([ft.Icon(ft.Icons.ERROR, size=40, color=ft.Colors.RED_400), 
                       ft.Text("ERRO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                   bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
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
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), 
                       ft.Text("ATENÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], 
                       spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), 
                                   bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    # =========================================================
    # FUNÇÕES PRINCIPAIS
    # =========================================================
    
    def carregar_cargos(tipo=None):
        nonlocal cargos, candidatos
        
        if tipo is None:
            tipo = tipo_nota_radio_group.value
        
        print(f"\n{'='*50}")
        print(f"📋 CARREGANDO CARGOS PARA TIPO: {tipo}")
        print(f"   ID do concurso: {id_concurso}")
        print(f"{'='*50}")
        
        cargos = buscar_cargos_por_tipo_nota(conn, id_concurso, tipo)
        
        cargo_dropdown.options.clear()
        
        if cargos:
            cargo_dropdown.options.append(ft.dropdown.Option("", "Selecione um cargo..."))
            for cargo in cargos:
                cargo_dropdown.options.append(
                    ft.dropdown.Option(str(cargo['id_curso']), f"{cargo['curso']} - {cargo['nivel']}")
                )
        else:
            cargo_dropdown.options.append(ft.dropdown.Option("", "Nenhum cargo encontrado"))
        
        cargo_dropdown.value = None
        candidatos = []
        valores_temporarios.clear()
        
        tabela_candidatos.controls.clear()
        tabela_candidatos.controls.append(
            ft.Container(
                content=ft.Text("Selecione um cargo e clique em 'CARREGAR CANDIDATOS'", 
                               size=14, color=ft.Colors.GREY_400),
                padding=30,
            )
        )
        
        titulo_cargo.value = "CANDIDATOS"
        page.update()
    
    def carregar_candidatos(e=None):
        nonlocal candidatos
        
        print(f"\n{'='*50}")
        print(f"📋 CARREGANDO CANDIDATOS")
        print(f"{'='*50}")
        
        if not cargo_dropdown.value or cargo_dropdown.value == "":
            mostrar_mensagem_aviso("Selecione um cargo primeiro!")
            return
        
        id_curso = int(cargo_dropdown.value)
        tipo = tipo_nota_radio_group.value
        
        cargo_selecionado = None
        for cargo in cargos:
            if cargo['id_curso'] == id_curso:
                cargo_selecionado = cargo
                break
        
        if not cargo_selecionado:
            mostrar_mensagem_aviso("Cargo não encontrado!")
            return
        
        print(f"   Cargo: {cargo_selecionado['curso']} (ID: {id_curso})")
        print(f"   Tipo: {tipo}")
        
        candidatos = buscar_candidatos_para_digitacao(conn, id_concurso, id_curso, tipo)
        print(f"   Candidatos encontrados: {len(candidatos)}")
        
        for c in candidatos:
            chave = f"{c['id_insc']}_PRATICA"
            if 'nota_atual' in c:
                valores_temporarios[chave] = c['nota_atual']
            if 'nota_pratica' in c:
                valores_temporarios[f"{c['id_insc']}_PRATICA"] = c['nota_pratica']
            if 'nota_titulos' in c:
                valores_temporarios[f"{c['id_insc']}_TITULOS"] = c['nota_titulos']
        
        titulo_cargo.value = f"CANDIDATOS - {cargo_selecionado['curso']}"
        
        if not candidatos:
            mostrar_mensagem_aviso(f"Nenhum candidato encontrado para {cargo_selecionado['curso']}")
        
        montar_tabela_candidatos()
    
    def salvar_nota(candidato, tipo):
        """Salva a nota do candidato"""
        chave = f"{candidato['id_insc']}_{tipo}"
        valor_str = valores_temporarios.get(chave, "")
        
        print(f"\n💾 SALVANDO NOTA")
        print(f"   Candidato: {candidato['nome']}")
        print(f"   Tipo: {tipo}")
        print(f"   Valor: '{valor_str}'")
        
        if not valor_str or valor_str == "":
            nota = 0
        else:
            nota = converter_para_float(valor_str)
            if nota is None:
                mostrar_mensagem_aviso("Digite um valor numérico válido! (Ex: 10,5 ou 10.5)")
                return
            if nota < 0 or nota > 100:
                mostrar_mensagem_aviso("A nota deve estar entre 0 e 100!")
                return
        
        print(f"   Nota convertida: {nota}")
        
        sucesso = False
        if tipo == "PRATICA":
            sucesso = salvar_nota_pratica(conn, candidato['id_insc'], nota)
            if sucesso:
                if 'nota_pratica' in candidato:
                    candidato['nota_pratica'] = nota
                else:
                    candidato['nota_atual'] = nota
        else:
            sucesso = salvar_nota_titulos(conn, candidato['id_insc'], nota)
            if sucesso:
                if 'nota_titulos' in candidato:
                    candidato['nota_titulos'] = nota
                else:
                    candidato['nota_atual'] = nota
        
        if sucesso:
            print(f"   ✅ Nota salva com sucesso!")
            montar_tabela_candidatos()
            mostrar_dialogo_sucesso(f"Nota {tipo}: {formatar_nota_para_exibicao(nota)}")
        else:
            print(f"   ❌ Erro ao salvar nota!")
            mostrar_dialogo_erro("Erro ao salvar nota!")
    
    def atualizar_valor_temporario(candidato, tipo, valor):
        """Atualiza o valor temporário"""
        chave = f"{candidato['id_insc']}_{tipo}"
        valores_temporarios[chave] = valor
        print(f"📝 Valor temporário atualizado: {candidato['nome']} - {tipo} = '{valor}'")
    
    def atualizar_eliminado(candidato, valor):
        """Atualiza o status de eliminado do candidato"""
        eliminado = valor == True
        print(f"\n📝 ATUALIZANDO ELIMINADO")
        print(f"   Candidato: {candidato['nome']}")
        print(f"   Eliminado: {eliminado}")
        
        candidato['eliminado'] = eliminado
        
        if eliminado:
            if 'nota_atual' in candidato and candidato['nota_atual'] != 0:
                candidato['nota_atual'] = 0
                salvar_nota_pratica(conn, candidato['id_insc'], 0)
            else:
                if 'nota_pratica' in candidato and candidato['nota_pratica'] != 0:
                    candidato['nota_pratica'] = 0
                    salvar_nota_pratica(conn, candidato['id_insc'], 0)
                if 'nota_titulos' in candidato and candidato['nota_titulos'] != 0:
                    candidato['nota_titulos'] = 0
                    salvar_nota_titulos(conn, candidato['id_insc'], 0)
            valores_temporarios[f"{candidato['id_insc']}_PRATICA"] = 0
            valores_temporarios[f"{candidato['id_insc']}_TITULOS"] = 0
        
        if salvar_eliminado(conn, candidato['id_insc'], eliminado):
            print(f"   ✅ Eliminado atualizado com sucesso!")
            montar_tabela_candidatos()
            mostrar_dialogo_sucesso(f"Candidato {'ELIMINADO' if eliminado else 'REATIVADO'}!")
        else:
            print(f"   ❌ Erro ao atualizar eliminado!")
            mostrar_dialogo_erro("Erro ao atualizar status!")
    
    def montar_tabela_candidatos():
        """Monta a tabela de candidatos com campos para digitação - ALINHADA CORRETAMENTE"""
        tabela_candidatos.controls.clear()
        
        if not candidatos:
            tabela_candidatos.controls.append(
                ft.Container(
                    content=ft.Text("Nenhum candidato encontrado para este cargo", 
                                   size=14, color=ft.Colors.GREY_400),
                    padding=30,
                )
            )
            page.update()
            return
        
        tipo = tipo_nota_radio_group.value
        
        print(f"\n📋 MONTANDO TABELA DE CANDIDATOS")
        print(f"   Tipo: {tipo}")
        print(f"   Total candidatos: {len(candidatos)}")
        
        # LARGURAS DAS COLUNAS (ajustadas para alinhamento)
        largura_numero = 50
        largura_nome = 350
        largura_cpf = 130
        largura_nota_objetiva = 100
        largura_nota = 90
        largura_salvar = 60
        largura_eliminado = 90
        
        # Cabeçalho
        if tipo == "PRATICA":
            headers = [
                ("#", largura_numero),
                ("NOME DO CANDIDATO", largura_nome),
                ("CPF", largura_cpf),
                ("NOTA OBJETIVA", largura_nota_objetiva),
                ("NOTA PRÁTICA", largura_nota),
                ("SALVAR", largura_salvar),
                ("ELIMINADO", largura_eliminado),
            ]
        elif tipo == "TITULOS":
            headers = [
                ("#", largura_numero),
                ("NOME DO CANDIDATO", largura_nome),
                ("CPF", largura_cpf),
                ("NOTA OBJETIVA", largura_nota_objetiva),
                ("NOTA TÍTULOS", largura_nota),
                ("SALVAR", largura_salvar),
                ("ELIMINADO", largura_eliminado),
            ]
        else:  # AMBOS
            headers = [
                ("#", largura_numero),
                ("NOME DO CANDIDATO", largura_nome),
                ("CPF", largura_cpf),
                ("NOTA OBJETIVA", largura_nota_objetiva),
                ("NOTA PRÁTICA", largura_nota),
                ("SALVAR P", largura_salvar),
                ("NOTA TÍTULOS", largura_nota),
                ("SALVAR T", largura_salvar),
                ("ELIMINADO", largura_eliminado),
            ]
        
        header_controls = []
        for texto, largura in headers:
            header_controls.append(
                ft.Container(
                    width=largura,
                    content=ft.Text(texto, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER if texto != "NOME DO CANDIDATO" else ft.TextAlign.LEFT),
                )
            )
        
        header_row = ft.Row(header_controls, spacing=10, alignment=ft.MainAxisAlignment.START)
        
        cabecalho = ft.Container(
            content=header_row,
            padding=ft.padding.symmetric(horizontal=10, vertical=12),
            bgcolor="#2A2A3E",
            border_radius=8,
        )
        tabela_candidatos.controls.append(cabecalho)
        
        # Linhas
        for idx, candidato in enumerate(candidatos, 1):
            cor_fundo = "#1E1E2E" if idx % 2 == 0 else "#252536"
            
            row_controls = []
            
            # Número
            row_controls.append(ft.Container(width=largura_numero, content=ft.Text(str(idx), size=12, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER)))
            
            # Nome
            row_controls.append(ft.Container(width=largura_nome, content=ft.Text(candidato['nome'][:50], size=12, color=ft.Colors.WHITE, text_align=ft.TextAlign.LEFT)))
            
            # CPF
            row_controls.append(ft.Container(width=largura_cpf, content=ft.Text(candidato['cpf'], size=12, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER)))
            
            # Nota Objetiva
            row_controls.append(ft.Container(width=largura_nota_objetiva, content=ft.Text(f"{candidato['nota_objetiva']:.2f}".replace('.', ','), size=12, color=ft.Colors.BLUE_400, text_align=ft.TextAlign.CENTER)))
            
            if tipo == "PRATICA":
                chave = f"{candidato['id_insc']}_PRATICA"
                valor_atual = valores_temporarios.get(chave, candidato.get('nota_atual', 0))
                
                campo = ft.TextField(
                    value=formatar_nota_para_exibicao(valor_atual),
                    width=largura_nota - 10,
                    height=40,
                    text_align=ft.TextAlign.CENTER,
                    bgcolor="#2A2A3E",
                    color=ft.Colors.WHITE,
                    border_color=ft.Colors.BLUE_400,
                    border_radius=8,
                    hint_text="0-100",
                    disabled=candidato.get('eliminado', False)
                )
                campo.on_change = lambda e, c=candidato, t="PRATICA": atualizar_valor_temporario(c, t, e.control.value)
                
                btn_salvar = ft.IconButton(
                    icon=ft.Icons.SAVE,
                    icon_color=ft.Colors.GREEN_400,
                    tooltip="Salvar nota",
                    disabled=candidato.get('eliminado', False)
                )
                btn_salvar.on_click = lambda e, c=candidato, t="PRATICA": salvar_nota(c, t)
                
                chk_eliminado = ft.Checkbox(
                    value=candidato.get('eliminado', False),
                    label="",
                    check_color=ft.Colors.RED_400,
                )
                chk_eliminado.on_change = lambda e, c=candidato: atualizar_eliminado(c, e.control.value)
                
                row_controls.append(ft.Container(width=largura_nota, content=campo))
                row_controls.append(ft.Container(width=largura_salvar, content=btn_salvar))
                row_controls.append(ft.Container(width=largura_eliminado, content=chk_eliminado))
                
            elif tipo == "TITULOS":
                chave = f"{candidato['id_insc']}_TITULOS"
                valor_atual = valores_temporarios.get(chave, candidato.get('nota_atual', 0))
                
                campo = ft.TextField(
                    value=formatar_nota_para_exibicao(valor_atual),
                    width=largura_nota - 10,
                    height=40,
                    text_align=ft.TextAlign.CENTER,
                    bgcolor="#2A2A3E",
                    color=ft.Colors.WHITE,
                    border_color=ft.Colors.BLUE_400,
                    border_radius=8,
                    hint_text="0-100",
                    disabled=candidato.get('eliminado', False)
                )
                campo.on_change = lambda e, c=candidato, t="TITULOS": atualizar_valor_temporario(c, t, e.control.value)
                
                btn_salvar = ft.IconButton(
                    icon=ft.Icons.SAVE,
                    icon_color=ft.Colors.GREEN_400,
                    tooltip="Salvar nota",
                    disabled=candidato.get('eliminado', False)
                )
                btn_salvar.on_click = lambda e, c=candidato, t="TITULOS": salvar_nota(c, t)
                
                chk_eliminado = ft.Checkbox(
                    value=candidato.get('eliminado', False),
                    label="",
                    check_color=ft.Colors.RED_400,
                )
                chk_eliminado.on_change = lambda e, c=candidato: atualizar_eliminado(c, e.control.value)
                
                row_controls.append(ft.Container(width=largura_nota, content=campo))
                row_controls.append(ft.Container(width=largura_salvar, content=btn_salvar))
                row_controls.append(ft.Container(width=largura_eliminado, content=chk_eliminado))
                
            else:  # AMBOS
                # Nota Prática
                chave_p = f"{candidato['id_insc']}_PRATICA"
                valor_pratica = valores_temporarios.get(chave_p, candidato.get('nota_pratica', 0))
                
                campo_pratica = ft.TextField(
                    value=formatar_nota_para_exibicao(valor_pratica),
                    width=largura_nota - 10,
                    height=40,
                    text_align=ft.TextAlign.CENTER,
                    bgcolor="#2A2A3E",
                    color=ft.Colors.WHITE,
                    border_color=ft.Colors.BLUE_400,
                    border_radius=8,
                    hint_text="0-100",
                    disabled=candidato.get('eliminado', False) or not candidato.get('tem_pratica', False)
                )
                campo_pratica.on_change = lambda e, c=candidato, t="PRATICA": atualizar_valor_temporario(c, t, e.control.value)
                
                btn_salvar_p = ft.IconButton(
                    icon=ft.Icons.SAVE,
                    icon_color=ft.Colors.GREEN_400,
                    tooltip="Salvar nota prática",
                    disabled=candidato.get('eliminado', False) or not candidato.get('tem_pratica', False)
                )
                btn_salvar_p.on_click = lambda e, c=candidato, t="PRATICA": salvar_nota(c, t)
                
                # Nota Títulos
                chave_t = f"{candidato['id_insc']}_TITULOS"
                valor_titulos = valores_temporarios.get(chave_t, candidato.get('nota_titulos', 0))
                
                campo_titulos = ft.TextField(
                    value=formatar_nota_para_exibicao(valor_titulos),
                    width=largura_nota - 10,
                    height=40,
                    text_align=ft.TextAlign.CENTER,
                    bgcolor="#2A2A3E",
                    color=ft.Colors.WHITE,
                    border_color=ft.Colors.BLUE_400,
                    border_radius=8,
                    hint_text="0-100",
                    disabled=candidato.get('eliminado', False) or not candidato.get('tem_titulos', False)
                )
                campo_titulos.on_change = lambda e, c=candidato, t="TITULOS": atualizar_valor_temporario(c, t, e.control.value)
                
                btn_salvar_t = ft.IconButton(
                    icon=ft.Icons.SAVE,
                    icon_color=ft.Colors.GREEN_400,
                    tooltip="Salvar nota títulos",
                    disabled=candidato.get('eliminado', False) or not candidato.get('tem_titulos', False)
                )
                btn_salvar_t.on_click = lambda e, c=candidato, t="TITULOS": salvar_nota(c, t)
                
                chk_eliminado = ft.Checkbox(
                    value=candidato.get('eliminado', False),
                    label="",
                    check_color=ft.Colors.RED_400,
                )
                chk_eliminado.on_change = lambda e, c=candidato: atualizar_eliminado(c, e.control.value)
                
                # Adicionar à linha
                if candidato.get('tem_pratica', False):
                    row_controls.append(ft.Container(width=largura_nota, content=campo_pratica))
                    row_controls.append(ft.Container(width=largura_salvar, content=btn_salvar_p))
                else:
                    row_controls.append(ft.Container(width=largura_nota, content=ft.Text("N/A", size=12, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER)))
                    row_controls.append(ft.Container(width=largura_salvar, content=ft.Text("", size=12)))
                
                if candidato.get('tem_titulos', False):
                    row_controls.append(ft.Container(width=largura_nota, content=campo_titulos))
                    row_controls.append(ft.Container(width=largura_salvar, content=btn_salvar_t))
                else:
                    row_controls.append(ft.Container(width=largura_nota, content=ft.Text("N/A", size=12, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER)))
                    row_controls.append(ft.Container(width=largura_salvar, content=ft.Text("", size=12)))
                
                row_controls.append(ft.Container(width=largura_eliminado, content=chk_eliminado))
            
            linha = ft.Container(
                content=ft.Row(row_controls, spacing=10, alignment=ft.MainAxisAlignment.START, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                padding=ft.padding.symmetric(horizontal=10, vertical=10),
                bgcolor=cor_fundo,
                border_radius=5,
            )
            tabela_candidatos.controls.append(linha)
        
        page.update()
        print(f"✅ Tabela atualizada com {len(candidatos)} candidatos")
    
    def executar_recalculo(id_curso):
        print(f"\n{'='*50}")
        print(f"🔄 EXECUTANDO RECÁLCULO")
        print(f"   ID do concurso: {id_concurso}")
        print(f"   ID do curso: {id_curso}")
        print(f"{'='*50}")
        
        try:
            cargo_nome = "Cargo"
            for cargo in cargos:
                if cargo['id_curso'] == id_curso:
                    cargo_nome = cargo['curso']
                    break
            
            # Obter o tipo de nota selecionado
            tipo_nota = tipo_nota_radio_group.value
            
            # Passar o tipo de nota para o recalculo
            total = recalcular_posicoes(conn, id_concurso, id_curso, tipo_nota)
            
            # Determinar os critérios usados para exibição
            if tipo_nota == "PRATICA":
                criterios = "1. Maior média geral\n2. Maior nota prática\n3. Menor sequencial"
            elif tipo_nota == "TITULOS":
                criterios = "1. Maior média geral\n2. Menor sequencial"
            else:
                criterios = "1. Maior média geral\n2. Maior nota prática\n3. Maior nota títulos\n4. Menor sequencial"
            
            if total > 0:
                mostrar_dialogo_sucesso(f"Classificação recalculada com sucesso!\n\nCargo: {cargo_nome}\n{total} candidatos reordenados.\n\nCritérios de desempate:\n{criterios}")
                carregar_candidatos()
            else:
                mostrar_dialogo_erro(f"Nenhum candidato encontrado para recalcular!\n\nCargo: {cargo_nome}")
                
        except Exception as ex:
            print(f"❌ Erro ao recalcular: {ex}")
            import traceback
            traceback.print_exc()
            mostrar_dialogo_erro(f"Erro ao recalcular classificação:\n{str(ex)[:200]}")
    
    def recalcular_classificacao(e):
        print(f"\n{'='*50}")
        print(f"🔄 BOTÃO RECALCULAR CLICADO")
        print(f"   cargo_dropdown.value = {cargo_dropdown.value}")
        print(f"{'='*50}")
        
        if not cargo_dropdown.value or cargo_dropdown.value == "":
            mostrar_mensagem_aviso("Selecione um cargo primeiro!")
            return
        
        id_curso = int(cargo_dropdown.value)
        tipo_nota = tipo_nota_radio_group.value
        
        cargo_nome = "Cargo"
        for cargo in cargos:
            if cargo['id_curso'] == id_curso:
                cargo_nome = cargo['curso']
                break
        
        # Determinar os critérios usados para exibição
        if tipo_nota == "PRATICA":
            criterios = "1. Maior média geral\n2. Maior nota prática\n3. Menor sequencial"
        elif tipo_nota == "TITULOS":
            criterios = "1. Maior média geral\n2. Menor sequencial"
        else:
            criterios = "1. Maior média geral\n2. Maior nota prática\n3. Maior nota títulos\n4. Menor sequencial"
        
        mostrar_dialogo_confirmacao(
            titulo="CONFIRMAR RECÁLCULO",
            mensagem=f"Deseja recalcular a classificação para o cargo {cargo_nome}?\n\nTipo: {tipo_nota}\n\nCritérios de desempate:\n{criterios}",
            cor_icone=ft.Icons.INFO,
            cor_botao=ft.Colors.ORANGE_400,
            ao_confirmar=lambda: executar_recalculo(id_curso)
        )
    
    def on_tipo_nota_change(e):
        print(f"\n📌 TIPO DE NOTA ALTERADO PARA: {tipo_nota_radio_group.value}")
        carregar_cargos(tipo_nota_radio_group.value)
    
    def on_cargo_change(e):
        print(f"\n📌 CARGO ALTERADO PARA: {cargo_dropdown.value}")
    
    # Configurar os callbacks
    tipo_nota_radio_group.on_change = on_tipo_nota_change
    cargo_dropdown.on_change = on_cargo_change
    btn_carregar.on_click = carregar_candidatos
    btn_recalcular.on_click = recalcular_classificacao
    
    # =========================================================
    # LAYOUT
    # =========================================================
    
    instrucoes_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), 
                       ft.Text("INSTRUÇÕES", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "1. Selecione o tipo de nota (Prática, Títulos ou Ambos)\n"
                    "2. Escolha um cargo da lista\n"
                    "3. Clique em 'CARREGAR CANDIDATOS'\n"
                    "4. Digite as notas nos campos (0 a 100)\n"
                    "   - Use ponto (.) ou vírgula (,) para decimais\n"
                    "5. Clique no botão SALVAR (💾) para cada nota\n"
                    "6. Marque 'ELIMINADO' para candidatos eliminados\n"
                    "7. Clique em 'RECALCULAR CLASSIFICAÇÃO' após lançar todas as notas\n\n"
                    "📌 Critérios de desempate:\n"
                    "   • Prova Prática: Média > Nota Prática > Sequencial\n"
                    "   • Prova Títulos: Média > Sequencial\n"
                    "   • Ambos: Média > Prática > Títulos > Sequencial",
                    size=12,
                    color=ft.Colors.GREY_400,
                ),
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
        ),
    )
    
    config_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.SETTINGS, size=20, color=ft.Colors.PURPLE_400), 
                       ft.Text("CONFIGURAÇÃO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([tipo_nota_radio_group], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([cargo_dropdown, btn_carregar], alignment=ft.MainAxisAlignment.CENTER, spacing=10),
            ], spacing=15),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
        ),
    )
    
    tabela_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.TABLE_CHART, size=20, color=ft.Colors.GREEN_400), titulo_cargo], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                tabela_candidatos,
            ], spacing=10),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
        ),
    )
    
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.EDIT_NOTE, size=40, color=ft.Colors.GREEN_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            instrucoes_card,
            ft.Container(height=20),
            config_card,
            ft.Container(height=20),
            tabela_card,
            ft.Container(height=20),
            ft.Row([btn_recalcular], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=30),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    
    tabela_candidatos.controls.append(
        ft.Container(
            content=ft.Text("Selecione um cargo e clique em 'CARREGAR CANDIDATOS'", 
                           size=14, color=ft.Colors.GREY_400),
            padding=30,
        )
    )
    
    carregar_cargos("AMBOS")
    
    return ft.Container(
        content=conteudo_principal,
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )