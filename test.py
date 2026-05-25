import time
import os
import pathlib
from google import genai
from playwright.sync_api import sync_playwright, TimeoutError
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=API_KEY)

def pedir_ajuda_ia(html_pagina: str, alvo_antigo: str) -> str:
    """Envia o contexto para o modelo gerar uma proposta de autocorreção do seletor."""
    prompt = f"""
    Atue como um especialista em automação de testes. O script quebrou ao tentar interagir com o seletor: '{alvo_antigo}'.
    Abaixo está o DOM atual da página. Identifique o botão de login principal.
    
    HTML:
    {html_pagina}
    
    Retorne APENAS o novo seletor CSS válido. Sem explicações, sem aspas, sem formatação markdown.
    """
    
    resposta = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    return resposta.text.strip()

def rodar_teste():
    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=False)
        pagina = navegador.new_page()
        
        caminho_html = pathlib.Path('index.html').absolute().as_uri()
        pagina.goto(caminho_html)
        
        seletor_original = "#btn-login" 
        
        print(f"[*] Tentativa inicial: {seletor_original}")
        inicio_teste = time.time()
        
        try:
            pagina.click(seletor_original, timeout=2000)
            print("[+] Seletor encontrado")
            
        except TimeoutError:
            print("[-] Seletor não encontrado")
            print("[*] Iniciando Self-Healing")
            
            inicio_ia = time.time()
            html_atual = pagina.content() 
            novo_seletor = pedir_ajuda_ia(html_atual, seletor_original)
            tempo_ia = time.time() - inicio_ia
            
            print(f"[*] Novo seletor sugerido: {novo_seletor}")
            print(f"[!] Latência de comunicação (API): {tempo_ia:.2f} segundos")
            
            try:
                pagina.click(novo_seletor, timeout=3000)
                print("[+] O script recuperou a execução de forma autônoma.")
            except TimeoutError:
                print("[-] A sugestão gerada pelo modelo falhou ou é um falso positivo.")
                
        finally:
            tempo_total = time.time() - inicio_teste
            print(f"[*] Duração total: {tempo_total:.2f} segundos")
            
            time.sleep(2) 
            navegador.close()

if __name__ == "__main__":
    rodar_teste()