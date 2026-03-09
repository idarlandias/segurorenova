import sys
import asyncio

# ✅ Fix Windows - DEVE ser a primeira coisa executada
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

"""
=============================================================
SKILL: Robô de Cotação Automática de Seguros (Auto e Moto)
Stack: Python 3.11 + Playwright + FastAPI + AsyncIO
Porta: 8005

Instalação:
  pip install playwright fastapi uvicorn python-dotenv
  playwright install chromium

Uso:
  uvicorn skill_cotacao_seguros:app --reload --port 8005
  ou: python skill_cotacao_seguros.py
=============================================================
"""

import os
from abc import ABC, abstractmethod
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from playwright.async_api import async_playwright, Browser, Page
from pydantic import BaseModel

load_dotenv()


# ─── MODELO DE DADOS ─────────────────────────────────────────
class DadosCliente(BaseModel):
    tipo: str = "auto"
    placa: Optional[str] = ""
    chassi: Optional[str] = ""
    ano_fabricacao: int = 2020
    ano_modelo: int = 2021
    codigo_fipe: Optional[str] = ""
    cpf: str
    nome: str
    data_nascimento: str
    cep: str
    cep_pernoite: Optional[str] = ""
    email: Optional[str] = ""
    telefone: Optional[str] = ""
    garagem: bool = True
    condutor_principal_idade: int = 30
    estado_civil: str = "solteiro"
    sexo: str = "M"
    uso_veiculo: str = "lazer"


# ─── CLASSE BASE ─────────────────────────────────────────────
class BaseSeguroRobot(ABC):
    nome: str = "Base"
    URL_LOGIN: str = ""
    HEADLESS: bool = True  # Mude para False para debugar visualmente

    def __init__(self, credenciais: dict):
        self.credenciais = credenciais
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None

    async def iniciar_browser(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.HEADLESS,
            args=["--no-sandbox", "--disable-dev-shm-usage",
                  "--disable-blink-features=AutomationControlled"],
        )
        context = await self.browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/121.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1366, "height": 768},
            locale="pt-BR",
        )
        self.page = await context.new_page()
        await self.page.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

    async def fechar_browser(self):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def digitar_lento(self, selector: str, texto: str, delay: int = 60):
        await self.page.click(selector)
        await self.page.type(selector, texto, delay=delay)

    async def aguardar_e_clicar(self, selector: str, timeout: int = 10000):
        await self.page.wait_for_selector(selector, timeout=timeout)
        await self.page.click(selector)

    @abstractmethod
    async def fazer_login(self): pass

    @abstractmethod
    async def preencher_veiculo(self, dados: DadosCliente): pass

    @abstractmethod
    async def preencher_condutor(self, dados: DadosCliente): pass

    @abstractmethod
    async def capturar_resultado(self) -> dict: pass

    async def cotar(self, dados: DadosCliente) -> dict:
        try:
            await self.iniciar_browser()
            await self.fazer_login()
            await self.preencher_veiculo(dados)
            await self.preencher_condutor(dados)
            resultado = await self.capturar_resultado()
            return {"seguradora": self.nome, "status": "sucesso", **resultado}
        except Exception as e:
            import traceback
            return {
                "seguradora": self.nome,
                "status": "erro",
                "mensagem": str(e) if str(e) else traceback.format_exc(),
                "premio_mensal": None,
            }
        finally:
            await self.fechar_browser()


# ─── PORTO SEGURO (+ Azul, Itaú, Mitsui) ────────────────────
class PortoSeguroRobot(BaseSeguroRobot):
    nome = "Porto Seguro"
    URL_LOGIN = "https://corretor.portoseguro.com.br/portal/site/corretoronline/template.LOGIN/"
    HEADLESS = False  # False para mapear seletores visualmente

    async def fazer_login(self):
        await self.page.goto(self.URL_LOGIN, wait_until="domcontentloaded", timeout=60000)
        await self.digitar_lento("#username", self.credenciais["usuario"])
        await self.digitar_lento("#password", self.credenciais["senha"])
        await self.page.click("#btn-entrar")
        await self.page.wait_for_load_state("networkidle")

    async def preencher_veiculo(self, dados: DadosCliente):
        secao = "Automóvel" if dados.tipo == "auto" else "Moto"
        await self.page.click(f"text={secao}")
        await self.page.wait_for_selector("#placa", timeout=15000)
        if dados.placa:
            await self.digitar_lento("#placa", dados.placa)
            await self.page.keyboard.press("Tab")
            await self.page.wait_for_timeout(2000)
        await self.page.select_option("#ano-modelo", str(dados.ano_modelo))
        await self.page.select_option("#ano-fabricacao", str(dados.ano_fabricacao))

    async def preencher_condutor(self, dados: DadosCliente):
        await self.digitar_lento("#cpf", dados.cpf)
        await self.digitar_lento("#data-nascimento", dados.data_nascimento)
        await self.digitar_lento("#cep", dados.cep)
        await self.page.wait_for_timeout(1500)
        await self.page.select_option("#estado-civil", dados.estado_civil)
        await self.page.select_option("#sexo", dados.sexo)
        garagem_val = "sim" if dados.garagem else "nao"
        await self.page.click(f"input[name='garagem'][value='{garagem_val}']")
        await self.page.click("#btn-calcular")

    async def capturar_resultado(self) -> dict:
        await self.page.wait_for_selector(".resultado-premio", timeout=60000)
        premio = await self.page.text_content(".valor-premio-mensal")
        num_cotacao = await self.page.text_content(".numero-cotacao")
        coberturas = await self.page.text_content(".resumo-coberturas")
        return {
            "premio_mensal": premio.strip(),
            "numero_cotacao": num_cotacao.strip(),
            "coberturas": coberturas.strip(),
        }


# ─── TOKIO MARINE ────────────────────────────────────────────
class TokioMarineRobot(BaseSeguroRobot):
    nome = "Tokio Marine"
    URL_LOGIN = "https://www.tokiomarine.com.br/corretor"

    async def fazer_login(self):
        await self.page.goto(self.URL_LOGIN, wait_until="networkidle")
        await self.digitar_lento("#login", self.credenciais["usuario"])
        await self.digitar_lento("#senha", self.credenciais["senha"])
        await self.page.click("#entrar")
        await self.page.wait_for_load_state("networkidle")

    async def preencher_veiculo(self, dados: DadosCliente):
        await self.page.click("text=Nova Cotação")
        await self.page.wait_for_selector("#placa-veiculo")
        await self.digitar_lento("#placa-veiculo", dados.placa)
        await self.page.keyboard.press("Enter")
        await self.page.wait_for_timeout(2000)

    async def preencher_condutor(self, dados: DadosCliente):
        await self.digitar_lento("#cpf-segurado", dados.cpf)
        await self.digitar_lento("#nascimento", dados.data_nascimento)
        await self.digitar_lento("#cep-residencia", dados.cep)
        await self.page.click("#calcular-cotacao")

    async def capturar_resultado(self) -> dict:
        await self.page.wait_for_selector(".cotacao-resultado", timeout=60000)
        premio = await self.page.text_content(".premio-total")
        num_cotacao = await self.page.text_content(".cod-cotacao")
        return {"premio_mensal": premio.strip(), "numero_cotacao": num_cotacao.strip()}


# ─── HDI ─────────────────────────────────────────────────────
class HDIRobot(BaseSeguroRobot):
    nome = "HDI"
    URL_LOGIN = "https://corretor.hdi.com.br/login"

    async def fazer_login(self):
        await self.page.goto(self.URL_LOGIN, wait_until="networkidle")
        await self.digitar_lento("#usuario", self.credenciais["usuario"])
        await self.digitar_lento("#senha", self.credenciais["senha"])
        await self.page.click("button[type=submit]")
        await self.page.wait_for_load_state("networkidle")

    async def preencher_veiculo(self, dados: DadosCliente):
        await self.page.click("a[href*='cotacao-auto']")
        await self.page.wait_for_selector("#campo-placa")
        await self.digitar_lento("#campo-placa", dados.placa)
        await self.page.keyboard.press("Tab")
        await self.page.wait_for_timeout(1500)

    async def preencher_condutor(self, dados: DadosCliente):
        await self.digitar_lento("#cpf", dados.cpf)
        await self.digitar_lento("#dt-nasc", dados.data_nascimento)
        await self.digitar_lento("#cep", dados.cep)
        await self.page.click("#btn-gerar-cotacao")

    async def capturar_resultado(self) -> dict:
        await self.page.wait_for_selector(".box-resultado", timeout=60000)
        premio = await self.page.text_content(".valor-parcela")
        num_cotacao = await self.page.text_content(".numero-proposta")
        return {"premio_mensal": premio.strip(), "numero_cotacao": num_cotacao.strip()}


# ─── MAPFRE ──────────────────────────────────────────────────
class MapfreRobot(BaseSeguroRobot):
    nome = "Mapfre"
    URL_LOGIN = "https://www.mapfre.com.br/corretor/login"

    async def fazer_login(self):
        await self.page.goto(self.URL_LOGIN, wait_until="networkidle")
        await self.digitar_lento("#inputUsuario", self.credenciais["usuario"])
        await self.digitar_lento("#inputSenha", self.credenciais["senha"])
        await self.page.click(".btn-login")
        await self.page.wait_for_load_state("networkidle")

    async def preencher_veiculo(self, dados: DadosCliente):
        await self.page.click("text=Automóvel")
        await self.page.wait_for_selector("#placa")
        await self.digitar_lento("#placa", dados.placa)
        await self.page.wait_for_timeout(2000)

    async def preencher_condutor(self, dados: DadosCliente):
        await self.digitar_lento("#cpfProponente", dados.cpf)
        await self.digitar_lento("#dataNasc", dados.data_nascimento)
        await self.digitar_lento("#cepPernoite", dados.cep)
        await self.page.click("#btnCalcular")

    async def capturar_resultado(self) -> dict:
        await self.page.wait_for_selector(".resultado-cotacao", timeout=60000)
        premio = await self.page.text_content(".valorPremio")
        num_cotacao = await self.page.text_content(".numeroCotacao")
        return {"premio_mensal": premio.strip(), "numero_cotacao": num_cotacao.strip()}


# ─── BRADESCO ────────────────────────────────────────────────
class BradescoRobot(BaseSeguroRobot):
    nome = "Bradesco Seguros"
    URL_LOGIN = "https://corretor.bradescoseguros.com.br/login"

    async def fazer_login(self):
        await self.page.goto(self.URL_LOGIN, wait_until="networkidle")
        await self.digitar_lento("#user", self.credenciais["usuario"])
        await self.digitar_lento("#pass", self.credenciais["senha"])
        await self.page.click("#login-btn")
        await self.page.wait_for_load_state("networkidle")

    async def preencher_veiculo(self, dados: DadosCliente):
        await self.page.click("a[title='Cotação Auto']")
        await self.page.wait_for_selector("#placa")
        await self.digitar_lento("#placa", dados.placa)
        await self.page.wait_for_timeout(2000)

    async def preencher_condutor(self, dados: DadosCliente):
        await self.digitar_lento("#cpf", dados.cpf)
        await self.digitar_lento("#dataNascimento", dados.data_nascimento)
        await self.digitar_lento("#cep", dados.cep)
        await self.page.click("#calcular")

    async def capturar_resultado(self) -> dict:
        await self.page.wait_for_selector(".painel-resultado", timeout=60000)
        premio = await self.page.text_content(".valor-mensal")
        num_cotacao = await self.page.text_content(".num-cotacao")
        return {"premio_mensal": premio.strip(), "numero_cotacao": num_cotacao.strip()}


# ─── SUHAI ───────────────────────────────────────────────────
class SuhaiRobot(BaseSeguroRobot):
    nome = "Suhai"
    URL_LOGIN = "https://www.suhai.com.br/corretor"

    async def fazer_login(self):
        await self.page.goto(self.URL_LOGIN, wait_until="networkidle")
        await self.digitar_lento("#login", self.credenciais["usuario"])
        await self.digitar_lento("#senha", self.credenciais["senha"])
        await self.page.click("#entrar")
        await self.page.wait_for_load_state("networkidle")

    async def preencher_veiculo(self, dados: DadosCliente):
        await self.page.click("text=Cotar Agora")
        await self.page.wait_for_selector("#placa")
        await self.digitar_lento("#placa", dados.placa)
        await self.page.click("#consultar-placa")
        await self.page.wait_for_timeout(3000)

    async def preencher_condutor(self, dados: DadosCliente):
        await self.digitar_lento("#cpf", dados.cpf)
        await self.digitar_lento("#nascimento", dados.data_nascimento)
        await self.digitar_lento("#cep", dados.cep)
        await self.page.click("#proximo")

    async def capturar_resultado(self) -> dict:
        await self.page.wait_for_selector(".resultado", timeout=60000)
        premio = await self.page.text_content(".valor-plano")
        num_cotacao = await self.page.text_content(".codigo-cotacao")
        return {"premio_mensal": premio.strip(), "numero_cotacao": num_cotacao.strip()}


# ─── ALLIANZ ─────────────────────────────────────────────────
class AllianzRobot(BaseSeguroRobot):
    nome = "Allianz"
    URL_LOGIN = "https://corretor.allianz.com.br/login"

    async def fazer_login(self):
        await self.page.goto(self.URL_LOGIN, wait_until="networkidle")
        await self.digitar_lento("#username", self.credenciais["usuario"])
        await self.digitar_lento("#password", self.credenciais["senha"])
        await self.page.click(".login-button")
        await self.page.wait_for_load_state("networkidle")

    async def preencher_veiculo(self, dados: DadosCliente):
        await self.page.click("text=Nova Cotação Auto")
        await self.page.wait_for_selector("#placa")
        await self.digitar_lento("#placa", dados.placa)
        await self.page.wait_for_timeout(2000)

    async def preencher_condutor(self, dados: DadosCliente):
        await self.digitar_lento("#cpfSegurado", dados.cpf)
        await self.digitar_lento("#dtNascimento", dados.data_nascimento)
        await self.digitar_lento("#cepResidencia", dados.cep)
        await self.page.click("#btnCotacao")

    async def capturar_resultado(self) -> dict:
        await self.page.wait_for_selector(".resultado-allianz", timeout=60000)
        premio = await self.page.text_content(".premio-mensal")
        num_cotacao = await self.page.text_content(".numero-cotacao")
        return {"premio_mensal": premio.strip(), "numero_cotacao": num_cotacao.strip()}


# ─── YELUM ───────────────────────────────────────────────────
class YelumRobot(BaseSeguroRobot):
    nome = "Yelum"
    URL_LOGIN = "https://corretor.yelum.com.br/login"

    async def fazer_login(self):
        await self.page.goto(self.URL_LOGIN, wait_until="networkidle")
        await self.digitar_lento("#user", self.credenciais["usuario"])
        await self.digitar_lento("#pass", self.credenciais["senha"])
        await self.page.click("#btn-acessar")
        await self.page.wait_for_load_state("networkidle")

    async def preencher_veiculo(self, dados: DadosCliente):
        await self.page.click("a[href*='cotacao']")
        await self.page.wait_for_selector("#placa")
        await self.digitar_lento("#placa", dados.placa)
        await self.page.wait_for_timeout(2000)

    async def preencher_condutor(self, dados: DadosCliente):
        await self.digitar_lento("#cpf", dados.cpf)
        await self.digitar_lento("#dataNasc", dados.data_nascimento)
        await self.digitar_lento("#cep", dados.cep)
        await self.page.click("#calcular")

    async def capturar_resultado(self) -> dict:
        await self.page.wait_for_selector(".card-resultado", timeout=60000)
        premio = await self.page.text_content(".valor-premio")
        num_cotacao = await self.page.text_content(".id-cotacao")
        return {"premio_mensal": premio.strip(), "numero_cotacao": num_cotacao.strip()}


# ─── ALIRO ───────────────────────────────────────────────────
class AliroRobot(BaseSeguroRobot):
    nome = "Aliro"
    URL_LOGIN = "https://corretor.aliro.com.br/login"

    async def fazer_login(self):
        await self.page.goto(self.URL_LOGIN, wait_until="networkidle")
        await self.digitar_lento("#email", self.credenciais["usuario"])
        await self.digitar_lento("#senha", self.credenciais["senha"])
        await self.page.click(".btn-acessar")
        await self.page.wait_for_load_state("networkidle")

    async def preencher_veiculo(self, dados: DadosCliente):
        await self.page.click("text=Cotação Auto")
        await self.page.wait_for_selector("#placa")
        await self.digitar_lento("#placa", dados.placa)
        await self.page.wait_for_timeout(2000)

    async def preencher_condutor(self, dados: DadosCliente):
        await self.digitar_lento("#cpf", dados.cpf)
        await self.digitar_lento("#dataNascimento", dados.data_nascimento)
        await self.digitar_lento("#cepPernoite", dados.cep)
        await self.page.click("#gerar-cotacao")

    async def capturar_resultado(self) -> dict:
        await self.page.wait_for_selector(".resultado-cotacao", timeout=60000)
        premio = await self.page.text_content(".premio-final")
        num_cotacao = await self.page.text_content(".cotacao-numero")
        return {"premio_mensal": premio.strip(), "numero_cotacao": num_cotacao.strip()}


# ─── ZURICH ──────────────────────────────────────────────────
class ZurichRobot(BaseSeguroRobot):
    nome = "Zurich"
    URL_LOGIN = "https://corretor.zurich.com.br/login"

    async def fazer_login(self):
        await self.page.goto(self.URL_LOGIN, wait_until="networkidle")
        await self.digitar_lento("#loginUser", self.credenciais["usuario"])
        await self.digitar_lento("#loginPass", self.credenciais["senha"])
        await self.page.click("#loginSubmit")
        await self.page.wait_for_load_state("networkidle")

    async def preencher_veiculo(self, dados: DadosCliente):
        await self.page.click("text=Auto")
        await self.page.wait_for_selector("#placa-input")
        await self.digitar_lento("#placa-input", dados.placa)
        await self.page.wait_for_timeout(2000)

    async def preencher_condutor(self, dados: DadosCliente):
        await self.digitar_lento("#cpfField", dados.cpf)
        await self.digitar_lento("#birthDate", dados.data_nascimento)
        await self.digitar_lento("#cepField", dados.cep)
        await self.page.click("#submitCotacao")

    async def capturar_resultado(self) -> dict:
        await self.page.wait_for_selector(".cotacao-resultado", timeout=60000)
        premio = await self.page.text_content(".premio-mes")
        num_cotacao = await self.page.text_content(".codigo-cotacao")
        return {"premio_mensal": premio.strip(), "numero_cotacao": num_cotacao.strip()}


# ─── CREDENCIAIS (.env) ──────────────────────────────────────
def carregar_credenciais() -> dict:
    return {
        "porto":    {"usuario": os.getenv("PORTO_USER"),  "senha": os.getenv("PORTO_PASS")},
        "tokio":    {"usuario": os.getenv("TOKIO_USER"),  "senha": os.getenv("TOKIO_PASS")},
        "hdi":      {"usuario": os.getenv("HDI_USER"),    "senha": os.getenv("HDI_PASS")},
        "mapfre":   {"usuario": os.getenv("MAPFRE_USER"), "senha": os.getenv("MAPFRE_PASS")},
        "bradesco": {"usuario": os.getenv("BRAD_USER"),   "senha": os.getenv("BRAD_PASS")},
        "suhai":    {"usuario": os.getenv("SUHAI_USER"),  "senha": os.getenv("SUHAI_PASS")},
        "allianz":  {"usuario": os.getenv("ALLZ_USER"),   "senha": os.getenv("ALLZ_PASS")},
        "yelum":    {"usuario": os.getenv("YELUM_USER"),  "senha": os.getenv("YELUM_PASS")},
        "aliro":    {"usuario": os.getenv("ALIRO_USER"),  "senha": os.getenv("ALIRO_PASS")},
        "zurich":   {"usuario": os.getenv("ZURICH_USER"), "senha": os.getenv("ZURICH_PASS")},
    }


# ─── ORQUESTRADOR ────────────────────────────────────────────
async def cotar_todas_seguradoras(dados: DadosCliente) -> list:
    creds = carregar_credenciais()
    robos = [
        PortoSeguroRobot(creds["porto"]),
        TokioMarineRobot(creds["tokio"]),
        HDIRobot(creds["hdi"]),
        MapfreRobot(creds["mapfre"]),
        BradescoRobot(creds["bradesco"]),
        SuhaiRobot(creds["suhai"]),
        AllianzRobot(creds["allianz"]),
        YelumRobot(creds["yelum"]),
        AliroRobot(creds["aliro"]),
        ZurichRobot(creds["zurich"]),
    ]

    resultados = await asyncio.gather(*[r.cotar(dados) for r in robos], return_exceptions=True)

    lista = []
    for i, r in enumerate(resultados):
        if isinstance(r, Exception):
            import traceback
            lista.append({"seguradora": robos[i].nome, "status": "erro", "mensagem": str(r), "premio_mensal": None})
        else:
            lista.append(r)

    def parse_premio(v):
        try:
            return float(str(v).replace("R$","").replace(".","").replace(",",".").strip())
        except:
            return float("inf")

    sucesso = sorted([r for r in lista if r["status"] == "sucesso"], key=lambda x: parse_premio(x.get("premio_mensal","")))
    erros   = [r for r in lista if r["status"] == "erro"]
    return sucesso + erros


# ─── API ─────────────────────────────────────────────────────
app = FastAPI(title="Robô de Cotação de Seguros", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/cotar")
async def endpoint_cotar(dados: DadosCliente):
    resultados = await cotar_todas_seguradoras(dados)
    return {"total_seguradoras": len(resultados), "cotacoes": resultados}

@app.get("/health")
def health():
    return {"status": "online", "porta": 8005}


# ─── MAIN ────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    if sys.platform == "win32":
        # Garante ProactorEventLoop no Windows antes do Uvicorn subir
        loop = asyncio.ProactorEventLoop()
        asyncio.set_event_loop(loop)

        async def _serve():
            config = uvicorn.Config(
                "skill_cotacao_seguros:app",
                host="0.0.0.0",
                port=8005,
                reload=False,  # reload=True não funciona com ProactorEventLoop
                log_level="info"
            )
            server = uvicorn.Server(config)
            await server.serve()

        loop.run_until_complete(_serve())
    else:
        uvicorn.run("skill_cotacao_seguros:app", host="0.0.0.0", port=8005, reload=True)
