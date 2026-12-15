import json
import os
import shutil
import math
import calendar
import random
import re
from datetime import datetime, date

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label as KivyLabel
from kivy.uix.button import Button as KivyButton
from kivy.uix.textinput import TextInput
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.resources import resource_find


# COMPONENTES COM QUEBRA AUTOMÁTICA DE TEXTO

class Label(KivyLabel):

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint_x", 1)
        super().__init__(**kwargs)
        self.bind(width=self.ajustar_texto)
        self.ajustar_texto()

    def ajustar_texto(self, *args):
        self.text_size = (max(dp(1), self.width - dp(12)), None)


class Button(KivyButton):

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint_x", 1)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        super().__init__(**kwargs)
        self.bind(width=self.ajustar_texto)
        self.ajustar_texto()

    def ajustar_texto(self, *args):
        self.text_size = (max(dp(1), self.width - dp(20)), None)


class PHMPP(App):

    def build(self):
        self.title = "PHMPP SYSTEM"
        self.versao = "8.1.1"

        self.dados = {
            "funcionarios": [],
            "historico": [],
            "anotacoes": [],
            "compromissos": [],
            "tema_claro": False,
            "interface": "padrao",
            "personalidade_ia": "Descontraída",
            "nome_ia": "PHMPP AI"
        }

        self.pasta_dados = self.user_data_dir
        os.makedirs(self.pasta_dados, exist_ok=True)
        self.arquivo = os.path.join(self.pasta_dados, "phmpp_dados.json")
        self.backup = os.path.join(self.pasta_dados, "phmpp_dados_backup.json")
        self.carregar_dados()

        self.tema_claro = self.dados["tema_claro"]
        self.interface = self.dados["interface"]
        self.anotacao_selecionada = None
        self.cor_anotacao = "preto"
        self.tamanho_anotacao = 18
        self.negrito_anotacao = False

        hoje = date.today()
        self.agenda_ano, self.agenda_mes, self.agenda_dia = (
            hoje.year, hoje.month, hoje.day
        )
        self.compromisso_selecionado = None
        self.fonte_normal = resource_find("data/fonts/Roboto-Regular.ttf") or "Roboto"
        self.fonte_negrito = resource_find("data/fonts/Roboto-Bold.ttf") or "Roboto-Bold"

        self.conversa_ia = []
        self.gerenciador = ScreenManager()
        self.criar_telas()
        return self.gerenciador

    # ARMAZENAMENTO

    def carregar_dados(self):
        for caminho in (self.arquivo, self.backup):
            try:
                with open(caminho, "r", encoding="utf-8") as f:
                    dados = json.load(f)
                if not isinstance(dados, dict):
                    continue

                interface = dados.get("interface", "padrao")
                if interface not in ("padrao", "minimalista", "neon"):
                    interface = "padrao"

                anotacoes = []
                for n in dados.get("anotacoes", []):
                    if not isinstance(n, dict):
                        continue
                    cor = n.get("cor", "branco")
                    if cor not in ("branco", "preto", "vermelho", "azul",
                                   "verde", "amarelo", "roxo"):
                        cor = "branco"
                    try:
                        tamanho = int(n.get("tamanho", 18))
                    except (ValueError, TypeError):
                        tamanho = 18
                    if tamanho not in (14, 18, 24):
                        tamanho = 18
                    anotacoes.append({
                        "titulo": str(n.get("titulo", "Sem título")),
                        "conteudo": str(n.get("conteudo", "")),
                        "cor": cor,
                        "tamanho": tamanho,
                        "negrito": bool(n.get("negrito", False))
                    })

                compromissos = []
                for e in dados.get("compromissos", []):
                    if not isinstance(e, dict):
                        continue
                    try:
                        datetime.strptime(str(e.get("data", "")), "%Y-%m-%d")
                        datetime.strptime(str(e.get("horario", "")), "%H:%M")
                    except ValueError:
                        continue
                    compromissos.append({
                        "titulo": str(e.get("titulo", "Sem título")),
                        "descricao": str(e.get("descricao", "")),
                        "data": str(e["data"]),
                        "horario": str(e["horario"])
                    })

                funcionarios = dados.get("funcionarios", [])
                historico = dados.get("historico", [])
                if not isinstance(funcionarios, list):
                    funcionarios = []
                if not isinstance(historico, list):
                    historico = []

                personalidade = dados.get("personalidade_ia", "Descontraída")
                if personalidade not in ("Profissional", "Descontraída",
                                          "Professora", "Objetiva"):
                    personalidade = "Descontraída"

                self.dados = {
                    "funcionarios": funcionarios,
                    "historico": historico,
                    "anotacoes": anotacoes,
                    "compromissos": compromissos,
                    "tema_claro": bool(dados.get("tema_claro", False)),
                    "interface": interface,
                    "personalidade_ia": personalidade,
                    "nome_ia": str(dados.get("nome_ia", "PHMPP AI"))[:30]
                }
                return
            except (OSError, json.JSONDecodeError, TypeError):
                continue

    def salvar_dados(self):
        temporario = self.arquivo + ".tmp"
        try:
            with open(temporario, "w", encoding="utf-8") as f:
                json.dump(self.dados, f, ensure_ascii=False, indent=4)
            if os.path.exists(self.arquivo):
                shutil.copy2(self.arquivo, self.backup)
            os.replace(temporario, self.arquivo)
        except OSError as erro:
            print("Erro ao salvar:", erro)
            try:
                if os.path.exists(temporario):
                    os.remove(temporario)
            except OSError:
                pass

    def registrar(self, mensagem):
        horario = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        self.dados["historico"].append(f"[{horario}] {mensagem}")
        self.salvar_dados()
        if hasattr(self, "texto_dashboard"):
            self.atualizar_dashboard()

    # INTERFACE

    def cores(self):
        if self.interface == "neon":
            return {
                "fundo": (.025, .035, .09, 1),
                "botao": (.10, .19, .34, 1),
                "texto": (.25, .95, 1, 1),
                "destaque": (.65, .35, 1, 1)
            }
        if self.interface == "minimalista":
            if self.tema_claro:
                return {
                    "fundo": (.94, .95, .97, 1),
                    "botao": (.78, .81, .86, 1),
                    "texto": (.08, .10, .14, 1),
                    "destaque": (.30, .35, .45, 1)
                }
            return {
                "fundo": (.12, .13, .16, 1),
                "botao": (.24, .25, .29, 1),
                "texto": (.94, .94, .96, 1),
                "destaque": (.55, .58, .65, 1)
            }
        if self.tema_claro:
            return {
                "fundo": (.88, .90, .94, 1),
                "botao": (.25, .40, .65, 1),
                "texto": (0, 0, 0, 1),
                "destaque": (.20, .35, .55, 1)
            }
        return {
            "fundo": (.055, .075, .13, 1),
            "botao": (.20, .35, .55, 1),
            "texto": (1, 1, 1, 1),
            "destaque": (.25, .50, .80, 1)
        }

    def cor_texto(self):
        return self.cores()["texto"]

    def criar_layout(self):
        layout = BoxLayout(
            orientation="vertical",
            padding=dp(18),
            spacing=dp(10)
        )
        with layout.canvas.before:
            Color(*self.cores()["fundo"])
            fundo = Rectangle(pos=layout.pos, size=layout.size)

        def atualizar(obj, valor):
            fundo.pos, fundo.size = obj.pos, obj.size

        layout.bind(pos=atualizar, size=atualizar)
        return layout

    def criar_botao(self, texto, acao):
        b = Button(
            text=texto,
            size_hint_y=None,
            height=dp(51),
            background_normal="",
            background_color=self.cores()["botao"],
            color=self.cor_texto(),
            font_size="13sp"
        )
        b.bind(on_press=acao)
        return b

    def adicionar_titulo(self, layout, texto):
        layout.add_widget(Label(
            text=texto,
            font_size="21sp",
            bold=True,
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(45)
        ))

    def adicionar_voltar(self, layout):
        layout.add_widget(self.criar_botao(
            "VOLTAR AO DASHBOARD",
            lambda b: self.abrir("dashboard")
        ))

    def criar_telas(self):
        self.gerenciador.clear_widgets()
        self.dashboard()
        self.tela_funcionarios()
        self.tela_calculadora()
        self.tela_historico()
        self.tela_notas()
        self.tela_agenda()
        self.tela_configuracoes()
        self.tela_dados()
        self.tela_informacoes()
        self.tela_ia()
        self.gerenciador.current = "dashboard"

    def abrir(self, nome):
        atualizadores = {
            "dashboard": self.atualizar_dashboard,
            "funcionarios": self.atualizar_funcionarios,
            "historico": self.atualizar_historico,
            "notas": self.atualizar_lista_notas,
            "agenda": self.atualizar_agenda,
            "informacoes": self.atualizar_informacoes
        }
        if nome in atualizadores:
            atualizadores[nome]()
        self.gerenciador.current = nome

    # DASHBOARD

    def dashboard(self):
        tela = Screen(name="dashboard")
        layout = self.criar_layout()

        cab = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(75)
        )
        cab.add_widget(Label(
            text="PHMPP SYSTEM",
            font_size="25sp",
            bold=True,
            color=self.cor_texto()
        ))
        cab.add_widget(Label(
            text="PAINEL DE CONTROLE | VERSÃO 8.1.1",
            font_size="11sp",
            color=self.cores()["destaque"]
        ))
        layout.add_widget(cab)

        scroll = ScrollView(do_scroll_x=False)
        conteudo = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
            padding=[0, dp(4), 0, dp(12)]
        )
        conteudo.bind(minimum_height=conteudo.setter("height"))
        conteudo.add_widget(self.secao("VISÃO GERAL"))

        self.texto_dashboard = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(48),
            halign="left"
        )
        conteudo.add_widget(self.texto_dashboard)

        grade = GridLayout(
            cols=2,
            spacing=dp(8),
            size_hint_y=None,
            height=dp(327)
        )
        cards = [
            ("FUNCIONÁRIOS", "funcionarios"),
            ("CÁLCULOS", "calculos"),
            ("ANOTAÇÕES", "notas"),
            ("ATIVIDADES", "historico"),
            ("COMPROMISSOS", "compromissos"),
            ("FERRAMENTAS", "ferramentas")
        ]
        self.valores_cards = {}

        for titulo, chave in cards:
            card = BoxLayout(
                orientation="vertical",
                padding=dp(10),
                spacing=dp(3)
            )
            with card.canvas.before:
                Color(*self.cores()["botao"])
                fundo = RoundedRectangle(
                    pos=card.pos,
                    size=card.size,
                    radius=[dp(10)]
                )
            card.bind(
                pos=lambda o, v, r=fundo: setattr(r, "pos", o.pos),
                size=lambda o, v, r=fundo: setattr(r, "size", o.size)
            )
            card.add_widget(Label(
                text=titulo,
                color=self.cor_texto(),
                font_size="11sp"
            ))
            valor = Label(
                text="0",
                color=self.cores()["destaque"],
                bold=True,
                font_size="24sp"
            )
            card.add_widget(valor)
            self.valores_cards[chave] = valor
            grade.add_widget(card)

        conteudo.add_widget(grade)
        conteudo.add_widget(self.secao("FERRAMENTAS"))

        atalhos = GridLayout(
            cols=2,
            spacing=dp(7),
            size_hint_y=None,
            height=dp(260)
        )
        for texto, destino in [
            ("FUNCIONÁRIOS", "funcionarios"),
            ("CALCULADORA", "calculadora"),
            ("BLOCO DE NOTAS", "notas"),
            ("HISTÓRICO", "historico"),
            ("AGENDA", "agenda"),
            ("PHMPP AI", "ia")
        ]:
            atalhos.add_widget(self.criar_botao(
                texto,
                lambda b, d=destino: self.abrir(d)
            ))
        conteudo.add_widget(atalhos)

        conteudo.add_widget(self.secao("SISTEMA"))
        sistema = GridLayout(
            cols=2,
            spacing=dp(7),
            size_hint_y=None,
            height=dp(158)
        )
        for texto, destino in [
            ("CONFIGURAÇÕES", "configuracoes"),
            ("IMPORTAR / EXPORTAR", "dados"),
            ("INFORMAÇÕES", "informacoes")
        ]:
            sistema.add_widget(self.criar_botao(
                texto,
                lambda b, d=destino: self.abrir(d)
            ))
        conteudo.add_widget(sistema)

        conteudo.add_widget(self.secao("ÚLTIMA ATIVIDADE"))
        self.texto_ultima_atividade = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(60),
            halign="left"
        )
        conteudo.add_widget(self.texto_ultima_atividade)

        scroll.add_widget(conteudo)
        layout.add_widget(scroll)
        tela.add_widget(layout)
        self.gerenciador.add_widget(tela)
        self.atualizar_dashboard()

    def secao(self, texto):
        return Label(
            text=texto,
            color=self.cores()["destaque"],
            bold=True,
            halign="left",
            size_hint_y=None,
            height=dp(34)
        )

    def atualizar_dashboard(self):
        if not hasattr(self, "valores_cards"):
            return
        h = self.dados["historico"]
        valores = {
            "funcionarios": len(self.dados["funcionarios"]),
            "calculos": sum("Cálculo:" in str(x) for x in h),
            "notas": len(self.dados["anotacoes"]),
            "historico": len(h),
            "compromissos": len(self.dados["compromissos"]),
            "ferramentas": 6
        }
        for chave, valor in valores.items():
            self.valores_cards[chave].text = str(valor)
        self.texto_dashboard.text = (
            "Bem-vindo! Aqui está o resumo do seu sistema."
        )
        self.texto_ultima_atividade.text = (
            str(h[-1]) if h else "Nenhuma atividade registrada."
        )

    # FUNCIONÁRIOS

    def tela_funcionarios(self):
        tela = Screen(name="funcionarios")
        l = self.criar_layout()
        self.adicionar_titulo(l, "FUNCIONÁRIOS")

        self.nome_funcionario = TextInput(
            hint_text="Nome do funcionário",
            multiline=False,
            size_hint_y=None,
            height=dp(47)
        )
        l.add_widget(self.nome_funcionario)
        l.add_widget(self.criar_botao(
            "CADASTRAR FUNCIONÁRIO",
            self.cadastrar_funcionario
        ))

        self.lista_funcionarios = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            halign="left",
            valign="top"
        )
        self.lista_funcionarios.bind(
            texture_size=lambda o, s: setattr(o, "height", s[1])
        )
        sv = ScrollView()
        sv.add_widget(self.lista_funcionarios)
        l.add_widget(sv)

        self.numero_exclusao = TextInput(
            hint_text="Número para excluir",
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=dp(47)
        )
        l.add_widget(self.numero_exclusao)
        l.add_widget(self.criar_botao(
            "EXCLUIR FUNCIONÁRIO",
            self.excluir_funcionario
        ))

        self.status_funcionarios = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(28)
        )
        l.add_widget(self.status_funcionarios)
        self.adicionar_voltar(l)
        tela.add_widget(l)
        self.gerenciador.add_widget(tela)
        self.atualizar_funcionarios()

    def cadastrar_funcionario(self, btn):
        nome = self.nome_funcionario.text.strip()
        if not nome:
            self.status_funcionarios.text = "Digite um nome primeiro!"
            return
        self.dados["funcionarios"].append(nome)
        self.nome_funcionario.text = ""
        self.registrar("Funcionário cadastrado: " + nome)
        self.status_funcionarios.text = "Funcionário cadastrado!"
        self.atualizar_funcionarios()

    def excluir_funcionario(self, btn):
        try:
            i = int(self.numero_exclusao.text) - 1
            nome = self.dados["funcionarios"].pop(i)
            self.numero_exclusao.text = ""
            self.registrar("Funcionário excluído: " + str(nome))
            self.atualizar_funcionarios()
            self.status_funcionarios.text = "Funcionário excluído!"
        except (ValueError, IndexError):
            self.status_funcionarios.text = "Número inválido!"

    def atualizar_funcionarios(self):
        nomes = self.dados["funcionarios"]
        self.lista_funcionarios.text = (
            "\n".join(f"{i+1}. {n}" for i, n in enumerate(nomes))
            if nomes else "Nenhum funcionário cadastrado."
        )

    # CALCULADORA

    def tela_calculadora(self):
        tela = Screen(name="calculadora")
        l = self.criar_layout()
        self.adicionar_titulo(l, "CALCULADORA CIENTÍFICA")

        self.numero1 = TextInput(
            hint_text="Primeiro número",
            multiline=False,
            input_filter="float",
            size_hint_y=None,
            height=dp(47)
        )
        self.numero2 = TextInput(
            hint_text="Segundo número",
            multiline=False,
            input_filter="float",
            size_hint_y=None,
            height=dp(47)
        )
        l.add_widget(self.numero1)
        l.add_widget(self.numero2)

        self.resultado = Label(
            text="Resultado: aguardando",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(55),
            font_size="17sp"
        )
        l.add_widget(self.resultado)

        sv = ScrollView()
        ops = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            size_hint_y=None
        )
        ops.bind(minimum_height=ops.setter("height"))

        for nome, op in [
            ("SOMAR (+)", "+"),
            ("SUBTRAIR (-)", "-"),
            ("MULTIPLICAR (×)", "*"),
            ("DIVIDIR (÷)", "/"),
            ("PORCENTAGEM (%)", "%"),
            ("POTÊNCIA", "potencia"),
            ("RAIZ QUADRADA", "raiz"),
            ("QUADRADO", "quadrado"),
            ("CUBO", "cubo"),
            ("FATORIAL", "fatorial"),
            ("INVERSO", "inverso"),
            ("VALOR ABSOLUTO", "absoluto")
        ]:
            ops.add_widget(self.criar_botao(
                nome,
                lambda b, x=op: self.calcular(x)
            ))

        sv.add_widget(ops)
        l.add_widget(sv)
        self.adicionar_voltar(l)
        tela.add_widget(l)
        self.gerenciador.add_widget(tela)

    def calcular(self, op):
        try:
            a = float(self.numero1.text.replace(",", "."))
            precisa_b = op in ("+", "-", "*", "/", "%", "potencia")
            b = float(self.numero2.text.replace(",", ".")) if precisa_b else None

            if op == "+":
                r, e = a+b, f"{a} + {b}"
            elif op == "-":
                r, e = a-b, f"{a} - {b}"
            elif op == "*":
                r, e = a*b, f"{a} × {b}"
            elif op == "/":
                if b == 0:
                    raise ZeroDivisionError
                r, e = a/b, f"{a} ÷ {b}"
            elif op == "%":
                r, e = a*b/100, f"{b}% de {a}"
            elif op == "potencia":
                r, e = a**b, f"{a} elevado a {b}"
            elif op == "raiz":
                r, e = math.sqrt(a), f"√{a}"
            elif op == "quadrado":
                r, e = a**2, f"{a}²"
            elif op == "cubo":
                r, e = a**3, f"{a}³"
            elif op == "fatorial":
                if a < 0 or not a.is_integer() or a > 170:
                    raise ValueError
                r, e = math.factorial(int(a)), f"{int(a)}!"
            elif op == "inverso":
                if a == 0:
                    raise ZeroDivisionError
                r, e = 1/a, f"1 / {a}"
            else:
                r, e = abs(a), f"|{a}|"

            if isinstance(r, complex) or not math.isfinite(float(r)):
                raise ValueError

            self.resultado.text = "Resultado:\n" + str(r)
            self.registrar(f"Cálculo: {e} = {r}")

        except ZeroDivisionError:
            self.resultado.text = "Não é possível dividir por zero!"
        except Exception:
            self.resultado.text = "Verifique os números e a operação!"

    # HISTÓRICO

    def tela_historico(self):
        tela = Screen(name="historico")
        l = self.criar_layout()
        self.adicionar_titulo(l, "HISTÓRICO")

        self.texto_historico = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            halign="left",
            valign="top"
        )
        self.texto_historico.bind(
            texture_size=lambda o, s: setattr(o, "height", s[1])
        )
        sv = ScrollView()
        sv.add_widget(self.texto_historico)
        l.add_widget(sv)

        l.add_widget(self.criar_botao(
            "ATUALIZAR HISTÓRICO",
            lambda b: self.atualizar_historico()
        ))
        l.add_widget(self.criar_botao(
            "EXPORTAR HISTÓRICO TXT",
            self.exportar_historico
        ))

        self.status_exportacao = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(45)
        )
        l.add_widget(self.status_exportacao)
        self.adicionar_voltar(l)
        tela.add_widget(l)
        self.gerenciador.add_widget(tela)

    def atualizar_historico(self):
        r = self.dados["historico"]
        self.texto_historico.text = (
            "\n\n".join(map(str, r))
            if r else "Nenhuma operação registrada."
        )

    def exportar_historico(self, btn):
        caminho = os.path.join(self.pasta_dados, "PHMPP_Historico.txt")
        try:
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(
                    "PHMPP SYSTEM - HISTÓRICO\nVersão: "
                    + self.versao + "\n\n"
                )
                f.write(
                    "\n\n".join(map(str, self.dados["historico"]))
                    or "Nenhum registro."
                )
            self.status_exportacao.text = "Arquivo exportado!\n" + caminho
        except OSError as e:
            self.status_exportacao.text = "Erro: " + str(e)

    # BLOCO DE NOTAS

    def obter_cor_nota(self, cor):
        cores = {
            "branco": (1, 1, 1, 1),
            "preto": (0, 0, 0, 1),
            "vermelho": (1, .2, .2, 1),
            "azul": (.2, .5, 1, 1),
            "verde": (.2, .8, .3, 1),
            "amarelo": (1, .85, .1, 1),
            "roxo": (.7, .4, 1, 1)
        }
        return cores.get(cor, (0, 0, 0, 1))

    def aplicar_formatacao(self):
        cor = self.obter_cor_nota(self.cor_anotacao)
        tamanho = self.tamanho_anotacao
        negrito = self.negrito_anotacao

        fonte = self.fonte_negrito if negrito else self.fonte_normal

        if hasattr(self, "titulo_nota"):
            self.titulo_nota.foreground_color = cor
            self.titulo_nota.font_size = dp(tamanho)
            self.titulo_nota.font_name = fonte

        if hasattr(self, "conteudo_nota"):
            self.conteudo_nota.foreground_color = cor
            self.conteudo_nota.font_size = dp(tamanho)
            self.conteudo_nota.font_name = fonte

    def tela_notas(self):
        tela = Screen(name="notas")
        l = self.criar_layout()
        self.adicionar_titulo(l, "BLOCO DE NOTAS")

        self.busca_nota = TextInput(
            hint_text="Pesquisar por título...",
            multiline=False,
            size_hint_y=None,
            height=dp(45)
        )
        self.busca_nota.bind(text=lambda o, v: self.atualizar_lista_notas())
        l.add_widget(self.busca_nota)

        self.lista_notas = GridLayout(
            cols=1,
            spacing=dp(5),
            size_hint_y=None
        )
        self.lista_notas.bind(
            minimum_height=self.lista_notas.setter("height")
        )

        scroll_lista = ScrollView(size_hint_y=.28)
        scroll_lista.add_widget(self.lista_notas)
        l.add_widget(scroll_lista)

        formulario = BoxLayout(
            orientation="vertical",
            spacing=dp(7),
            size_hint_y=None,
            padding=dp(3)
        )
        formulario.bind(
            minimum_height=formulario.setter("height")
        )

        formulario.add_widget(Label(
            text="EDITOR DE ANOTAÇÃO",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(30),
            bold=True
        ))

        self.titulo_nota = TextInput(
            hint_text="Título da anotação",
            multiline=False,
            size_hint_y=None,
            height=dp(45)
        )
        formulario.add_widget(self.titulo_nota)

        self.conteudo_nota = TextInput(
            hint_text="Escreva sua anotação...",
            multiline=True,
            size_hint_y=None,
            height=dp(180)
        )
        formulario.add_widget(self.conteudo_nota)

        botoes_formatacao = GridLayout(
            cols=2,
            spacing=dp(5),
            size_hint_y=None,
            height=dp(95)
        )

        botoes_formatacao.add_widget(self.criar_botao(
            "COR DO TEXTO",
            lambda b: self.selecionar_cor()
        ))
        botoes_formatacao.add_widget(self.criar_botao(
            "TAMANHO",
            lambda b: self.selecionar_tamanho()
        ))
        botoes_formatacao.add_widget(self.criar_botao(
            "NEGRITO: LIGAR/DESLIGAR",
            lambda b: self.alternar_negrito()
        ))
        botoes_formatacao.add_widget(self.criar_botao(
            "LIMPAR CAMPOS",
            lambda b: self.limpar_nota()
        ))

        formulario.add_widget(botoes_formatacao)

        formulario.add_widget(self.criar_botao(
            "NOVA ANOTAÇÃO",
            lambda b: self.nova_nota()
        ))
        formulario.add_widget(self.criar_botao(
            "SALVAR ANOTAÇÃO",
            lambda b: self.salvar_nota()
        ))
        formulario.add_widget(self.criar_botao(
            "EXCLUIR ANOTAÇÃO",
            lambda b: self.excluir_nota()
        ))

        scroll_formulario = ScrollView(
            do_scroll_x=False,
            size_hint_y=.65
        )
        scroll_formulario.add_widget(formulario)
        l.add_widget(scroll_formulario)

        self.status_nota = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(30)
        )
        l.add_widget(self.status_nota)

        self.adicionar_voltar(l)
        tela.add_widget(l)
        self.gerenciador.add_widget(tela)
        self.atualizar_lista_notas()

    def selecionar_cor(self):
        cores = [
            "preto", "branco", "vermelho",
            "azul", "verde", "amarelo", "roxo"
        ]

        conteudo = BoxLayout(
            orientation="vertical",
            spacing=dp(5),
            padding=dp(10)
        )

        popup = Popup(
            title="COR DO TEXTO",
            content=conteudo,
            size_hint=(.8, .8)
        )

        def escolher(cor):
            self.cor_anotacao = cor
            self.aplicar_formatacao()
            popup.dismiss()

        for cor in cores:
            botao = self.criar_botao(
                cor.upper(),
                lambda b, c=cor: escolher(c)
            )
            conteudo.add_widget(botao)

        popup.open()

    def selecionar_tamanho(self):
        conteudo = BoxLayout(
            orientation="vertical",
            spacing=dp(7),
            padding=dp(10)
        )

        popup = Popup(
            title="TAMANHO DO TEXTO",
            content=conteudo,
            size_hint=(.75, .55)
        )

        def escolher(tamanho):
            self.tamanho_anotacao = tamanho
            self.aplicar_formatacao()
            popup.dismiss()

        for tamanho in (14, 18, 24):
            conteudo.add_widget(self.criar_botao(
                f"{tamanho} SP",
                lambda b, t=tamanho: escolher(t)
            ))

        popup.open()

    def alternar_negrito(self):
        self.negrito_anotacao = not self.negrito_anotacao
        self.aplicar_formatacao()
        self.status_nota.text = (
            "Negrito ativado."
            if self.negrito_anotacao
            else "Negrito desativado."
        )

    def limpar_nota(self):
        self.anotacao_selecionada = None
        self.cor_anotacao = "preto"
        self.tamanho_anotacao = 18
        self.negrito_anotacao = False
        self.titulo_nota.text = ""
        self.conteudo_nota.text = ""
        self.aplicar_formatacao()
        self.status_nota.text = "Campos limpos."

    def nova_nota(self):
        self.limpar_nota()
        self.status_nota.text = "Nova anotação."

    def salvar_nota(self):
        titulo = self.titulo_nota.text.strip()
        conteudo = self.conteudo_nota.text.strip()

        if not titulo:
            self.status_nota.text = "Digite um título!"
            return

        nota = {
            "titulo": titulo,
            "conteudo": conteudo,
            "cor": self.cor_anotacao,
            "tamanho": self.tamanho_anotacao,
            "negrito": self.negrito_anotacao
        }

        if self.anotacao_selecionada is None:
            self.dados["anotacoes"].append(nota)
            mensagem = "Anotação criada: " + titulo
        else:
            self.dados["anotacoes"][self.anotacao_selecionada] = nota
            mensagem = "Anotação editada: " + titulo

        self.salvar_dados()
        self.registrar(mensagem)
        self.atualizar_lista_notas()
        self.status_nota.text = "Anotação salva!"

    def excluir_nota(self):
        if self.anotacao_selecionada is None:
            self.status_nota.text = "Selecione uma anotação."
            return

        try:
            nota = self.dados["anotacoes"].pop(
                self.anotacao_selecionada
            )
            self.registrar(
                "Anotação excluída: " + nota["titulo"]
            )
            self.limpar_nota()
            self.atualizar_lista_notas()
            self.status_nota.text = "Anotação excluída!"
        except (IndexError, TypeError):
            self.status_nota.text = "Não foi possível excluir."

    def selecionar_nota(self, indice):
        try:
            nota = self.dados["anotacoes"][indice]
            self.anotacao_selecionada = indice

            self.titulo_nota.text = nota["titulo"]
            self.conteudo_nota.text = nota["conteudo"]
            self.cor_anotacao = nota.get("cor", "preto")
            self.tamanho_anotacao = nota.get("tamanho", 18)
            self.negrito_anotacao = nota.get("negrito", False)

            self.aplicar_formatacao()
            self.status_nota.text = "Anotação carregada."
        except (IndexError, TypeError):
            self.status_nota.text = "Anotação não encontrada."

    def atualizar_lista_notas(self):
        if not hasattr(self, "lista_notas"):
            return

        self.lista_notas.clear_widgets()
        busca = self.busca_nota.text.lower().strip()

        for i, nota in enumerate(self.dados["anotacoes"]):
            if busca not in nota["titulo"].lower():
                continue

            self.lista_notas.add_widget(self.criar_botao(
                nota["titulo"],
                lambda b, indice=i: self.selecionar_nota(indice)
            ))

        if not self.lista_notas.children:
            self.lista_notas.add_widget(Label(
                text="Nenhuma anotação encontrada.",
                color=self.cor_texto(),
                size_hint_y=None,
                height=dp(35)
            ))

    # AGENDA

    def chave_data(self, ano, mes, dia):
        return f"{ano:04d}-{mes:02d}-{dia:02d}"

    def tela_agenda(self):
        tela = Screen(name="agenda")
        l = self.criar_layout()
        self.adicionar_titulo(l, "AGENDA")

        navegacao = BoxLayout(
            size_hint_y=None,
            height=dp(45),
            spacing=dp(5)
        )

        navegacao.add_widget(self.criar_botao(
            "<",
            lambda b: self.mudar_mes(-1)
        ))

        self.texto_mes = Label(
            text="",
            color=self.cor_texto(),
            bold=True
        )
        navegacao.add_widget(self.texto_mes)

        navegacao.add_widget(self.criar_botao(
            ">",
            lambda b: self.mudar_mes(1)
        ))

        l.add_widget(navegacao)

        self.calendario = GridLayout(
            cols=7,
            spacing=dp(3),
            size_hint_y=None,
            height=dp(255)
        )
        l.add_widget(self.calendario)

        self.texto_dia_agenda = Label(
            text="",
            color=self.cores()["destaque"],
            size_hint_y=None,
            height=dp(35),
            bold=True
        )
        l.add_widget(self.texto_dia_agenda)

        self.lista_eventos = GridLayout(
            cols=1,
            spacing=dp(4),
            size_hint_y=None
        )
        self.lista_eventos.bind(
            minimum_height=self.lista_eventos.setter("height")
        )

        scroll_eventos = ScrollView(size_hint_y=.25)
        scroll_eventos.add_widget(self.lista_eventos)
        l.add_widget(scroll_eventos)

        formulario = BoxLayout(
            orientation="vertical",
            spacing=dp(5),
            size_hint_y=None,
            height=dp(210)
        )

        self.titulo_compromisso = TextInput(
            hint_text="Título do compromisso",
            multiline=False,
            size_hint_y=None,
            height=dp(42)
        )
        self.descricao_compromisso = TextInput(
            hint_text="Descrição",
            multiline=False,
            size_hint_y=None,
            height=dp(42)
        )
        self.horario_compromisso = TextInput(
            hint_text="Horário (HH:MM)",
            multiline=False,
            size_hint_y=None,
            height=dp(42)
        )

        formulario.add_widget(self.titulo_compromisso)
        formulario.add_widget(self.descricao_compromisso)
        formulario.add_widget(self.horario_compromisso)

        botoes = GridLayout(
            cols=2,
            spacing=dp(5),
            size_hint_y=None,
            height=dp(48)
        )
        botoes.add_widget(self.criar_botao(
            "SALVAR",
            lambda b: self.salvar_compromisso()
        ))
        botoes.add_widget(self.criar_botao(
            "NOVO",
            lambda b: self.novo_compromisso()
        ))
        formulario.add_widget(botoes)

        l.add_widget(formulario)

        l.add_widget(self.criar_botao(
            "EXCLUIR COMPROMISSO",
            lambda b: self.excluir_compromisso()
        ))

        l.add_widget(self.criar_botao(
            "IR PARA HOJE",
            lambda b: self.ir_para_hoje()
        ))

        self.status_agenda = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(25)
        )
        l.add_widget(self.status_agenda)

        self.adicionar_voltar(l)
        tela.add_widget(l)
        self.gerenciador.add_widget(tela)
        self.atualizar_agenda()

    def mudar_mes(self, direcao):
        self.agenda_mes += direcao

        if self.agenda_mes > 12:
            self.agenda_mes = 1
            self.agenda_ano += 1
        elif self.agenda_mes < 1:
            self.agenda_mes = 12
            self.agenda_ano -= 1

        self.atualizar_agenda()

    def selecionar_dia_agenda(self, dia):
        self.agenda_dia = dia
        self.compromisso_selecionado = None
        self.limpar_campos_compromisso()
        self.atualizar_agenda()

    def atualizar_agenda(self):
        if not hasattr(self, "calendario"):
            return

        nomes_meses = [
            "JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL",
            "MAIO", "JUNHO", "JULHO", "AGOSTO",
            "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"
        ]

        self.texto_mes.text = (
            f"{nomes_meses[self.agenda_mes - 1]} "
            f"{self.agenda_ano}"
        )

        self.calendario.clear_widgets()

        for dia_semana in ("D", "S", "T", "Q", "Q", "S", "S"):
            self.calendario.add_widget(Label(
                text=dia_semana,
                color=self.cores()["destaque"],
                bold=True
            ))

        primeiro_dia, quantidade = calendar.monthrange(
            self.agenda_ano,
            self.agenda_mes
        )

        deslocamento = (primeiro_dia + 1) % 7

        for _ in range(deslocamento):
            self.calendario.add_widget(Label(text=""))

        for dia in range(1, quantidade + 1):
            botao = self.criar_botao(
                str(dia),
                lambda b, d=dia: self.selecionar_dia_agenda(d)
            )
            botao.height = dp(31)

            if dia == self.agenda_dia:
                botao.background_color = self.cores()["destaque"]

            self.calendario.add_widget(botao)

        self.atualizar_eventos_dia()

    def atualizar_eventos_dia(self):
        if not hasattr(self, "lista_eventos"):
            return

        data = self.chave_data(
            self.agenda_ano,
            self.agenda_mes,
            self.agenda_dia
        )

        self.texto_dia_agenda.text = (
            f"COMPROMISSOS — {self.agenda_dia:02d}/"
            f"{self.agenda_mes:02d}/{self.agenda_ano}"
        )

        self.lista_eventos.clear_widgets()

        encontrados = [
            (i, evento)
            for i, evento in enumerate(self.dados["compromissos"])
            if evento["data"] == data
        ]

        if not encontrados:
            self.lista_eventos.add_widget(Label(
                text="Nenhum compromisso neste dia.",
                color=self.cor_texto(),
                size_hint_y=None,
                height=dp(35)
            ))
            return

        for indice, evento in encontrados:
            texto = (
                evento["horario"] + " — " + evento["titulo"]
            )
            self.lista_eventos.add_widget(self.criar_botao(
                texto,
                lambda b, i=indice: self.selecionar_compromisso(i)
            ))

    def limpar_campos_compromisso(self):
        if hasattr(self, "titulo_compromisso"):
            self.titulo_compromisso.text = ""
            self.descricao_compromisso.text = ""
            self.horario_compromisso.text = ""

    def novo_compromisso(self):
        self.compromisso_selecionado = None
        self.limpar_campos_compromisso()
        self.status_agenda.text = "Novo compromisso."

    def selecionar_compromisso(self, indice):
        try:
            evento = self.dados["compromissos"][indice]
            self.compromisso_selecionado = indice
            self.titulo_compromisso.text = evento["titulo"]
            self.descricao_compromisso.text = evento["descricao"]
            self.horario_compromisso.text = evento["horario"]
            self.status_agenda.text = "Compromisso selecionado."
        except (IndexError, TypeError):
            self.status_agenda.text = "Compromisso não encontrado."

    def salvar_compromisso(self):
        titulo = self.titulo_compromisso.text.strip()
        descricao = self.descricao_compromisso.text.strip()
        horario = self.horario_compromisso.text.strip()

        if not titulo:
            self.status_agenda.text = "Digite um título!"
            return

        try:
            datetime.strptime(horario, "%H:%M")
        except ValueError:
            self.status_agenda.text = "Horário inválido! Use HH:MM."
            return

        data = self.chave_data(
            self.agenda_ano,
            self.agenda_mes,
            self.agenda_dia
        )

        evento = {
            "titulo": titulo,
            "descricao": descricao,
            "data": data,
            "horario": horario
        }

        if self.compromisso_selecionado is None:
            self.dados["compromissos"].append(evento)
            mensagem = "Compromisso criado: " + titulo
        else:
            self.dados["compromissos"][
                self.compromisso_selecionado
            ] = evento
            mensagem = "Compromisso editado: " + titulo

        self.salvar_dados()
        self.registrar(mensagem)
        self.compromisso_selecionado = None
        self.limpar_campos_compromisso()
        self.atualizar_agenda()
        self.status_agenda.text = "Compromisso salvo!"

    def excluir_compromisso(self):
        if self.compromisso_selecionado is None:
            self.status_agenda.text = "Selecione um compromisso."
            return

        try:
            evento = self.dados["compromissos"].pop(
                self.compromisso_selecionado
            )
            self.registrar(
                "Compromisso excluído: " + evento["titulo"]
            )
            self.compromisso_selecionado = None
            self.limpar_campos_compromisso()
            self.atualizar_agenda()
            self.status_agenda.text = "Compromisso excluído!"
        except (IndexError, TypeError):
            self.status_agenda.text = "Erro ao excluir compromisso."

    def ir_para_hoje(self):
        hoje = date.today()
        self.agenda_ano = hoje.year
        self.agenda_mes = hoje.month
        self.agenda_dia = hoje.day
        self.compromisso_selecionado = None
        self.limpar_campos_compromisso()
        self.atualizar_agenda()

    # PHMPP AI

    def tela_ia(self):
        tela = Screen(name="ia")
        l = self.criar_layout()
        self.adicionar_titulo(l, self.dados["nome_ia"])

        botoes_rapidos = GridLayout(
            cols=2,
            spacing=dp(5),
            size_hint_y=None,
            height=dp(95)
        )

        botoes_rapidos.add_widget(self.criar_botao(
            "AJUDA",
            lambda b: self.enviar_pergunta_rapida("Como usar o sistema?")
        ))
        botoes_rapidos.add_widget(self.criar_botao(
            "SUGESTÃO",
            lambda b: self.sugerir_atividade()
        ))
        botoes_rapidos.add_widget(self.criar_botao(
            "PERSONALIDADE",
            lambda b: self.abrir_personalidades()
        ))
        botoes_rapidos.add_widget(self.criar_botao(
            "RENOMEAR IA",
            lambda b: self.abrir_renomear_ia()
        ))

        l.add_widget(botoes_rapidos)

        scroll = ScrollView(
            do_scroll_x=False,
            size_hint_y=.65
        )

        self.area_conversa = BoxLayout(
            orientation="vertical",
            spacing=dp(7),
            size_hint_y=None,
            padding=dp(5)
        )
        self.area_conversa.bind(
            minimum_height=self.area_conversa.setter("height")
        )

        scroll.add_widget(self.area_conversa)
        l.add_widget(scroll)

        entrada = BoxLayout(
            size_hint_y=None,
            height=dp(50),
            spacing=dp(5)
        )

        self.entrada_ia = TextInput(
            hint_text="Digite sua mensagem...",
            multiline=False
        )
        self.entrada_ia.bind(
            on_text_validate=lambda o: self.enviar_mensagem()
        )

        entrada.add_widget(self.entrada_ia)
        entrada.add_widget(self.criar_botao(
            "ENVIAR",
            lambda b: self.enviar_mensagem()
        ))

        l.add_widget(entrada)
        self.adicionar_voltar(l)

        tela.add_widget(l)
        self.gerenciador.add_widget(tela)

    def mensagem_ia(self, texto, usuario=False):
        if not hasattr(self, "area_conversa"):
            return

        cor_fundo = (
            self.cores()["destaque"]
            if usuario else self.cores()["botao"]
        )

        caixa = BoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            height=dp(60),
            padding=dp(9),
            spacing=dp(3)
        )

        rotulo = Label(
            text="VOCÊ" if usuario else self.dados["nome_ia"],
            color=self.cor_texto(),
            bold=True,
            size_hint=(1, None),
            height=dp(20),
            halign="left",
            valign="middle"
        )

        corpo = Label(
            text=str(texto),
            color=self.cor_texto(),
            size_hint=(1, None),
            halign="left",
            valign="top"
        )

        caixa.add_widget(rotulo)
        caixa.add_widget(corpo)

        def atualizar_largura(*args):
            largura = max(dp(1), caixa.width - dp(18))
            corpo.text_size = (largura, None)

        def atualizar_altura(*args):
            corpo.height = corpo.texture_size[1] + dp(6)
            caixa.height = corpo.height + dp(41)

        caixa.bind(width=atualizar_largura)
        corpo.bind(texture_size=atualizar_altura)

        with caixa.canvas.before:
            Color(*cor_fundo)
            fundo = RoundedRectangle(
                pos=caixa.pos,
                size=caixa.size,
                radius=[dp(9)]
            )

        caixa.bind(
            pos=lambda o, v: setattr(fundo, "pos", o.pos),
            size=lambda o, v: setattr(fundo, "size", o.size)
        )

        self.area_conversa.add_widget(caixa)
        self.conversa_ia.append((usuario, texto))

    def enviar_pergunta_rapida(self, pergunta):
        self.entrada_ia.text = pergunta
        self.enviar_mensagem()

    def enviar_mensagem(self):
        pergunta = self.entrada_ia.text.strip()

        if not pergunta:
            return

        self.entrada_ia.text = ""
        self.mensagem_ia(pergunta, usuario=True)

        resposta = self.responder_ia(pergunta)
        self.mensagem_ia(resposta)

    def variar(self, opcoes):
        return random.choice(opcoes)

    def responder_ia(self, pergunta):
        texto = pergunta.lower().strip()
        personalidade = self.dados["personalidade_ia"]

        saudacoes = [
            "Olá! Como posso ajudar?",
            "Oi! Estou pronta para ajudar.",
            "Olá! O que vamos fazer hoje?"
        ]

        despedidas = [
            "Até mais! Estarei por aqui quando precisar.",
            "Até a próxima!",
            "Tchau! Bom trabalho!"
        ]

        if any(x in texto for x in (
            "oi", "olá", "ola", "bom dia",
            "boa tarde", "boa noite"
        )):
            return self.variar(saudacoes)

        if any(x in texto for x in (
            "tchau", "até mais", "ate mais",
            "adeus", "falou"
        )):
            return self.variar(despedidas)

        if any(x in texto for x in (
            "quem é você", "quem e voce",
            "seu nome", "quem você é"
        )):
            return (
                f"Eu sou a {self.dados['nome_ia']}, "
                "a assistente local do PHMPP SYSTEM!"
            )

        if any(x in texto for x in (
            "ajuda", "como funciona", "como usar",
            "o que você faz", "o que voce faz"
        )):
            return (
                "Posso ajudar você a utilizar as ferramentas "
                "do PHMPP SYSTEM. Temos funcionários, calculadora, "
                "histórico, bloco de notas, agenda e configurações. "
                "Também posso dar sugestões de organização."
            )

        if any(x in texto for x in (
            "funcionário", "funcionario", "funcionários",
            "funcionarios", "equipe"
        )):
            return (
                "Na área FUNCIONÁRIOS você pode cadastrar nomes, "
                "consultar a lista e excluir registros."
            )

        if any(x in texto for x in (
            "calculadora", "calcular", "conta", "cálculo",
            "calculo"
        )):
            return (
                "A calculadora possui operações básicas e científicas: "
                "soma, subtração, multiplicação, divisão, porcentagem, "
                "potência, raiz quadrada, quadrado, cubo, fatorial, "
                "inverso e valor absoluto."
            )

        if any(x in texto for x in (
            "nota", "anotação", "anotacao",
            "bloco de notas"
        )):
            return (
                "No BLOCO DE NOTAS você pode criar, editar, excluir "
                "e pesquisar anotações. Também pode alterar cor, "
                "tamanho e negrito do texto."
            )

        if any(x in texto for x in (
            "agenda", "compromisso", "compromissos",
            "calendário", "calendario"
        )):
            return (
                "A AGENDA permite navegar pelos meses, selecionar "
                "dias e cadastrar compromissos com horário e descrição. "
                "Você também pode editar e excluir eventos."
            )

        if any(x in texto for x in (
            "histórico", "historico", "registro"
        )):
            return (
                "O HISTÓRICO registra as atividades realizadas no "
                "sistema. Você também pode exportá-lo em TXT."
            )

        if any(x in texto for x in (
            "tema", "claro", "escuro", "neon",
            "minimalista", "interface"
        )):
            return (
                "Nas CONFIGURAÇÕES você pode alterar o tema entre "
                "claro e escuro e escolher entre as interfaces "
                "Padrão, Minimalista e Neon."
            )

        if any(x in texto for x in (
            "backup", "exportar", "importar",
            "dados", "salvar"
        )):
            return (
                "Na área IMPORTAR / EXPORTAR você pode salvar "
                "os dados do sistema em JSON e importar um arquivo "
                "compatível."
            )

        if any(x in texto for x in (
            "obrigado", "obrigada", "valeu"
        )):
            return self.variar([
                "Por nada! Estou aqui para ajudar.",
                "Disponha!",
                "É um prazer ajudar!"
            ])

        if any(x in texto for x in (
            "quem criou", "criador", "desenvolvedor"
        )):
            return (
                "Este sistema foi desenvolvido pela PHMPP. "
                "Uma produção independente!"
            )

        if any(x in texto for x in (
            "versão", "versao", "qual versão", "qual versao"
        )):
            return (
                f"Estamos na versão {self.versao} "
                "do PHMPP SYSTEM!"
            )

        if personalidade == "Professora":
            return (
                "Vamos por partes! Não encontrei uma resposta "
                "específica para isso na minha base local. "
                "Tente perguntar sobre uma das ferramentas "
                "do PHMPP SYSTEM."
            )

        if personalidade == "Profissional":
            return (
                "Não encontrei uma resposta correspondente "
                "na minha base local. Posso auxiliar com as "
                "funcionalidades disponíveis no PHMPP SYSTEM."
            )

        if personalidade == "Objetiva":
            return (
                "Não sei responder isso ainda. "
                "Posso ajudar com as ferramentas do sistema."
            )

        return self.variar([
            "Hmm... ainda não sei responder isso. "
            "Minha base de conhecimento é focada no PHMPP SYSTEM.",

            "Essa ainda não está no meu repertório! "
            "Mas posso ajudar com as ferramentas do sistema.",

            "Não encontrei uma resposta para isso. "
            "Que tal perguntar sobre a agenda, calculadora ou notas?"
        ])

    def sugerir_atividade(self):
        sugestoes = [
            "Que tal organizar seus compromissos da semana na agenda?",
            "Você pode revisar suas anotações e atualizar as antigas.",
            "Que tal conferir o histórico das atividades recentes?",
            "Uma boa ideia é cadastrar os funcionários que faltam.",
            "Você pode exportar seus dados para manter um backup atualizado."
        ]
        self.mensagem_ia(self.variar(sugestoes))

    def abrir_personalidades(self):
        conteudo = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            padding=dp(10)
        )

        popup = Popup(
            title="PERSONALIDADE DA IA",
            content=conteudo,
            size_hint=(.85, .75)
        )

        def escolher(personalidade):
            self.definir_personalidade(personalidade)
            popup.dismiss()

        for personalidade in (
            "Profissional",
            "Descontraída",
            "Professora",
            "Objetiva"
        ):
            conteudo.add_widget(self.criar_botao(
                personalidade,
                lambda b, p=personalidade: escolher(p)
            ))

        popup.open()

    def definir_personalidade(self, personalidade):
        self.dados["personalidade_ia"] = personalidade
        self.salvar_dados()
        self.mensagem_ia(
            "Minha personalidade agora é: " + personalidade
        )

    def abrir_renomear_ia(self):
        conteudo = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=dp(10)
        )

        campo = TextInput(
            text=self.dados["nome_ia"],
            multiline=False,
            size_hint_y=None,
            height=dp(45)
        )
        conteudo.add_widget(campo)

        popup = Popup(
            title="RENOMEAR ASSISTENTE",
            content=conteudo,
            size_hint=(.85, .4)
        )

        def salvar_nome(btn):
            nome = campo.text.strip()
            if not nome:
                return

            self.dados["nome_ia"] = nome[:30]
            self.salvar_dados()
            popup.dismiss()
            self.criar_telas()
            self.abrir("ia")

        conteudo.add_widget(self.criar_botao(
            "SALVAR NOME",
            salvar_nome
        ))

        popup.open()

    # CONFIGURAÇÕES

    def tela_configuracoes(self):
        tela = Screen(name="configuracoes")
        l = self.criar_layout()
        self.adicionar_titulo(l, "CONFIGURAÇÕES")

        self.label_tema = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(35)
        )
        l.add_widget(self.label_tema)

        l.add_widget(self.criar_botao(
            "ALTERAR TEMA",
            self.alternar_tema
        ))

        self.label_interface = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(35)
        )
        l.add_widget(self.label_interface)

        l.add_widget(self.criar_botao(
            "ALTERAR INTERFACE",
            self.mudar_interface
        ))

        l.add_widget(self.criar_botao(
            "IMPORTAR / EXPORTAR DADOS",
            lambda b: self.abrir("dados")
        ))

        l.add_widget(self.criar_botao(
            "INFORMAÇÕES DO SISTEMA",
            lambda b: self.abrir("informacoes")
        ))

        self.adicionar_voltar(l)
        tela.add_widget(l)
        self.gerenciador.add_widget(tela)

        self.texto_tema()
        self.texto_interface()

    def texto_tema(self):
        if hasattr(self, "label_tema"):
            tema = "CLARO" if self.tema_claro else "ESCURO"
            self.label_tema.text = "TEMA ATUAL: " + tema

    def texto_interface(self):
        if hasattr(self, "label_interface"):
            nomes = {
                "padrao": "PADRÃO PHMPP",
                "minimalista": "MINIMALISTA",
                "neon": "NEON"
            }
            self.label_interface.text = (
                "INTERFACE: " + nomes.get(self.interface, "PADRÃO")
            )

    def alternar_tema(self, btn):
        self.tema_claro = not self.tema_claro
        self.dados["tema_claro"] = self.tema_claro
        self.salvar_dados()
        self.criar_telas()
        self.abrir("configuracoes")

    def mudar_interface(self, btn):
        opcoes = ["padrao", "minimalista", "neon"]
        indice = opcoes.index(self.interface)
        self.interface = opcoes[(indice + 1) % len(opcoes)]
        self.dados["interface"] = self.interface
        self.salvar_dados()
        self.criar_telas()
        self.abrir("configuracoes")

    # IMPORTAÇÃO E EXPORTAÇÃO

    def tela_dados(self):
        tela = Screen(name="dados")
        l = self.criar_layout()
        self.adicionar_titulo(l, "GERENCIAMENTO DE DADOS")

        l.add_widget(Label(
            text="Exporte seus dados ou importe um arquivo JSON.",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(55)
        ))

        l.add_widget(self.criar_botao(
            "EXPORTAR DADOS JSON",
            self.exportar_dados
        ))

        l.add_widget(self.criar_botao(
            "IMPORTAR DADOS JSON",
            self.abrir_seletor_importacao
        ))

        self.status_dados = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            height=dp(75)
        )
        l.add_widget(self.status_dados)

        self.adicionar_voltar(l)
        tela.add_widget(l)
        self.gerenciador.add_widget(tela)

    def exportar_dados(self, btn):
        caminho = os.path.join(
            self.pasta_dados,
            "PHMPP_SYSTEM_Backup.json"
        )

        try:
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump(
                    self.dados,
                    f,
                    ensure_ascii=False,
                    indent=4
                )

            self.status_dados.text = (
                "Backup exportado com sucesso!\n" + caminho
            )

        except OSError as erro:
            self.status_dados.text = "Erro ao exportar: " + str(erro)

    def abrir_seletor_importacao(self, btn):
        conteudo = BoxLayout(
            orientation="vertical",
            spacing=dp(5)
        )

        seletor = FileChooserListView(
            filters=["*.json"],
            path="/storage/emulated/0"
        )

        conteudo.add_widget(seletor)

        botoes = BoxLayout(
            size_hint_y=None,
            height=dp(48),
            spacing=dp(5)
        )

        popup = Popup(
            title="SELECIONAR BACKUP",
            content=conteudo,
            size_hint=(.95, .9)
        )

        botoes.add_widget(self.criar_botao(
            "CANCELAR",
            lambda b: popup.dismiss()
        ))

        botoes.add_widget(self.criar_botao(
            "IMPORTAR",
            lambda b: self.confirmar_importacao(seletor, popup)
        ))

        conteudo.add_widget(botoes)
        popup.open()

    def confirmar_importacao(self, seletor, popup):
        if not seletor.selection:
            self.status_dados.text = "Selecione um arquivo!"
            return

        caminho = seletor.selection[0]
        popup.dismiss()

        try:
            with open(caminho, "r", encoding="utf-8") as f:
                novos_dados = json.load(f)

            if not isinstance(novos_dados, dict):
                raise ValueError("Formato de arquivo inválido.")

            obrigatorios = (
                "funcionarios",
                "historico",
                "anotacoes",
                "compromissos"
            )

            for chave in obrigatorios:
                if chave not in novos_dados:
                    raise ValueError(
                        "O arquivo não possui todos os dados necessários."
                    )

            self.executar_importacao(novos_dados)

        except (OSError, json.JSONDecodeError, ValueError) as erro:
            self.status_dados.text = "Erro na importação: " + str(erro)

    def executar_importacao(self, novos_dados):
        try:
            funcionarios = novos_dados["funcionarios"]
            historico = novos_dados["historico"]
            anotacoes = novos_dados["anotacoes"]
            compromissos = novos_dados["compromissos"]

            if not all(isinstance(x, list) for x in (
                funcionarios, historico, anotacoes, compromissos
            )):
                raise ValueError("Estrutura de dados inválida.")

            personalidade = novos_dados.get(
                "personalidade_ia", "Descontraída"
            )
            if personalidade not in (
                "Profissional", "Descontraída",
                "Professora", "Objetiva"
            ):
                personalidade = "Descontraída"

            interface = novos_dados.get("interface", "padrao")
            if interface not in ("padrao", "minimalista", "neon"):
                interface = "padrao"

            self.dados = {
                "funcionarios": funcionarios,
                "historico": historico,
                "anotacoes": anotacoes,
                "compromissos": compromissos,
                "tema_claro": bool(novos_dados.get("tema_claro", False)),
                "interface": interface,
                "personalidade_ia": personalidade,
                "nome_ia": str(
                    novos_dados.get("nome_ia", "PHMPP AI")
                )[:30]
            }

            self.tema_claro = self.dados["tema_claro"]
            self.interface = self.dados["interface"]

            self.salvar_dados()
            self.criar_telas()
            self.abrir("dados")

            self.status_dados.text = (
                "Dados importados com sucesso!"
            )

            self.registrar("Dados importados de um arquivo JSON.")

        except (TypeError, ValueError, KeyError) as erro:
            self.status_dados.text = (
                "Não foi possível importar: " + str(erro)
            )

    # INFORMAÇÕES

    def tela_informacoes(self):
        tela = Screen(name="informacoes")
        l = self.criar_layout()
        self.adicionar_titulo(l, "SOBRE O SISTEMA")

        self.texto_informacoes = Label(
            text="",
            color=self.cor_texto(),
            size_hint_y=None,
            halign="left",
            valign="top"
        )
        self.texto_informacoes.bind(
            texture_size=lambda o, s: setattr(o, "height", s[1])
        )

        scroll = ScrollView()
        scroll.add_widget(self.texto_informacoes)
        l.add_widget(scroll)

        l.add_widget(self.criar_botao(
            "ATUALIZAR INFORMAÇÕES",
            lambda b: self.atualizar_informacoes()
        ))

        self.adicionar_voltar(l)
        tela.add_widget(l)
        self.gerenciador.add_widget(tela)
        self.atualizar_informacoes()

    def atualizar_informacoes(self):
        if not hasattr(self, "texto_informacoes"):
            return

        self.texto_informacoes.text = (
            "PHMPP SYSTEM\n\n"
            f"Versão: {self.versao}\n"
            "Desenvolvimento: PHMPP\n\n"
            "FERRAMENTAS DISPONÍVEIS\n"
            "• Cadastro de funcionários\n"
            "• Calculadora científica\n"
            "• Histórico de atividades\n"
            "• Bloco de notas com formatação\n"
            "• Agenda com compromissos\n"
            "• PHMPP AI local\n"
            "• Temas e interfaces personalizáveis\n"
            "• Importação e exportação de dados\n\n"
            "PHMPP AI\n"
            "Assistente local baseada em regras e respostas "
            "predefinidas. Não depende de conexão com a internet.\n\n"
            "PHMPP — Nenhum real, milhares de marca d'água."
        )


PHMPP().run()
