import flet as ft
from services.calculo_notas_service import (
    calcular_notas_concurso,
    limpar_calculo_notas,
    verificar_existencia_calculo,
    obter_resumo_calculo,
    recalcular_notas_candidato
)
from services.classificacao_service import gerar_classificacao, recalcular_classificacao_cargo
from services.conferencia_service import (
    buscar_candidato_por_inscricao,
    buscar_candidato_por_cpf,
    buscar_notas_candidato,
    buscar_gabarito_oficial,
    atualizar_gabarito_candidato,
    recalcular_nota_total_candidato,
    atualizar_listagem_candidato,
    recalcular_classificacao_curso,
    buscar_nova_posicao
)
import re


def conferencia_view(page, conn, set_content, titulo_concurso):

    # =========================================================
    # VARIÁVEIS DE ESTADO
    # =========================================================
    id_concurso = titulo_concurso.split(' - ')[0] if ' - ' in titulo_concurso else titulo_concurso
    candidato_atual = None
    notas_candidato = []
    respostas_unificadas = ""
    gabarito_unificado = ""
    questao_destaque = -1

    mensagem_confirmacao = ft.Text("", size=11, color=ft.Colors.GREEN_400)
    popup_overlay = None
    
    # Containers
    tabelas_container = ft.Container(visible=False)
    info_candidato_col = ft.Container(visible=False)
    campo_respostas_unificado = None
    campo_respostas_container = ft.Container()

    # =========================================================
    # CAMPOS DE BUSCA
    # =========================================================
    campo_inscricao = ft.TextField(
        label="NÚMERO DE INSCRIÇÃO",
        hint_text="7 dígitos",
        width=220,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        text_size=12,
        content_padding=ft.Padding(10, 10, 10, 10),
        border_radius=8,
        max_length=7,
        input_filter=ft.InputFilter(allow=True, regex_string=r"[0-9]", replacement_string=""),
    )

    campo_cpf = ft.TextField(
        label="CPF",
        hint_text="000.000.000-00",
        width=220,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        text_size=12,
        content_padding=ft.Padding(10, 10, 10, 10),
        border_radius=8,
        max_length=14,
    )

    status_text = ft.Text("", size=11, color=ft.Colors.GREY_400)

    # =========================================================
    # FUNÇÕES
    # =========================================================
    def fechar_popup_overlay():
        nonlocal popup_overlay
        if popup_overlay and popup_overlay in page.overlay:
            page.overlay.remove(popup_overlay)
            page.update()
            popup_overlay = None

    # =========================================================
    # CRIAÇÃO DAS TABELAS
    # =========================================================
    def criar_tabela_respostas(respostas, gabarito, total_questoes, questao_highlight=-1):
        if not respostas:
            return ft.Text("Nenhuma resposta", size=10, color=ft.Colors.GREY_400)
        if not gabarito:
            return ft.Text("Gabarito indisponível", size=10, color=ft.Colors.RED_400)

        ru = respostas.upper()
        gu = gabarito.upper()
        CELL_W, CELL_H = 38, 42

        linhas = []
        for linha_idx in range(0, total_questoes, 10):
            linha_cells = []
            for col in range(10):
                num_questao = linha_idx + col
                if num_questao >= total_questoes:
                    linha_cells.append(ft.Container(width=CELL_W, height=CELL_H))
                    continue
                
                char = ru[num_questao] if num_questao < len(ru) else "?"
                
                if num_questao < len(gu):
                    if char == gu[num_questao]:
                        bgcolor = ft.Colors.GREEN_700
                        text_color = ft.Colors.WHITE
                    else:
                        bgcolor = ft.Colors.RED_700
                        text_color = ft.Colors.WHITE
                else:
                    bgcolor = ft.Colors.GREY_800
                    text_color = ft.Colors.GREY_400
                
                if num_questao == questao_highlight:
                    border = ft.Border.all(1.5, ft.Colors.YELLOW_400)
                else:
                    border = ft.Border.all(0.5, ft.Colors.GREY_700)
                
                def make_cb(idx, r, g):
                    return lambda e: abrir_edicao_questao(idx, r, g)
                
                cb = make_cb(num_questao, 
                            ru[num_questao] if num_questao < len(ru) else "?", 
                            gu[num_questao] if num_questao < len(gu) else "?")
                
                celula = ft.Stack([
                    ft.Container(
                        content=ft.Column([
                            ft.Text(str(num_questao + 1), size=7, color=ft.Colors.GREY_400,
                                    text_align=ft.TextAlign.CENTER),
                            ft.Text(char, size=13, weight=ft.FontWeight.BOLD,
                                    color=text_color, text_align=ft.TextAlign.CENTER),
                        ], spacing=1, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                           alignment=ft.MainAxisAlignment.CENTER),
                        bgcolor=bgcolor,
                        width=CELL_W,
                        height=CELL_H,
                        border_radius=3,
                        border=border,
                    ),
                    ft.Container(
                        content=ft.Icon(ft.Icons.EDIT, size=9, color=ft.Colors.YELLOW_400),
                        right=2, top=2, on_click=cb, tooltip=f"Editar questão {num_questao + 1}",
                    ),
                ])
                linha_cells.append(celula)
            
            linha_completa = ft.Row(linha_cells, spacing=2, alignment=ft.MainAxisAlignment.CENTER)
            linhas.append(linha_completa)
        
        n_linhas = (total_questoes + 9) // 10
        altura = n_linhas * (CELL_H + 3) + 10
        return ft.Column(linhas, spacing=2, scroll=ft.ScrollMode.AUTO, height=min(altura, 300))

    def criar_tabela_gabarito(gabarito, total_questoes, questao_highlight=-1):
        if not gabarito:
            return ft.Text("Gabarito indisponível", size=10, color=ft.Colors.RED_400)

        gu = gabarito.upper()
        CELL_W, CELL_H = 38, 42

        linhas = []
        for linha_idx in range(0, total_questoes, 10):
            linha_cells = []
            for col in range(10):
                num_questao = linha_idx + col
                if num_questao >= total_questoes:
                    linha_cells.append(ft.Container(width=CELL_W, height=CELL_H))
                    continue
                
                char = gu[num_questao] if num_questao < len(gu) else "?"
                
                if num_questao == questao_highlight:
                    bgcolor = ft.Colors.AMBER_800
                    border = ft.Border.all(1.5, ft.Colors.YELLOW_400)
                else:
                    bgcolor = ft.Colors.BLUE_900
                    border = ft.Border.all(0.5, ft.Colors.GREY_700)
                
                celula = ft.GestureDetector(
                    content=ft.Container(
                        content=ft.Column([
                            ft.Text(str(num_questao + 1), size=7, color=ft.Colors.GREY_400,
                                    text_align=ft.TextAlign.CENTER),
                            ft.Text(char, size=13, weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.YELLOW_400, text_align=ft.TextAlign.CENTER),
                        ], spacing=1, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                           alignment=ft.MainAxisAlignment.CENTER),
                        bgcolor=bgcolor,
                        width=CELL_W,
                        height=CELL_H,
                        border_radius=3,
                        border=border,
                    ),
                    on_tap=lambda e, idx=num_questao: destacar_questao(idx),
                    tooltip=f"Destacar questão {num_questao + 1}",
                )
                linha_cells.append(celula)
            
            linha_completa = ft.Row(linha_cells, spacing=2, alignment=ft.MainAxisAlignment.CENTER)
            linhas.append(linha_completa)
        
        n_linhas = (total_questoes + 9) // 10
        altura = n_linhas * (CELL_H + 3) + 10
        return ft.Column(linhas, spacing=2, scroll=ft.ScrollMode.AUTO, height=min(altura, 300))

    # =========================================================
    # ATUALIZAR TABELAS
    # =========================================================
    def atualizar_tabelas():
        total_questoes = max(len(respostas_unificadas), len(gabarito_unificado)) \
            if (respostas_unificadas or gabarito_unificado) else 0

        if total_questoes == 0:
            tabelas_container.content = ft.Text("Nenhuma resposta encontrada", size=12, color=ft.Colors.GREY_400)
            return

        tab_resp = criar_tabela_respostas(respostas_unificadas, gabarito_unificado,
                                          total_questoes, questao_destaque)
        tab_gab = criar_tabela_gabarito(gabarito_unificado, total_questoes, questao_destaque)

        card_respostas = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.QUESTION_ANSWER, size=12, color=ft.Colors.BLUE_400),
                    ft.Text("RESPOSTAS", size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Text("✏️ Editar", size=8, color=ft.Colors.AMBER),
                ], spacing=4),
                ft.Divider(color=ft.Colors.GREY_800, height=1),
                tab_resp,
            ], spacing=4),
            padding=ft.Padding(8, 6, 8, 6),
            bgcolor="#1E1E2E",
            border_radius=8,
            expand=True,
        )

        card_gabarito = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.CHECK_CIRCLE, size=12, color=ft.Colors.GREEN_400),
                    ft.Text("GABARITO", size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Text("👆 Destacar", size=8, color=ft.Colors.GREEN_400),
                ], spacing=4),
                ft.Divider(color=ft.Colors.GREY_800, height=1),
                tab_gab,
            ], spacing=4),
            padding=ft.Padding(8, 6, 8, 6),
            bgcolor="#1E1E2E",
            border_radius=8,
            expand=True,
        )

        tabelas_container.content = ft.Row([card_respostas, card_gabarito], spacing=10, expand=True)
        page.update()

    # =========================================================
    # ATUALIZAR PAINEL DO CANDIDATO
    # =========================================================
    def atualizar_painel_candidato():
        if not candidato_atual:
            return
            
        sit = candidato_atual['situacao']
        sit_color = (ft.Colors.GREEN_400 if sit == "APROVADO"
                     else ft.Colors.ORANGE_400 if sit == "CLASSIFICADO"
                     else ft.Colors.RED_400)

        dados_card = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.PERSON, size=14, color=ft.Colors.BLUE_400),
                    ft.Text(candidato_atual['nome'], size=12, weight=ft.FontWeight.BOLD,
                            color=ft.Colors.WHITE, expand=True),
                ], spacing=5),
                ft.Divider(color=ft.Colors.GREY_800, height=1),
                ft.Row([
                    ft.Column([ft.Text("Inscrição:", size=8, color=ft.Colors.GREY_400), 
                              ft.Text(str(candidato_atual['id_insc']), size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=1),
                    ft.Column([ft.Text("Cartão:", size=8, color=ft.Colors.GREY_400), 
                              ft.Text(str(candidato_atual['cartao_insc']), size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=1),
                    ft.Column([ft.Text("CPF:", size=8, color=ft.Colors.GREY_400), 
                              ft.Text(candidato_atual['cpf'], size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=1),
                ], spacing=15, alignment=ft.MainAxisAlignment.START),
                ft.Row([
                    ft.Column([ft.Text("Nascimento:", size=8, color=ft.Colors.GREY_400), 
                              ft.Text(candidato_atual['data_nasc'].strftime('%d/%m/%Y') if candidato_atual['data_nasc'] else "N/A", 
                                     size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=1),
                    ft.Column([ft.Text("Cargo:", size=8, color=ft.Colors.GREY_400), 
                              ft.Text(candidato_atual['cargo'][:30] if candidato_atual['cargo'] else "N/A", 
                                     size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, expand=True)], spacing=1, expand=True),
                ], spacing=10, alignment=ft.MainAxisAlignment.START),
                ft.Row([
                    ft.Column([ft.Text("Posição:", size=8, color=ft.Colors.GREY_400), 
                              ft.Text(str(candidato_atual['posicao']), size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400)], spacing=1),
                    ft.Column([ft.Text("Situação:", size=8, color=ft.Colors.GREY_400), 
                              ft.Text(candidato_atual['situacao'], size=11, weight=ft.FontWeight.BOLD, color=sit_color)], spacing=1),
                    ft.Column([ft.Text("Nota:", size=8, color=ft.Colors.GREY_400), 
                              ft.Text(f"{candidato_atual['nota_total']:.1f}", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.YELLOW_400)], spacing=1),
                ], spacing=20, alignment=ft.MainAxisAlignment.START),
            ], spacing=6),
            padding=ft.Padding(10, 8, 10, 8),
            bgcolor="#1E1E2E",
            border_radius=8,
            expand=True,
        )

        # Card de matérias
        materias_lista = []
        nota_total = 0

        for pd in notas_candidato:
            if len(pd) < 8:
                continue
            nome_prova = pd[0]
            try:
                acertos = int(pd[2] or 0)
                nota = float(pd[3] or 0)
                erros = int(pd[4] or 0)
                total_questoes = int(pd[6] or 0)
                peso = float(pd[7] or 0)
            except (ValueError, TypeError):
                continue

            nota_total += nota
            pct = (acertos / total_questoes * 100) if total_questoes > 0 else 0
            progresso = acertos / total_questoes if total_questoes > 0 else 0

            if pct >= 70:
                bg, cor = "#1A2A1A", ft.Colors.GREEN_400
            elif pct >= 50:
                bg, cor = "#2A2A1A", ft.Colors.YELLOW_400
            else:
                bg, cor = "#2A1A1A", ft.Colors.RED_400

            materias_lista.append(
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Text(nome_prova[:20], size=10, color=ft.Colors.WHITE, expand=True),
                            ft.Text(f"P:{peso:.0f}", size=8, color=ft.Colors.BLUE_400),
                        ], spacing=4),
                        ft.Row([
                            ft.Text(f"Q:{total_questoes}", size=8, color=ft.Colors.GREY_400),
                            ft.Text(f"✓{acertos}", size=8, color=ft.Colors.GREEN_400),
                            ft.Text(f"✗{erros}", size=8, color=ft.Colors.RED_400),
                            ft.Container(expand=True),
                            ft.Text(f"{nota:.1f}", size=11, weight=ft.FontWeight.BOLD, color=cor),
                        ], spacing=5),
                        ft.ProgressBar(value=progresso, color=cor,
                                       bgcolor=ft.Colors.GREY_800, height=2, border_radius=2),
                    ], spacing=3),
                    padding=ft.Padding(6, 4, 6, 4),
                    bgcolor=bg, border_radius=5,
                    margin=ft.Margin(0, 0, 0, 3),
                )
            )

        scroll_h = min(len(materias_lista) * 52, 200)

        materias_card = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.SCHOOL, size=12, color=ft.Colors.BLUE_400),
                    ft.Text("DESEMPENHO POR MATÉRIA", size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text(f"TOTAL: {nota_total:.1f}", size=9,
                                        weight=ft.FontWeight.BOLD, color=ft.Colors.YELLOW_400),
                        bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.YELLOW_400),
                        border_radius=10, padding=ft.Padding(6, 2, 6, 2),
                    ),
                ], spacing=4),
                ft.Divider(color=ft.Colors.GREY_800, height=1),
                ft.Column(materias_lista, spacing=3,
                          scroll=ft.ScrollMode.AUTO, height=scroll_h),
            ], spacing=4),
            padding=ft.Padding(8, 6, 8, 6),
            bgcolor="#1E1E2E",
            border_radius=8,
            expand=True,
        )

        info_candidato_col.content = ft.Row(
            [dados_card, materias_card],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.START,
            expand=True,
        )
        
        page.update()

    # =========================================================
    # DESTACAR QUESTÃO
    # =========================================================
    def destacar_questao(questao_idx):
        nonlocal questao_destaque
        questao_destaque = questao_idx
        atualizar_tabelas()
        status_text.value = f"📌 Q{questao_idx+1}"
        status_text.color = ft.Colors.BLUE_400
        page.update()

    # =========================================================
    # POPUP DE EDIÇÃO (COM INSTRUÇÃO ABAIXO DOS BOTÕES)
    # =========================================================
    def abrir_edicao_questao(questao_idx, resposta_atual, gabarito_atual):
        num_questao = questao_idx + 1

        campo_resposta = ft.TextField(
            value=resposta_atual if resposta_atual != "?" else "",
            label=f"Questão {num_questao}",
            hint_text="A B C D E N * _",
            width=260,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
            text_style=ft.TextStyle(size=16, weight=ft.FontWeight.BOLD),
            text_align=ft.TextAlign.CENTER,
            max_length=1,
        )

        info_gabarito = ft.Container(
            content=ft.Row([
                ft.Icon(ft.Icons.CHECK_CIRCLE, size=16, color=ft.Colors.GREEN_400),
                ft.Text(f"Gabarito: {gabarito_atual}", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400),
            ], spacing=6),
            padding=ft.Padding(10, 6, 10, 6),
            bgcolor="#1A2A1A",
            border_radius=6,
        )

        def definir_resposta_rapida(valor):
            campo_resposta.value = valor
            campo_resposta.update()

        def _btn(label, color, v):
            return ft.Container(
                content=ft.Text(label, size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE,
                                text_align=ft.TextAlign.CENTER),
                bgcolor=color, width=38, height=38, border_radius=6, ink=True,
                on_click=lambda e, val=v: definir_resposta_rapida(val),
            )

        botoes = ft.Row([
            _btn("A", ft.Colors.BLUE_700, "A"),
            _btn("B", ft.Colors.BLUE_700, "B"),
            _btn("C", ft.Colors.BLUE_700, "C"),
            _btn("D", ft.Colors.BLUE_700, "D"),
            _btn("E", ft.Colors.BLUE_700, "E"),
            _btn("N", ft.Colors.ORANGE_700, "N"),
            _btn("*", ft.Colors.PURPLE_700, "*"),
            _btn("_", ft.Colors.GREY_700, "_"),
        ], spacing=5, alignment=ft.MainAxisAlignment.CENTER)

        def salvar_edicao(e):
            nova = campo_resposta.value
            if not nova:
                return
            nova = nova.upper()
            if nova not in ['A','B','C','D','E','N','*','_']:
                return
            nonlocal respostas_unificadas
            lst = list(respostas_unificadas) if respostas_unificadas else []
            while len(lst) <= questao_idx:
                lst.append("_")
            lst[questao_idx] = nova
            nova_string = "".join(lst)
            if campo_respostas_unificado:
                campo_respostas_unificado.value = nova_string
                page.update()
            fechar_popup_overlay()
            salvar_gabarito_unificado(None)

        nonlocal popup_overlay
        popup_overlay = ft.Container(
            width=page.window.width, height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.65, ft.Colors.BLACK),
        )
        dialog_card = ft.Container(
            width=380, bgcolor="#1E1E2E", border_radius=16, padding=18,
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.EDIT, size=20, color=ft.Colors.BLUE_400),
                    ft.Text(f"Editar Questão {num_questao}", size=15,
                            weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ], spacing=6, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Text("Atual:", size=11, color=ft.Colors.GREY_400),
                    ft.Text(resposta_atual if resposta_atual != "?" else "—",
                            size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.YELLOW_400),
                ], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                info_gabarito,
                ft.Text("Nova resposta:", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                botoes,
                campo_resposta,
                ft.Row([
                    ft.TextButton("CANCELAR", on_click=lambda e: fechar_popup_overlay()),
                    ft.FilledButton("SALVAR", on_click=salvar_edicao,
                                   bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, width=100),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=12),
                ft.Container(height=5),
                ft.Text(
                    "ℹ️ Clique em SALVAR e aguarde a conclusão do reprocessamento",
                    size=9,
                    color=ft.Colors.AMBER,
                    text_align=ft.TextAlign.CENTER,
                ),
            ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        popup_overlay.content = ft.Column([
            ft.Container(expand=True),
            ft.Row([dialog_card], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(expand=True),
        ], expand=True)
        page.overlay.append(popup_overlay)
        page.update()

    # =========================================================
    # AUXILIARES
    # =========================================================
    def formatar_cpf(e):
        texto = re.sub(r'\D', '', e.control.value)
        if len(texto) >= 11:
            texto = f"{texto[:3]}.{texto[3:6]}.{texto[6:9]}-{texto[9:11]}"
        e.control.value = texto[:14]
        e.control.update()

    campo_cpf.on_change = formatar_cpf

    def mostrar_mensagem(msg, tipo="erro"):
        status_text.value = msg
        status_text.color = ft.Colors.RED_400 if tipo == "erro" else ft.Colors.GREEN_400
        status_text.update()

    # =========================================================
    # MOSTRAR MODAL DE PROCESSAMENTO
    # =========================================================
    def mostrar_modal_processamento(mensagem="Processando..."):
        modal = ft.AlertDialog(
            title=ft.Text("AGUARDE", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
            content=ft.Container(
                content=ft.Column([
                    ft.Row([ft.ProgressRing(width=40, height=40)], alignment=ft.MainAxisAlignment.CENTER),
                    ft.Container(height=10),
                    ft.Text(mensagem, size=13, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                width=300,
                padding=20,
            ),
            actions_alignment=ft.MainAxisAlignment.CENTER,
        )
        page.dialog = modal
        modal.open = True
        page.update()
        return modal

    def fechar_modal(modal):
        modal.open = False
        page.dialog = None
        page.update()

    # =========================================================
    # BUSCAR CANDIDATO
    # =========================================================
    def buscar_candidato(e):
        nonlocal candidato_atual, notas_candidato, respostas_unificadas, gabarito_unificado
        nonlocal questao_destaque, campo_respostas_unificado

        inscricao = campo_inscricao.value.strip()
        cpf = campo_cpf.value.strip()

        if not inscricao and not cpf:
            mostrar_mensagem("Digite inscrição ou CPF!")
            return

        try:
            if inscricao:
                candidato = buscar_candidato_por_inscricao(conn, id_concurso, inscricao)
            else:
                candidato = buscar_candidato_por_cpf(conn, id_concurso, cpf)

            if not candidato:
                mostrar_mensagem("Candidato não encontrado!")
                return

            cursor = conn.cursor()
            cursor.execute("SELECT CARTAO_INSC FROM CANDIDATO_INSCRICAO WHERE ID_INSC = ?", (candidato[0],))
            resultado_cartao = cursor.fetchone()
            cartao_insc = resultado_cartao[0] if resultado_cartao else "N/A"

            candidato_atual = {
                'id_insc': candidato[0],
                'nome': candidato[1],
                'cpf': candidato[2],
                'data_nasc': candidato[3],
                'id_curso': candidato[4],
                'cargo': candidato[5],
                'nivel': candidato[6],
                'posicao': candidato[7] if candidato[7] else "N/A",
                'situacao': candidato[8] if candidato[8] else "Não classificado",
                'nota_total': candidato[9] if candidato[9] else 0,
                'cartao_insc': cartao_insc,
            }

            notas_candidato = buscar_notas_candidato(conn, candidato_atual['id_insc'])

            cursor.execute("SELECT RESPOSTAS FROM CANDIDATO_RESPOSTAS WHERE ID_INSC = ?", (candidato_atual['id_insc'],))
            r = cursor.fetchone()
            respostas_unificadas = r[0] if r and r[0] else ""

            cursor.execute("SELECT GABARITO FROM CONCURSO_GABARITO WHERE ID_GABARITO = ?", (candidato_atual['id_curso'],))
            g = cursor.fetchone()
            gabarito_unificado = g[0] if g and g[0] else ""

            campo_respostas_unificado = ft.TextField(
                value=respostas_unificadas,
                multiline=True,
                max_lines=2,
                width=500,
                bgcolor="#2A2A3E",
                color=ft.Colors.WHITE,
                border_color=ft.Colors.BLUE_400,
                text_style=ft.TextStyle(size=11, font_family="monospace"),
            )
            
            campo_respostas_container.content = ft.Container(
                content=campo_respostas_unificado,
                width=600,
                padding=ft.Padding(0, 5, 0, 5),
            )
            
            questao_destaque = -1

            atualizar_painel_candidato()
            atualizar_tabelas()

            info_candidato_col.visible = True
            tabelas_container.visible = True
            page.update()

        except Exception as ex:
            print(f"Erro: {ex}")
            mostrar_mensagem(f"Erro: {str(ex)[:40]}")

    # =========================================================
    # SALVAR GABARITO (COM MODAL E ATUALIZAÇÃO DIRETA)
    # =========================================================
    def salvar_gabarito_unificado(e):
        nonlocal notas_candidato, candidato_atual, respostas_unificadas, gabarito_unificado
        nonlocal questao_destaque

        if not campo_respostas_unificado:
            return

        novo_gabarito = campo_respostas_unificado.value.upper().strip()
        if not novo_gabarito:
            mensagem_confirmacao.value = "❌ Resposta inválida!"
            mensagem_confirmacao.color = ft.Colors.RED_400
            page.update()
            return

        # Mostrar modal de processamento
        modal = mostrar_modal_processamento("Processando alterações do candidato...\nIsso pode levar alguns segundos.")
        
        try:
            cursor = conn.cursor()
            
            # 1. ATUALIZAR RESPOSTAS
            cursor.execute("SELECT ID_RESPOSTA FROM CANDIDATO_RESPOSTAS WHERE ID_INSC = ?",
                           (candidato_atual['id_insc'],))
            existe_resposta = cursor.fetchone()

            if existe_resposta:
                cursor.execute("""
                    UPDATE CANDIDATO_RESPOSTAS
                    SET RESPOSTAS = ?, FALTOSOS = '1', STATUS = 'EDITADO'
                    WHERE ID_INSC = ?
                """, (novo_gabarito, candidato_atual['id_insc']))
            else:
                cursor.execute("SELECT COALESCE(MAX(ID_RESPOSTA), 0) + 1 FROM CANDIDATO_RESPOSTAS")
                nid = cursor.fetchone()[0]
                cursor.execute("""
                    INSERT INTO CANDIDATO_RESPOSTAS
                    (ID_RESPOSTA, ID_CONCURSO, ID_GABARITO, ID_CADERNO, ID_INSC, RESPOSTAS, STATUS, FALTOSOS)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (nid, id_concurso, candidato_atual['id_curso'], None,
                      candidato_atual['id_insc'], novo_gabarito, 'EDITADO', '1'))
            conn.commit()

            # 2. RECALCULAR NOTAS APENAS DO CANDIDATO ATUAL
            sucesso_calculo, msg_calculo, dados_calculo = recalcular_notas_candidato(
                conn, id_concurso, candidato_atual['id_insc']
            )
            
            if not sucesso_calculo:
                fechar_modal(modal)
                mensagem_confirmacao.value = f"❌ {msg_calculo[:50]}"
                mensagem_confirmacao.color = ft.Colors.RED_400
                page.update()
                return

            # 3. RECALCULAR CLASSIFICAÇÃO DE TODO O CARGO DO CANDIDATO
            sucesso_classificacao, msg_classificacao, total_processados = recalcular_classificacao_cargo(
                conn, id_concurso, candidato_atual['id_insc']
            )
            
            if not sucesso_classificacao:
                fechar_modal(modal)
                mensagem_confirmacao.value = f"❌ {msg_classificacao[:50]}"
                mensagem_confirmacao.color = ft.Colors.RED_400
                page.update()
                return

            # 4. BUSCAR NOVA POSIÇÃO DO CANDIDATO
            resultado = buscar_nova_posicao(conn, candidato_atual['id_insc'], id_concurso)
            if resultado:
                candidato_atual['posicao'] = resultado[0] if resultado[0] else "N/A"
                candidato_atual['situacao'] = resultado[1] if resultado[1] else "Não classificado"
                candidato_atual['nota_total'] = resultado[2] if resultado[2] else 0

            # 5. ATUALIZAR DADOS LOCAIS
            respostas_unificadas = novo_gabarito
            notas_candidato = buscar_notas_candidato(conn, candidato_atual['id_insc'])
            
            cursor.execute("SELECT GABARITO FROM CONCURSO_GABARITO WHERE ID_GABARITO = ?", 
                           (candidato_atual['id_curso'],))
            g = cursor.fetchone()
            if g and g[0]:
                gabarito_unificado = g[0]
            
            questao_destaque = -1

            # 6. ATUALIZAR INTERFACE
            if campo_respostas_unificado:
                campo_respostas_unificado.value = respostas_unificadas
            
            atualizar_painel_candidato()
            atualizar_tabelas()
            
            # Fechar modal e mostrar sucesso
            fechar_modal(modal)
            mensagem_confirmacao.value = f"✅ Atualizado! Pos: {candidato_atual['posicao']}º | Nota: {candidato_atual['nota_total']:.1f} | {total_processados} candidatos reclassificados"
            mensagem_confirmacao.color = ft.Colors.GREEN_400
            page.update()

        except Exception as ex:
            fechar_modal(modal)
            print(f"Erro: {ex}")
            mensagem_confirmacao.value = f"❌ Erro: {str(ex)[:50]}"
            mensagem_confirmacao.color = ft.Colors.RED_400
            page.update()

    # =========================================================
    # LIMPAR
    # =========================================================
    def limpar_busca(e):
        nonlocal campo_respostas_unificado
        campo_inscricao.value = ""
        campo_cpf.value = ""
        campo_respostas_unificado = None
        campo_respostas_container.content = ft.Container()
        info_candidato_col.visible = False
        tabelas_container.visible = False
        info_candidato_col.content = None
        tabelas_container.content = None
        page.update()

    # =========================================================
    # LAYOUT
    # =========================================================
    titulo_tela = ft.Text("CONFERÊNCIA DE GABARITO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)

    btn_buscar = ft.FilledButton(
        "BUSCAR", 
        icon=ft.Icons.SEARCH, 
        bgcolor=ft.Colors.BLUE_400,
        color=ft.Colors.WHITE, 
        on_click=buscar_candidato, 
        height=32
    )
    
    btn_limpar = ft.OutlinedButton(
        "LIMPAR", 
        icon=ft.Icons.CLEAR, 
        on_click=limpar_busca,
        style=ft.ButtonStyle(color=ft.Colors.GREY_400), 
        height=32
    )
    
    btn_salvar = ft.FilledButton(
        "SALVAR", 
        on_click=salvar_gabarito_unificado,
        bgcolor=ft.Colors.BLUE_400, 
        color=ft.Colors.WHITE,
        width=120,
        height=35,
    )

    busca_card = ft.Card(
        elevation=1,
        content=ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.SEARCH, size=14, color=ft.Colors.BLUE_400),
                    ft.Text("BUSCAR", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ], spacing=6, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([campo_inscricao, ft.Text("ou", size=11, color=ft.Colors.GREY_400), campo_cpf],
                       alignment=ft.MainAxisAlignment.CENTER, spacing=10, wrap=True),
                ft.Row([btn_buscar, btn_limpar], alignment=ft.MainAxisAlignment.CENTER, spacing=10),
                status_text,
            ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.Padding(15, 12, 15, 12),
            bgcolor="#1E1E2E",
            border_radius=8,
            width=600,
        ),
    )

    conteudo_principal = ft.Column(
        [
            ft.Container(height=10),
            ft.Row([ft.Icon(ft.Icons.VERIFIED, size=28, color=ft.Colors.GREEN_400), titulo_tela],
                   alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=5),
            ft.Text(f"Concurso: {titulo_concurso}", size=11, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=15),
            busca_card,
            ft.Container(height=5),
            campo_respostas_container,
            ft.Container(height=10),
            info_candidato_col,
            ft.Container(height=8),
            tabelas_container,
            ft.Container(height=10),
            ft.Row([btn_salvar], alignment=ft.MainAxisAlignment.END),
            ft.Container(height=5),
            mensagem_confirmacao,
            ft.Container(height=15),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    return ft.Container(
        content=conteudo_principal,
        expand=True,
        padding=15,
        bgcolor="#0A0E14",
    )