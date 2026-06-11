import customtkinter as ctk
from tkinter import filedialog, messagebox
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.action_chains import ActionChains
import pandas as pd
import threading
import time
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")
class SeniorBot(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Senior WMS BOT - v9.1 FINAL")
        self.geometry("900x700")
        
        self.driver = None
        self.df = None
        self.executando = False
        self.driver_aberto = False
        self.parar_execucao = False
        
        # Contador para alternar entre colunas
        self.contador_cliques = 0
        
        self.criar_interface()
    
    def criar_interface(self):
        ctk.CTkLabel(self, text="Senior WMS BOT - v9.1", font=("Arial", 28, "bold")).pack(pady=20)
        
        self.label_status = ctk.CTkLabel(self, text="🟡 Aguardando...")
        self.label_status.pack(pady=10)
        
        # 🔥 BARRA DE PROGRESSO
        self.progress_bar = ctk.CTkProgressBar(self, width=800)
        self.progress_bar.pack(pady=5)
        self.progress_bar.set(0)
        
        # 🔥 LABEL DE PROGRESSO (ex: "15/100 (15.0%)")
        self.label_progresso = ctk.CTkLabel(self, text="0/0 (0%)", font=("Arial", 14))
        self.label_progresso.pack(pady=5)
        
        self.label_excel = ctk.CTkLabel(self, text="❌ Nenhum Excel selecionado")
        self.label_excel.pack(pady=10)
        
        ctk.CTkButton(self, text="📂 Selecionar Excel", height=45, command=self.selecionar_excel).pack(fill="x", padx=20, pady=5)
        ctk.CTkButton(self, text="🌐 Abrir Senior", height=50, font=("Arial", 16, "bold"), command=self.iniciar_thread_abrir).pack(fill="x", padx=20, pady=5)
        
        ctk.CTkLabel(self, text="").pack()
        
        ctk.CTkButton(
            self, text="🔵 LIBERAÇÃO DE COLETA",
            height=60, fg_color="#1f6aa5", font=("Arial", 14, "bold"),
            command=self.iniciar_thread_liberacao
        ).pack(fill="x", padx=20, pady=5)
        
        ctk.CTkButton(
            self, text="🟢 ALTERAÇÃO DE DATA",
            height=60, fg_color="green", hover_color="#006400", font=("Arial", 14, "bold"),
            command=self.iniciar_thread_alteracao
        ).pack(fill="x", padx=20, pady=5)
        
        self.btn_parar = ctk.CTkButton(
            self, text="🛑 PARAR", height=40, fg_color="red",
            hover_color="#8B0000", command=self.parar_processo, state="disabled"
        )
        self.btn_parar.pack(fill="x", padx=20, pady=5)
        
        self.log_area = ctk.CTkTextbox(self, height=150)
        self.log_area.pack(fill="both", padx=20, pady=10)
        self.log_area.insert("1.0", "📋 LOG DO SISTEMA:\n\n")
    
    def log(self, mensagem):
        timestamp = time.strftime("%H:%M:%S")
        texto = f"[{timestamp}] {mensagem}\n"
        print(texto.strip())
        self.log_area.insert("end", texto)
        self.log_area.see("end")
        self.update_idletasks()
    
    def atualizar_progresso(self, atual, total):
        """Atualiza a barra de progresso e o label"""
        if total > 0:
            porcentagem = (atual / total)
            self.progress_bar.set(porcentagem)
            self.label_progresso.configure(text=f"{atual}/{total} ({porcentagem*100:.1f}%)")
            self.update_idletasks()
    
    def iniciar_thread_abrir(self):
        if self.executando: return
        if self.driver_aberto: return
        self.log("🌐 Iniciando...")
        self.executando = True
        threading.Thread(target=self.abrir_senior, daemon=True).start()
    
    def iniciar_thread_liberacao(self):
        if self.executando:
            self.log("⚠️ Já existe um processo em execução!")
            return
        if not self.driver:
            self.log("❌ Abra o Senior primeiro!")
            messagebox.showwarning("Aviso", "Abra o Senior primeiro!")
            return
        if self.df is None:
            self.log("❌ Selecione o Excel primeiro!")
            messagebox.showwarning("Aviso", "Selecione o Excel primeiro!")
            return
        
        self.log("🔵 INICIANDO PROCESSO DE LIBERAÇÃO...")
        self.contador_cliques = 0
        self.progress_bar.set(0)
        self.label_progresso.configure(text="0/0 (0%)")
        self.executando = True
        self.parar_execucao = False
        self.btn_parar.configure(state="normal")
        threading.Thread(target=self.processo_liberacao, daemon=True).start()
    
    def iniciar_thread_alteracao(self):
        if self.executando:
            self.log("⚠️ Já existe um processo em execução!")
            return
        if not self.driver:
            self.log("❌ Abra o Senior primeiro!")
            messagebox.showwarning("Aviso", "Abra o Senior primeiro!")
            return
        if self.df is None:
            self.log("❌ Selecione o Excel primeiro!")
            messagebox.showwarning("Aviso", "Selecione o Excel primeiro!")
            return
        
        self.log("🟢 INICIANDO PROCESSO DE ALTERAÇÃO...")
        self.contador_cliques = 0
        self.progress_bar.set(0)
        self.label_progresso.configure(text="0/0 (0%)")
        self.executando = True
        self.parar_execucao = False
        self.btn_parar.configure(state="normal")
        threading.Thread(target=self.processo_alteracao, daemon=True).start()
    
    def parar_processo(self):
        self.parar_execucao = True
        self.log("🛑 PARANDO...")
        self.btn_parar.configure(state="disabled")
    
    def selecionar_excel(self):
        arquivo = filedialog.askopenfilename(
            title="Selecione o arquivo Excel",
            filetypes=[("Arquivos Excel", "*.xlsx")]
        )
        if not arquivo: return
        try:
            self.df = pd.read_excel(arquivo)
            nome = arquivo.split("/")[-1] if "/" in arquivo else arquivo.split("\\")[-1]
            self.label_excel.configure(text=f"📊 {nome} ({len(self.df)} linhas)")
            self.log(f"✅ Excel carregado: {len(self.df)} linhas")
        except Exception as e:
            self.log(f"❌ Erro: {str(e)}")
    
    def abrir_senior(self):
        try:
            options = webdriver.ChromeOptions()
            options.add_argument("--start-maximized")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-logging")
            options.add_argument("--log-level=3")
            options.add_experimental_option("excludeSwitches", ["enable-logging", "enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            try:
                self.driver = webdriver.Chrome(options=options)
            except:
                from webdriver_manager.chrome import ChromeDriverManager
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=options)
            
            self.driver.get("https://buiatprd.seniorcloud.com.br/siltwms/#tarefasprincipais")
            self.driver_aberto = True
            self.log("✅ Senior aberto!")
        except Exception as e:
            self.log(f"❌ ERRO: {str(e)}")
        finally:
            self.executando = False
    
    def verificar_parada(self):
        if self.parar_execucao:
            self.log("🛑 Execução interrompida!")
            return True
        return False
    
    def encontrar_elemento_em_tudo(self, by, value, timeout=5):
        """Procura elemento em todos os contextos"""
        self.driver.switch_to.default_content()
        try:
            elemento = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            if elemento.is_displayed():
                return elemento
        except:
            pass
        
        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
        for iframe in iframes:
            try:
                self.driver.switch_to.frame(iframe)
                elemento = self.driver.find_element(by, value)
                if elemento.is_displayed():
                    return elemento
            except:
                self.driver.switch_to.default_content()
                continue
        
        return None
    
    def clicar_rapido(self, elemento):
        """Clique via JavaScript - OTIMIZADO"""
        try:
            self.driver.execute_script("arguments[0].click();", elemento)
            return True
        except:
            try:
                elemento.click()
                return True
            except:
                return False
    
    def digitar_rapido(self, elemento, texto):
        """Digitação rápida - OTIMIZADO"""
        try:
            self.driver.execute_script("arguments[0].click();", elemento)
            self.driver.execute_script("arguments[0].value = '';", elemento)
            elemento.send_keys(str(texto))
            return True
        except:
            return False
    
    def clicar_produto_alternado(self, codigo_produto):
        """
        🔥 CLICA NO PRODUTO ALTERNANDO ENTRE COLUNAS
        """
        colunas = [
            "l2 r2",  # Nome do produto
            "l3 r3",  # Código
        ]
        
        coluna_atual = colunas[self.contador_cliques % len(colunas)]
        self.log(f"  🎯 Alternando para coluna: {coluna_atual} (clique #{self.contador_cliques + 1})")
        
        self.contador_cliques += 1
        
        try:
            wait = WebDriverWait(self.driver, 10)
            
            try:
                produto = wait.until(
                    EC.presence_of_element_located((
                        By.XPATH,
                        f"//div[contains(@class,'slick-cell') and contains(@class,'{coluna_atual}') and contains(text(),'{codigo_produto}')]"
                    ))
                )
                self.log(f"  ✅ Produto encontrado na coluna {coluna_atual}!")
                self.clicar_rapido(produto)
                return True
            except:
                pass
            
            produto = wait.until(
                EC.presence_of_element_located((
                    By.XPATH,
                    f"//div[contains(@class,'slick-cell') and contains(text(),'{codigo_produto}')]"
                ))
            )
            self.log(f"  ✅ Produto encontrado (coluna alternativa)!")
            self.clicar_rapido(produto)
            return True
            
        except TimeoutException:
            self.log(f"  ❌ Produto '{codigo_produto}' não encontrado!")
            return False
    
    def clicar_springer_carrier(self):
        """
        🔥 MÉTODO SUPER AGRESSIVO PARA CLICAR NO SPRINGER
        """
        self.log("  🔍 Iniciando busca agressiva pelo SPRINGER...")
        
        self.driver.switch_to.default_content()
        
        xpaths = [
            "//td[contains(@class,'x-grid3-td-DEPOSITANTE')]/div[contains(@class,'x-grid3-cell-inner') and text()='SPRINGER CARRIER LTDA']",
            "//div[contains(@class,'x-grid3-cell-inner') and contains(@class,'x-grid3-col-DEPOSITANTE') and text()='SPRINGER CARRIER LTDA']",
            "//div[contains(@class,'x-grid3-cell-inner') and text()='SPRINGER CARRIER LTDA']",
            "//div[text()='SPRINGER CARRIER LTDA']",
            "//*[text()='SPRINGER CARRIER LTDA']",
        ]
        
        for i, xpath in enumerate(xpaths):
            try:
                elementos = self.driver.find_elements(By.XPATH, xpath)
                
                for elemento in elementos:
                    if elemento.is_displayed() and elemento.text.strip() == "SPRINGER CARRIER LTDA":
                        self.log(f"  ✅ Elemento encontrado! (XPath {i+1})")
                        return self.executar_clique_agressivo(elemento)
            except:
                continue
        
        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
        for j, iframe in enumerate(iframes):
            try:
                self.driver.switch_to.frame(iframe)
                elementos = self.driver.find_elements(By.XPATH, "//*[text()='SPRINGER CARRIER LTDA']")
                
                for elemento in elementos:
                    if elemento.is_displayed():
                        self.log(f"  ✅ Elemento encontrado no iframe {j}!")
                        resultado = self.executar_clique_agressivo(elemento)
                        if resultado:
                            return True
                
                self.driver.switch_to.default_content()
            except:
                self.driver.switch_to.default_content()
                continue
        
        self.log("  ❌ SPRINGER CARRIER LTDA NÃO encontrado!")
        return False
    
    def executar_clique_agressivo(self, elemento):
        """Tenta TODAS as formas possíveis de clicar - OTIMIZADO"""
        # Scroll rápido
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", elemento)
        except:
            pass
        
        # Método 1: JavaScript click duplo direto (mais rápido)
        try:
            self.driver.execute_script("""
                arguments[0].click();
                arguments[0].click();
            """, elemento)
            
            try:
                if not elemento.is_displayed():
                    return True
            except:
                return True
        except:
            pass
        
        # Método 2: ActionChains double_click
        try:
            actions = ActionChains(self.driver)
            actions.double_click(elemento).perform()
            return True
        except:
            pass
        
        # Método 3: Selenium click duplo
        try:
            elemento.click()
            elemento.click()
            return True
        except:
            pass
        
        # Método 4: dispatchEvent
        try:
            self.driver.execute_script("""
                arguments[0].dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, view: window}));
                arguments[0].dispatchEvent(new MouseEvent('dblclick', {bubbles: true, cancelable: true, view: window}));
            """, elemento)
            return True
        except:
            pass
        
        return False
    
    def clicar_fechar(self):
        """
        🔥 CLICA NO BOTÃO FECHAR APÓS SALVAR
        """
        self.log("  🔍 Procurando botão Fechar...")
        
        # Tenta encontrar o botão Fechar por ID
        try:
            btn_fechar = self.driver.find_element(By.ID, "SiltTransfere_fecharButton")
            if btn_fechar.is_displayed():
                self.clicar_rapido(btn_fechar)
                self.log("  ✅ Fechar clicado! (ID)")
                return True
        except:
            pass
        
        # Tenta por texto
        try:
            btn_fechar = self.driver.find_element(By.XPATH, "//button[contains(text(),'Fechar')]")
            if btn_fechar.is_displayed():
                self.clicar_rapido(btn_fechar)
                self.log("  ✅ Fechar clicado! (texto)")
                return True
        except:
            pass
        
        # Procura em iframes
        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
        for iframe in iframes:
            try:
                self.driver.switch_to.frame(iframe)
                btn_fechar = self.driver.find_element(By.ID, "SiltTransfere_fecharButton")
                if btn_fechar.is_displayed():
                    self.clicar_rapido(btn_fechar)
                    self.log(f"  ✅ Fechar clicado! (iframe)")
                    return True
            except:
                self.driver.switch_to.default_content()
        
        self.log("  ⚠️ Botão Fechar não encontrado")
        return False
    
    # ============================================
    # PROCESSO DE LIBERAÇÃO
    # ============================================
    def processo_liberacao(self):
        try:
            total = len(self.df)
            self.log(f"📊 Total de produtos: {total}")
            self.log("🚀 INICIANDO LIBERAÇÃO...")
            self.log("🔄 Modo alternância de colunas ATIVADO")
            
            sucessos = 0
            erros = 0
            
            for index, row in self.df.iterrows():
                if self.verificar_parada():
                    break
                
                try:
                    codigo_produto = str(row.iloc[1]).strip()
                    
                    if not codigo_produto or codigo_produto.lower() == 'nan':
                        continue
                    
                    # 🔥 Atualiza progresso a cada item
                    self.atualizar_progresso(index + 1, total)
                    
                    if (index + 1) % 50 == 0 or index == 0:
                        self.log(f"🔵 [{index+1}/{total}] Produto: {codigo_produto}")
                    
                    # ==========================================
                    # 1. PESQUISAR PRODUTO
                    # ==========================================
                    barra = self.encontrar_elemento_em_tudo(By.ID, "filter-CODPRODUTO")
                    if not barra:
                        erros += 1
                        continue
                    
                    self.digitar_rapido(barra, codigo_produto)
                    barra.send_keys(Keys.ENTER)
                    time.sleep(1)
                    
                    if self.verificar_parada(): break
                    
                    # ==========================================
                    # 2. CLICAR NO PRODUTO (ALTERNANDO COLUNAS)
                    # ==========================================
                    if not self.clicar_produto_alternado(codigo_produto):
                        erros += 1
                        continue
                    
                    time.sleep(0.3)
                    
                    if self.verificar_parada(): break
                    
                    # ==========================================
                    # 3. CLICAR EM DEPOSITANTE
                    # ==========================================
                    btn_dep = self.encontrar_elemento_em_tudo(By.ID, "tb-VincularoProduto-Depositante")
                    if not btn_dep:
                        self.driver.switch_to.default_content()
                        try:
                            btn_dep = self.driver.find_element(By.XPATH, "//button[contains(text(),'Depositante')]")
                        except:
                            pass
                    
                    if not btn_dep:
                        erros += 1
                        continue
                    
                    self.clicar_rapido(btn_dep)
                    time.sleep(1)
                    
                    if self.verificar_parada(): break
                    
                    # ==========================================
                    # 4. SPRINGER CARRIER LTDA
                    # ==========================================
                    if not self.clicar_springer_carrier():
                        erros += 1
                        continue
                    
                    time.sleep(1)
                    
                    if self.verificar_parada(): break
                    
                    # ==========================================
                    # 5. INFORMAÇÕES ASSOCIADAS
                    # ==========================================
                    btn_info = self.encontrar_elemento_em_tudo(By.ID, "tb-InformacoesAssociadas")
                    if not btn_info:
                        self.driver.switch_to.default_content()
                        try:
                            btn_info = self.driver.find_element(By.XPATH, "//button[contains(text(),'Informações Associadas')]")
                        except:
                            pass
                    
                    if not btn_info:
                        erros += 1
                        continue
                    
                    self.clicar_rapido(btn_info)
                    time.sleep(1)
                    
                    if self.verificar_parada(): break
                    
                    # ==========================================
                    # 6. COLETA DE INFORMAÇÕES
                    # ==========================================
                    coleta = self.encontrar_elemento_em_tudo(
                        By.XPATH,
                        "//span[contains(@class,'x-tree3-node-text') and contains(text(),'Coleta de Informações')]"
                    )
                    if not coleta:
                        self.driver.switch_to.default_content()
                        try:
                            coleta = self.driver.find_element(By.XPATH, "//*[contains(text(),'Coleta de Informações')]")
                        except:
                            pass
                    
                    if not coleta:
                        erros += 1
                        continue
                    
                    self.clicar_rapido(coleta)
                    time.sleep(1)
                    
                    if self.verificar_parada(): break
                    
                    # ==========================================
                    # 7. COMBO
                    # ==========================================

                    # pega o campo
                    combo = WebDriverWait(self.driver, 10).until(
                        EC.element_to_be_clickable((
                            By.ID,
                            "ProdutoDepositanteConferenciaScreenDescriptor_coletarVencimentoLote"
                        ))
                    )

                    # clica no combo
                    self.driver.execute_script("arguments[0].click();", combo)
                    time.sleep(1)

                    # LOCALIZA A OPÇÃO EXATA
                    opcao = WebDriverWait(self.driver, 10).until(
                        EC.visibility_of_element_located((
                            By.XPATH,
                            "//div[contains(@class,'x-combo-list-item') and normalize-space()='Coleta Data de Fabricação']"
                        ))
                    )

                    # move o mouse até ela
                    ActionChains(self.driver).move_to_element(opcao).pause(0.5).click().perform()

                    time.sleep(1)

                    # GARANTE QUE REALMENTE SELECIONOU
                    valor_combo = combo.get_attribute("value")

                    if valor_combo != "Coleta Data de Fabricação":
                        raise Exception("Falha ao selecionar 'Coleta Data de Fabricação'")

                    if self.verificar_parada():
                        break


                    # ==========================================
                    # 8. CHECKBOX
                    # ==========================================

                    checkbox = WebDriverWait(self.driver, 10).until(
                        EC.element_to_be_clickable((
                            By.XPATH,
                            "//input[@type='checkbox' and contains(@id,'integrac')]"
                        ))
                    )

                    # marca apenas se estiver desmarcado
                    if not checkbox.is_selected():

                        # clica no checkbox
                        self.driver.execute_script("arguments[0].click();", checkbox)

                        time.sleep(0.5)

                        # valida se marcou
                        if not checkbox.is_selected():
                            ActionChains(self.driver).move_to_element(checkbox).click().perform()

                    time.sleep(0.5)

                    if self.verificar_parada():
                        break
                                        
                    # ==========================================
                    # 9. SALVAR
                    # ==========================================
                    btn_salvar = self.encontrar_elemento_em_tudo(
                        By.ID,
                        "CadastroWindow_salvarInformaçõesAssociadasaoProdutoparaumDepositanteButton"
                    )
                    if not btn_salvar:
                        self.driver.switch_to.default_content()
                        try:
                            btn_salvar = self.driver.find_element(By.XPATH, "//button[contains(text(),'Salvar')]")
                        except:
                            pass
                    
                    if not btn_salvar:
                        erros += 1
                        continue
                    
                    self.clicar_rapido(btn_salvar)
                    time.sleep(1)
                    
                    if self.verificar_parada(): break
                    
                    # ==========================================
                    # 10. FECHAR 🔥 NOVO PASSO!
                    # ==========================================
                    self.clicar_fechar()
                    time.sleep(0.5)
                    
                    sucessos += 1
                    if sucessos % 100 == 0:
                        self.log(f"✅ {sucessos} produtos processados...")
                    
                except Exception as e:
                    erros += 1
                    continue
            
            self.atualizar_progresso(total, total)
            self.log(f"\n📊 RESUMO: ✅ {sucessos} | ❌ {erros} | Total: {sucessos + erros} de {total}")
            messagebox.showinfo("Concluído", f"Liberação finalizada!\n\n✅ Sucessos: {sucessos}\n❌ Erros: {erros}")
            
        except Exception as e:
            self.log(f"❌ ERRO GERAL: {str(e)}")
            messagebox.showerror("Erro", f"Erro:\n{str(e)}")
        finally:
            self.executando = False
            self.parar_execucao = False
            self.btn_parar.configure(state="disabled")
    
    # ============================================
    # PROCESSO DE ALTERAÇÃO (BOTÃO VERDE)
    # ============================================
    def processo_alteracao(self):
        try:
            total = len(self.df)
            self.log(f"📊 Total de lotes: {total}")
            self.log("🚀 INICIANDO ALTERAÇÃO...")
            
            sucessos = 0
            erros = 0
            
            for index, row in self.df.iterrows():
                if self.verificar_parada(): break
                
                try:
                    lote = str(row.iloc[5]).strip()
                    data_fabricacao = str(row.iloc[6]).strip()
                    
                    # Formata data: 2026-03-19 00:00:00 → 19/03/2026
                    if ' ' in data_fabricacao:
                        data_fabricacao = data_fabricacao.split(' ')[0]
                    if '-' in data_fabricacao:
                        partes = data_fabricacao.split('-')
                        if len(partes) == 3:
                            data_fabricacao = f"{partes[2]}/{partes[1]}/{partes[0]}"
                    
                    if not lote or lote.lower() == 'nan':
                        continue
                    
                    # 🔥 Atualiza progresso a cada item
                    self.atualizar_progresso(index + 1, total)
                    
                    if (index + 1) % 50 == 0 or index == 0:
                        self.log(f"🟢 [{index+1}/{total}] Lote: {lote}")
                    
                    # 1. Filtro lote
                    filtro = self.encontrar_elemento_em_tudo(By.ID, "filter-IDLOTE")
                    if not filtro:
                        erros += 1
                        continue
                    
                    self.digitar_rapido(filtro, lote)
                    filtro.send_keys(Keys.ENTER)
                    time.sleep(1)
                    
                    if self.verificar_parada(): break
                    
                    # 2. CLICAR LINHA CORRETA
                    try:

                        self.log(f"  🎯 Procurando linha do lote {lote}")

                        # Espera grid atualizar
                        time.sleep(1.5)

                        linhas = WebDriverWait(self.driver, 10).until(
                            EC.presence_of_all_elements_located((
                                By.XPATH,
                                "//div[contains(@class,'slick-row')]"
                            ))
                        )

                        linha_encontrada = None

                        for linha in linhas:

                            try:

                                texto = linha.text.strip()

                                if lote in texto:

                                    linha_encontrada = linha
                                    break

                            except:
                                pass

                        if not linha_encontrada:

                            self.log(f"❌ Linha não encontrada para lote {lote}")
                            erros += 1
                            continue

                        # =========================================
                        # ALTERNÂNCIA DE CÉLULA
                        # =========================================

                        if self.contador_cliques % 2 == 0:

                            # PRIMEIRA CÉLULA
                            xpath_celula = ".//div[contains(@class,'l1')]"

                            self.log("  🔄 Clique na coluna l1")

                        else:

                            # SEGUNDA CÉLULA
                            xpath_celula = ".//div[contains(@class,'l3')]"

                            self.log("  🔄 Clique na coluna l3")


                        celula = linha_encontrada.find_element(
                            By.XPATH,
                            xpath_celula
                        )

                        self.contador_cliques += 1

                        # =========================================
                        # CLICK REAL
                        # =========================================

                        self.driver.execute_script("""
                            arguments[0].dispatchEvent(
                                new MouseEvent('mousedown', {
                                    bubbles:true
                                })
                            );

                            arguments[0].dispatchEvent(
                                new MouseEvent('mouseup', {
                                    bubbles:true
                                })
                            );

                            arguments[0].dispatchEvent(
                                new MouseEvent('click', {
                                    bubbles:true
                                })
                            );
                        """, celula)

                        time.sleep(1)

                    except Exception as e:

                        self.log(f"❌ Erro ao clicar linha: {str(e)}")
                        erros += 1
                        continue
                    
                    if self.verificar_parada(): break
                    
                    # 3. Alterar Data
                    btn_alterar = self.encontrar_elemento_em_tudo(By.ID, "tb-Controle-AlterarDatadeFabricacao")
                    if not btn_alterar:
                        erros += 1
                        continue
                    
                    self.clicar_rapido(btn_alterar)
                    time.sleep(1.5)
                    
                    if self.verificar_parada(): break
                    
                    # 4. Sim
                    try:
                        btn_sim = WebDriverWait(self.driver, 2).until(
                            EC.element_to_be_clickable((By.ID, "WmsMessageBoxCONFIRM_YES_BUTTON"))
                        )
                        self.clicar_rapido(btn_sim)
                        time.sleep(1)
                    except:
                        pass
                    
                    # 5. Login supervisor
                    try:
                        usuario = WebDriverWait(self.driver, 2).until(
                            EC.presence_of_element_located((By.ID, "LoginSupervisorDialog_usuarioTextField"))
                        )
                        senha = self.driver.find_element(By.ID, "LoginSupervisorDialog_passwordTextField")
                        autorizar = self.driver.find_element(By.ID, "LoginSupervisorDialog_autorizarButton")
                        
                        self.digitar_rapido(usuario, "RPASENIOR")
                        self.digitar_rapido(senha, "Senior@2026")
                        self.clicar_rapido(autorizar)
                        time.sleep(1)
                    except:
                        pass
                    
                    # 6. Data fabricação
                    campo = self.encontrar_elemento_em_tudo(By.ID, "grupoFabricacao_fabricacao")
                    if not campo:
                        erros += 1
                        continue
                    
                    self.digitar_rapido(campo, data_fabricacao)
                    time.sleep(0.5)
                    
                    if self.verificar_parada(): break
                    
                    # 7. Salvar
                    btn_salvar = self.encontrar_elemento_em_tudo(By.ID, "CadastroWindow_salvarDatadeFabricaçãoButton")
                    if not btn_salvar:
                        self.driver.switch_to.default_content()
                        try:
                            btn_salvar = self.driver.find_element(By.XPATH, "//button[contains(text(),'Salvar')]")
                        except:
                            pass
                    
                    if not btn_salvar:
                        erros += 1
                        continue
                    
                    self.clicar_rapido(btn_salvar)
                    time.sleep(1)
                    
                    if self.verificar_parada(): break
                    
                except Exception as e:
                    erros += 1
                    continue
            
            self.atualizar_progresso(total, total)
            self.log(f"\n📊 RESUMO: ✅ {sucessos} | ❌ {erros} | Total: {sucessos + erros} de {total}")
            messagebox.showinfo("Concluído", f"Alteração finalizada!\n\n✅ Sucessos: {sucessos}\n❌ Erros: {erros}")
            
        except Exception as e:
            self.log(f"❌ ERRO GERAL: {str(e)}")
            messagebox.showerror("Erro", f"Erro:\n{str(e)}")
        finally:
            self.executando = False
            self.parar_execucao = False
            self.btn_parar.configure(state="disabled")
if __name__ == "__main__":
    app = SeniorBot()
    app.mainloop()

