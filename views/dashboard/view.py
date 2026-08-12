# views/dashboard/view.py
import flet as ft
from datetime import datetime
import re

def dashboard_view(page: ft.Page, conn, set_content, titulo_concurso):
    """View completa do Dashboard com dados reais do banco"""
    
    print(f"=== DASHBOARD VIEW INICIADA ===")
    print(f"Título do concurso: {titulo_concurso}")
    
    id_concurso = titulo_concurso.split(' - ')[0] if ' - ' in titulo_concurso else titulo_concurso
    nome_concurso = titulo_concurso.split(' - ')[1] if ' - ' in titulo_concurso else titulo_concurso
    
    # =========================================================
    # FUNÇÕES DE CONSULTA AO BANCO
    # =========================================================
    
    def get_total_candidatos():
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM CANDIDATO_INSCRICAO WHERE ID_CONCURSO = ?", (id_concurso,))
        return cursor.fetchone()[0]
    
    def get_total_cargos():
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM CURSOS WHERE ID_CONCURSO = ?", (id_concurso,))
        return cursor.fetchone()[0]
    
    def get_candidatos_por_sexo():
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                SUM(CASE WHEN SEXO = 'M' THEN 1 ELSE 0 END) as MASCULINO,
                SUM(CASE WHEN SEXO = 'F' THEN 1 ELSE 0 END) as FEMININO
            FROM CANDIDATO_INSCRICAO 
            WHERE ID_CONCURSO = ?
        """, (id_concurso,))
        row = cursor.fetchone()
        return {'M': row[0] or 0, 'F': row[1] or 0}
    
    def get_inscritos_por_nivel():
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                c.NIVEL,
                COUNT(ci.ID_INSC) as TOTAL
            FROM CURSOS c
            LEFT JOIN CANDIDATO_INSCRICAO ci ON ci.ID_CURSO = c.ID_CURSO AND ci.ID_CONCURSO = c.ID_CONCURSO
            WHERE c.ID_CONCURSO = ?
            GROUP BY c.NIVEL
            ORDER BY TOTAL DESC
        """, (id_concurso,))
        resultados = cursor.fetchall()
        return [{'nivel': row[0] or 'NÃO INFORMADO', 'total': row[1]} for row in resultados]
    
    def get_top_cargos():
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                c.CURSO,
                COUNT(ci.ID_INSC) as TOTAL
            FROM CURSOS c
            LEFT JOIN CANDIDATO_INSCRICAO ci ON ci.ID_CURSO = c.ID_CURSO AND ci.ID_CONCURSO = c.ID_CONCURSO
            WHERE c.ID_CONCURSO = ?
            GROUP BY c.ID_CURSO, c.CURSO
            ORDER BY TOTAL DESC
            ROWS 5
        """, (id_concurso,))
        resultados = cursor.fetchall()
        return [{'curso': row[0], 'total': row[1]} for row in resultados]
    
    def get_distribuicao_cidade():
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT 
                    CIDADE,
                    COUNT(*) as TOTAL
                FROM CANDIDATO_INSCRICAO 
                WHERE ID_CONCURSO = ? 
                    AND CIDADE IS NOT NULL 
                    AND CIDADE != ''
                GROUP BY CIDADE
                ORDER BY TOTAL DESC
                ROWS 5
            """, (id_concurso,))
            resultados = cursor.fetchall()
            return [{'cidade': row[0] or 'Não informada', 'total': row[1]} for row in resultados]
        except Exception as e:
            print(f"Erro ao buscar distribuição por cidade: {e}")
            return []
    
    def get_distribuicao_estado():
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT 
                    UF,
                    COUNT(*) as TOTAL
                FROM CANDIDATO_INSCRICAO 
                WHERE ID_CONCURSO = ? 
                    AND UF IS NOT NULL 
                    AND UF != ''
                GROUP BY UF
                ORDER BY TOTAL DESC
                ROWS 5
            """, (id_concurso,))
            resultados = cursor.fetchall()
            return [{'uf': row[0] or 'Não informado', 'total': row[1]} for row in resultados]
        except Exception as e:
            print(f"Erro ao buscar distribuição por estado: {e}")
            return []
    
    def get_distribuicao_idade():
        """
        Calcula a distribuição etária dos candidatos baseado no DATANASC
        """
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT DATANASC
                FROM CANDIDATO_INSCRICAO 
                WHERE ID_CONCURSO = ? 
                    AND DATANASC IS NOT NULL 
            """, (id_concurso,))
            
            resultados = cursor.fetchall()
            
            if not resultados:
                return []
            
            hoje = datetime.now()
            idades = []
            
            for row in resultados:
                try:
                    data_nasc = str(row[0]).strip()
                    if not data_nasc:
                        continue
                    
                    data_parsed = None
                    
                    # Formato YYYY-MM-DD
                    if re.match(r'^\d{4}-\d{2}-\d{2}$', data_nasc):
                        try:
                            data_parsed = datetime.strptime(data_nasc, '%Y-%m-%d')
                        except:
                            pass
                    
                    # Formato DD/MM/YYYY
                    if not data_parsed and re.match(r'^\d{2}/\d{2}/\d{4}$', data_nasc):
                        try:
                            data_parsed = datetime.strptime(data_nasc, '%d/%m/%Y')
                        except:
                            pass
                    
                    # Formato YYYYMMDD
                    if not data_parsed and re.match(r'^\d{8}$', data_nasc):
                        try:
                            data_parsed = datetime.strptime(data_nasc, '%Y%m%d')
                        except:
                            pass
                    
                    if data_parsed:
                        idade = hoje.year - data_parsed.year - ((hoje.month, hoje.day) < (data_parsed.month, data_parsed.day))
                        if 0 <= idade < 120:
                            idades.append(idade)
                except:
                    continue
            
            if not idades:
                return []
            
            # Agrupar por faixa etária
            faixas = {
                'Menor de 18': 0,
                '18-25 anos': 0,
                '26-35 anos': 0,
                '36-45 anos': 0,
                '46-55 anos': 0,
                'Acima de 55': 0
            }
            
            for idade in idades:
                if idade < 18:
                    faixas['Menor de 18'] += 1
                elif idade <= 25:
                    faixas['18-25 anos'] += 1
                elif idade <= 35:
                    faixas['26-35 anos'] += 1
                elif idade <= 45:
                    faixas['36-45 anos'] += 1
                elif idade <= 55:
                    faixas['46-55 anos'] += 1
                else:
                    faixas['Acima de 55'] += 1
            
            return [{'faixa': k, 'total': v} for k, v in faixas.items() if v > 0]
            
        except Exception as e:
            print(f"Erro ao calcular distribuição etária: {e}")
            return []
    
    # =========================================================
    # CARREGAR DADOS
    # =========================================================
    
    try:
        total_candidatos = get_total_candidatos()
        total_cargos = get_total_cargos()
        candidatos_sexo = get_candidatos_por_sexo()
        inscritos_nivel = get_inscritos_por_nivel()
        top_cargos = get_top_cargos()
        dados_cidade = get_distribuicao_cidade()
        dados_estado = get_distribuicao_estado()
        dados_idade = get_distribuicao_idade()
        
        print(f"Candidatos: {total_candidatos}")
        print(f"Cargos: {total_cargos}")
        print(f"Sexo: {candidatos_sexo}")
        print(f"Nível: {len(inscritos_nivel)} níveis")
        print(f"Top Cargos: {len(top_cargos)} cargos")
        print(f"Cidades: {len(dados_cidade)} cidades")
        print(f"Estados: {len(dados_estado)} estados")
        print(f"Idade: {len(dados_idade)} faixas etárias")
        
    except Exception as e:
        print(f"Erro ao carregar dados: {e}")
        import traceback
        traceback.print_exc()
        total_candidatos = 0
        total_cargos = 0
        candidatos_sexo = {'M': 0, 'F': 0}
        inscritos_nivel = []
        top_cargos = []
        dados_cidade = []
        dados_estado = []
        dados_idade = []
    
    # =========================================================
    # FUNÇÕES DE CRIAÇÃO DE CARDS
    # =========================================================
    
    def create_stat_card(title, value, icon, color):
        return ft.Container(
            width=240,
            height=130,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=15,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(icon, size=28, color=color),
                        bgcolor=ft.Colors.with_opacity(0.1, color),
                        border_radius=10,
                        padding=8,
                    ),
                    ft.Text(title, size=13, color=ft.Colors.GREY_400, weight=ft.FontWeight.W_500),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Container(height=5),
                ft.Text(str(value), size=34, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
            ], spacing=5),
        )
    
    def create_gender_card(candidatos):
        total = candidatos.get('M', 0) + candidatos.get('F', 0)
        if total == 0:
            total = 1
        percent_m = (candidatos.get('M', 0) / total * 100)
        percent_f = (candidatos.get('F', 0) / total * 100)
        
        return ft.Container(
            width=400,
            bgcolor="#1E1E2E",
            border_radius=20,
            padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.PEOPLE_ALT, size=24, color=ft.Colors.WHITE),
                        bgcolor=ft.Colors.PURPLE_400,
                        border_radius=12,
                        padding=8,
                    ),
                    ft.Text("Distribuição por Gênero", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text(f"Total: {total}", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                        bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.BLUE_400),
                        border_radius=15,
                        padding=ft.Padding(12, 4, 12, 4),
                    ),
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Container(
                        expand=True,
                        bgcolor="#2A2A3E",
                        border_radius=15,
                        padding=15,
                        content=ft.Column([
                            ft.Text(str(candidatos.get('M', 0)), size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            ft.Text("Masculino", size=12, color=ft.Colors.BLUE_400),
                            ft.Text(f"{percent_m:.1f}%", size=14, color=ft.Colors.BLUE_400),
                            ft.ProgressBar(value=percent_m/100, color=ft.Colors.BLUE_400, bgcolor=ft.Colors.GREY_800, height=8),
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
                    ),
                    ft.Container(width=15),
                    ft.Container(
                        expand=True,
                        bgcolor="#2A2A3E",
                        border_radius=15,
                        padding=15,
                        content=ft.Column([
                            ft.Text(str(candidatos.get('F', 0)), size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            ft.Text("Feminino", size=12, color=ft.Colors.PINK_400),
                            ft.Text(f"{percent_f:.1f}%", size=14, color=ft.Colors.PINK_400),
                            ft.ProgressBar(value=percent_f/100, color=ft.Colors.PINK_400, bgcolor=ft.Colors.GREY_800, height=8),
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
                    ),
                ]),
            ], spacing=12),
        )
    
    def create_nivel_card(niveis):
        total = sum(n['total'] for n in niveis) if niveis else 1
        
        cores = {
            'FUNDAMENTAL': ft.Colors.RED_400,
            'MEDIO': ft.Colors.BLUE_400,
            'SUPERIOR': ft.Colors.GREEN_400,
            'SUPERIOR MAGISTERIO': ft.Colors.PURPLE_400,
            'TECNICO': ft.Colors.CYAN_400,
        }
        
        def get_cor(nivel):
            for key, color in cores.items():
                if key in nivel.upper():
                    return color
            return ft.Colors.GREY_400
        
        return ft.Container(
            width=280,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.SCHOOL, size=24, color=ft.Colors.GREEN_400),
                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.GREEN_400),
                        border_radius=10,
                        padding=8,
                    ),
                    ft.Text("Por Nível", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text(f"Total: {total}", size=10, color=ft.Colors.GREY_500),
                    ),
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Column([
                    ft.Container(
                        content=ft.Row([
                            ft.Container(width=10, height=10, bgcolor=get_cor(n['nivel']), border_radius=5),
                            ft.Text(n['nivel'], size=12, color=ft.Colors.GREY_300, expand=True),
                            ft.Text(str(n['total']), size=14, weight=ft.FontWeight.BOLD, color=get_cor(n['nivel'])),
                            ft.Text(f"({((n['total']/total)*100):.0f}%)", size=10, color=ft.Colors.GREY_500),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        padding=ft.Padding(0, 4, 0, 4),
                    ) for n in niveis[:6]
                ], spacing=5),
            ], spacing=10),
        )
    
    def create_idade_card(dados_idade):
        """
        Card de distribuição por faixa etária - SEM BARRAS (padrão Nível)
        """
        if not dados_idade:
            return ft.Container(
                width=280,
                bgcolor="#1E1E2E",
                border_radius=15,
                padding=20,
                content=ft.Column([
                    ft.Row([
                        ft.Container(
                            content=ft.Icon(ft.Icons.CAKE, size=24, color=ft.Colors.ORANGE_400),
                            bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ORANGE_400),
                            border_radius=10,
                            padding=8,
                        ),
                        ft.Text("Faixa Etária", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ]),
                    ft.Divider(color=ft.Colors.GREY_800),
                    ft.Text("Nenhum dado disponível", size=12, color=ft.Colors.GREY_400),
                ], spacing=10),
            )
        
        total = sum(d['total'] for d in dados_idade)
        cores = [
            ft.Colors.BLUE_400, ft.Colors.CYAN_400, ft.Colors.GREEN_400,
            ft.Colors.ORANGE_400, ft.Colors.RED_400, ft.Colors.PURPLE_400
        ]
        
        return ft.Container(
            width=280,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.CAKE, size=24, color=ft.Colors.ORANGE_400),
                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ORANGE_400),
                        border_radius=10,
                        padding=8,
                    ),
                    ft.Text("Faixa Etária", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text(f"Total: {total}", size=10, color=ft.Colors.GREY_500),
                    ),
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Column([
                    ft.Container(
                        content=ft.Row([
                            ft.Container(
                                width=10,
                                height=10,
                                bgcolor=cores[idx % len(cores)],
                                border_radius=5,
                            ),
                            ft.Text(faixa['faixa'], size=11, color=ft.Colors.GREY_300, expand=True),
                            ft.Text(str(faixa['total']), size=13, weight=ft.FontWeight.BOLD,
                                color=cores[idx % len(cores)]),
                            ft.Text(f"({(faixa['total'] / total * 100):.0f}%)", size=9, color=ft.Colors.GREY_500),
                        ], spacing=8),
                        padding=ft.Padding(0, 4, 0, 4),
                    ) for idx, faixa in enumerate(dados_idade)
                ], spacing=5),
            ], spacing=10),
        )
    
    def create_top_cargos_card(cargos):
        if not cargos:
            cargos = [{'curso': 'Nenhum cargo', 'total': 0}]
        
        max_total = max([c['total'] for c in cargos]) if cargos and max([c['total'] for c in cargos]) > 0 else 1
        
        return ft.Container(
            width=320,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.EMOJI_EVENTS, size=24, color=ft.Colors.YELLOW_400),
                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.YELLOW_400),
                        border_radius=10,
                        padding=8,
                    ),
                    ft.Text("Cargos", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text(f"Top {len(cargos)}", size=10, color=ft.Colors.GREY_500),
                    ),
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Column([
                    ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Container(
                                    width=30,
                                    content=ft.Text(f"{idx+1}º", size=12, weight=ft.FontWeight.BOLD, 
                                                   color=ft.Colors.YELLOW_400 if idx == 0 else ft.Colors.GREY_400),
                                ),
                                ft.Text(cargo['curso'][:30], size=12, color=ft.Colors.GREY_300, expand=True),
                                ft.Text(str(cargo['total']), size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                            ]),
                            ft.ProgressBar(
                                value=(cargo['total'] / max_total) if max_total > 0 else 0,
                                color=ft.Colors.BLUE_400,
                                bgcolor=ft.Colors.GREY_800,
                                height=4,
                            ),
                        ], spacing=5),
                        padding=ft.Padding(0, 6, 0, 6),
                    ) for idx, cargo in enumerate(cargos[:7])
                ], spacing=8),
            ], spacing=10),
        )
    
    def create_cidade_card(cidades):
        if not cidades:
            return ft.Container(
                width=320,
                bgcolor="#1E1E2E",
                border_radius=15,
                padding=20,
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.LOCATION_CITY, size=24, color=ft.Colors.TEAL_400),
                        ft.Text("Cidades", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ]),
                    ft.Divider(color=ft.Colors.GREY_800),
                    ft.Text("Nenhuma cidade", size=12, color=ft.Colors.GREY_400),
                ], spacing=10),
            )
        
        max_total = max([c['total'] for c in cidades]) if cidades else 1
        
        return ft.Container(
            width=320,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.LOCATION_CITY, size=24, color=ft.Colors.TEAL_400),
                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.TEAL_400),
                        border_radius=10,
                        padding=8,
                    ),
                    ft.Text("Cidades", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text("Top 5", size=10, color=ft.Colors.GREY_500),
                    ),
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Column([
                    ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Container(
                                    width=30,
                                    content=ft.Text(f"{idx+1}º", size=12, weight=ft.FontWeight.BOLD, 
                                                   color=ft.Colors.YELLOW_400 if idx == 0 else ft.Colors.GREY_400),
                                ),
                                ft.Text(cidade['cidade'][:25], size=12, color=ft.Colors.GREY_300, expand=True),
                                ft.Text(str(cidade['total']), size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_400),
                            ]),
                            ft.ProgressBar(
                                value=(cidade['total'] / max_total) if max_total > 0 else 0,
                                color=ft.Colors.TEAL_400,
                                bgcolor=ft.Colors.GREY_800,
                                height=4,
                            ),
                        ], spacing=5),
                        padding=ft.Padding(0, 6, 0, 6),
                    ) for idx, cidade in enumerate(cidades[:5])
                ], spacing=8),
            ], spacing=10),
        )
    
    def create_estado_card(estados):
        if not estados:
            return ft.Container(
                width=320,
                bgcolor="#1E1E2E",
                border_radius=15,
                padding=20,
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.MAP, size=24, color=ft.Colors.INDIGO_400),
                        ft.Text("Estados", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ]),
                    ft.Divider(color=ft.Colors.GREY_800),
                    ft.Text("Nenhum estado", size=12, color=ft.Colors.GREY_400),
                ], spacing=10),
            )
        
        max_total = max([e['total'] for e in estados]) if estados else 1
        cores = [ft.Colors.BLUE_400, ft.Colors.GREEN_400, ft.Colors.ORANGE_400,
                 ft.Colors.RED_400, ft.Colors.PURPLE_400]
        
        return ft.Container(
            width=320,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.MAP, size=24, color=ft.Colors.INDIGO_400),
                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.INDIGO_400),
                        border_radius=10,
                        padding=8,
                    ),
                    ft.Text("Estados", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text("Top 5", size=10, color=ft.Colors.GREY_500),
                    ),
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Column([
                    ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Container(
                                    width=30,
                                    content=ft.Text(f"{idx+1}º", size=12, weight=ft.FontWeight.BOLD, 
                                                   color=ft.Colors.YELLOW_400 if idx == 0 else ft.Colors.GREY_400),
                                ),
                                ft.Text(estado['uf'], size=13, weight=ft.FontWeight.BOLD, 
                                       color=cores[idx % len(cores)], width=50),
                                ft.Container(expand=True),
                                ft.Text(str(estado['total']), size=14, weight=ft.FontWeight.BOLD, 
                                       color=cores[idx % len(cores)]),
                            ]),
                            ft.ProgressBar(
                                value=(estado['total'] / max_total) if max_total > 0 else 0,
                                color=cores[idx % len(cores)],
                                bgcolor=ft.Colors.GREY_800,
                                height=4,
                            ),
                        ], spacing=5),
                        padding=ft.Padding(0, 6, 0, 6),
                    ) for idx, estado in enumerate(estados[:5])
                ], spacing=8),
            ], spacing=10),
        )
    
    def create_header_card():
        """Cria o cabeçalho do dashboard com ID, nome e tipo do concurso"""
        # Extrair ID, nome e tipo do concurso
        # Formato esperado: "190 - PREFEITURA MUNICIPAL DE SOBRADO (CONCURSO PÚBLICO)"
        
        id_concurso = "N/A"
        nome_concurso = titulo_concurso
        tipo_concurso = ""
        
        if ' - ' in titulo_concurso:
            partes = titulo_concurso.split(' - ')
            id_concurso = partes[0] if len(partes) >= 1 else "N/A"
            
            nome_completo = partes[1] if len(partes) >= 2 else titulo_concurso
            
            # Extrair tipo do concurso (se estiver entre parênteses no final)
            if '(' in nome_completo and ')' in nome_completo:
                inicio = nome_completo.rfind('(')
                fim = nome_completo.rfind(')')
                if inicio != -1 and fim != -1 and inicio < fim:
                    tipo_concurso = nome_completo[inicio:fim+1]
                    nome_concurso = nome_completo[:inicio].strip()
                else:
                    nome_concurso = nome_completo
            else:
                nome_concurso = nome_completo
        else:
            if '(' in titulo_concurso and ')' in titulo_concurso:
                inicio = titulo_concurso.rfind('(')
                fim = titulo_concurso.rfind(')')
                if inicio != -1 and fim != -1 and inicio < fim:
                    tipo_concurso = titulo_concurso[inicio:fim+1]
                    nome_concurso = titulo_concurso[:inicio].strip()
        
        return ft.Container(
            width=900,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.DASHBOARD, size=40, color=ft.Colors.BLUE_400),
                        bgcolor="#2A2A3E",
                        border_radius=15,
                        padding=12,
                    ),
                    ft.Column([
                        ft.Text("Dashboard", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        ft.Row([
                            ft.Container(
                                content=ft.Text(f"ID: {id_concurso}", size=13, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD),
                                bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.BLUE_400),
                                border_radius=10,
                                padding=ft.Padding(8, 4, 8, 4),
                            ),
                            ft.Text("|", size=14, color=ft.Colors.GREY_600),
                            ft.Text(nome_concurso, size=14, color=ft.Colors.GREY_300),
                            ft.Container(
                                content=ft.Text(tipo_concurso, size=11, color=ft.Colors.GREEN_400, weight=ft.FontWeight.BOLD),
                                bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.GREEN_400),
                                border_radius=10,
                                padding=ft.Padding(8, 4, 8, 4),
                            ) if tipo_concurso else ft.Container(),
                        ], spacing=8, wrap=True),
                    ], spacing=5, expand=True),
                    ft.Container(
                        content=ft.Row([
                            ft.Icon(ft.Icons.UPDATE, size=14, color=ft.Colors.GREY_500),
                            ft.Text("Atualizado", size=10, color=ft.Colors.GREY_500),
                        ], spacing=4),
                        bgcolor="#2A2A3E",
                        border_radius=10,
                        padding=ft.Padding(10, 6, 10, 6),
                    ),
                ]),
            ], spacing=10),
        )
    
    # =========================================================
    # CRIAR O CONTEÚDO
    # =========================================================
    
    header = create_header_card()
    
    # Linha 1: Cards principais
    stats_row = ft.Row(
        [
            create_stat_card("CANDIDATOS", total_candidatos, ft.Icons.PEOPLE, ft.Colors.BLUE_400),
            create_stat_card("CARGOS", total_cargos, ft.Icons.WORK, ft.Colors.GREEN_400),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=30,
        wrap=True,
    )
    
    # Linha 2: Gênero, Nível e Idade
    distribution_row = ft.Row(
        [
            create_gender_card(candidatos_sexo),
            create_nivel_card(inscritos_nivel) if inscritos_nivel else ft.Container(),
            create_idade_card(dados_idade) if dados_idade else ft.Container(),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=20,
        wrap=True,
    )
    
    # Linha 3: Cidades, Estados e Cargos
    bottom_row = ft.Row(
        [
            create_cidade_card(dados_cidade) if dados_cidade else ft.Container(),
            create_estado_card(dados_estado) if dados_estado else ft.Container(),
            create_top_cargos_card(top_cargos) if top_cargos else ft.Container(),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=20,
        wrap=True,
    )
    
    conteudo = ft.Container(
        content=ft.Column(
            [
                ft.Container(height=10),
                header,
                ft.Container(height=20),
                stats_row,
                ft.Container(height=20),
                distribution_row,
                ft.Container(height=20),
                bottom_row,
                ft.Container(height=30),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        ),
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )
    
    print("=== DASHBOARD CRIADO COM SUCESSO ===")
    
    # ATUALIZAR A PÁGINA COM O CONTEÚDO
    set_content(conteudo)
    page.update()
    
    return conteudo