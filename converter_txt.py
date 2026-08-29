import xml.etree.ElementTree as ET
import os
import sys
import re

def sanitizar_nome_arquivo(nome):
    if not nome: return ""
    caracteres_invalidos = r'<>:"/\|?*'
    nome_sanitizado = nome
    for char in caracteres_invalidos:
        nome_sanitizado = nome_sanitizado.replace(char, '-')
    nome_sanitizado = re.sub(r'\.{3,}', '-', nome_sanitizado)
    nome_sanitizado = nome_sanitizado.strip()
    while nome_sanitizado.startswith('.'):
        nome_sanitizado = nome_sanitizado[1:]
    nome_sanitizado = nome_sanitizado.rstrip(' .')
    nome_sanitizado = re.sub(r'\s+', '-', nome_sanitizado)
    return nome_sanitizado

def extrair_conteudo_txt(txt_element):
    """Lê as tags <p> e <e> e converte para texto puro."""
    if txt_element is None:
        return ""
    
    linhas_txt = []
    for p_tag in txt_element.findall('p'):
        linha_atual = []
        for e_tag in p_tag.findall('e'):
            ctype = e_tag.get('ctype')
            
            if ctype == 'imageURL':
                url = e_tag.get('url', '')
                # Ignora imagens nativas do Firecast, se for uma URL exibe no texto
                if url.startswith("res://"):
                    continue
                linha_atual.append(f"[Imagem: {url}]")
            else:
                texto = e_tag.get('text', '')
                if not texto: continue
                linha_atual.append(texto)
                
        # Junta os elementos da linha e adiciona à lista de linhas
        linhas_txt.append("".join(linha_atual))
        
    return "\n".join(linhas_txt)

def criar_arquivo_txt(file_element, caminho_atual):
    nome_base_arquivo_original = file_element.get('nome')
    if not nome_base_arquivo_original:
        print(f"Aviso: Tag <file> sem atributo 'nome' em {caminho_atual}. Pulando.")
        return
    
    nome_base_sanitizado = sanitizar_nome_arquivo(nome_base_arquivo_original)
    ficha_element = file_element.find('ficha')
    if ficha_element is None:
        print(f"Aviso: Tag <file nome='{nome_base_arquivo_original}'> não contém <ficha>. Pulando.")
        return

    abas_element = ficha_element.find('abas')

    if abas_element is not None:
        caminho_completo_arquivo = os.path.join(caminho_atual, f"{nome_base_sanitizado}.txt")
        print(f"  > Gerando arquivo TXT unificado para Multiabas: '{caminho_completo_arquivo}'")

        conteudo_total_abas = []

        for item_element in abas_element.findall('item'):
            nome_aba_original = item_element.get('nome_aba')
            if not nome_aba_original: continue
            
            txt_element = item_element.find('txt')
            conteudo_txt = extrair_conteudo_txt(txt_element)
            
            # Adiciona o título da aba e seu conteúdo na lista
            conteudo_total_abas.append(f"=== Aba: {nome_aba_original} ===\n{conteudo_txt}")
            
        # Junta todas as abas separadas por um traço
        conteudo_final = f"{nome_base_arquivo_original}\n\n" + "\n\n---\n\n".join(conteudo_total_abas)
        
        with open(caminho_completo_arquivo, 'w', encoding='utf-8') as f:
            f.write(conteudo_final)
            
    else:
        caminho_completo_arquivo = os.path.join(caminho_atual, f"{nome_base_sanitizado}.txt")
        txt_element = ficha_element.find('txt')
        
        conteudo_txt = extrair_conteudo_txt(txt_element)
        conteudo_final = f"{nome_base_arquivo_original}\n\n{conteudo_txt}"
        
        with open(caminho_completo_arquivo, 'w', encoding='utf-8') as f:
            f.write(conteudo_final)
        print(f"  > Escrevendo arquivo TXT: '{caminho_completo_arquivo}'")

def processar_elementos(elemento_xml, caminho_pai):
    for filho in elemento_xml:
        if filho.tag == 'dir':
            nome_pasta_original = filho.get('nome')
            if nome_pasta_original:
                nome_pasta_sanitizado = sanitizar_nome_arquivo(nome_pasta_original)
                novo_caminho = os.path.join(caminho_pai, nome_pasta_sanitizado)
                os.makedirs(novo_caminho, exist_ok=True)
                print(f"Criando pasta: '{novo_caminho}'")
                processar_elementos(filho, novo_caminho)
        
        elif filho.tag == 'file':
            criar_arquivo_txt(filho, caminho_pai)

def main():
    if len(sys.argv) < 2:
        print("Erro: Nenhum arquivo XML foi fornecido.")
        print(f"Uso: python {sys.argv[0]} <nome_do_arquivo.xml>")
        sys.exit(1)

    arquivo_xml = sys.argv[1]
    if not os.path.exists(arquivo_xml):
        print(f"Erro: O arquivo '{arquivo_xml}' não foi encontrado.")
        sys.exit(1)

    # Pasta de saída agora possui o sufixo _txt para separar os resultados de texto
    pasta_saida = os.path.splitext(os.path.basename(arquivo_xml))[0] + "_txt"
    os.makedirs(pasta_saida, exist_ok=True)
    print(f"Iniciando processamento de '{arquivo_xml}'.\nA saída TXT será gerada na pasta: '{pasta_saida}'")

    try:
        arvore = ET.parse(arquivo_xml)
        raiz = arvore.getroot()
        processar_elementos(raiz, pasta_saida)
        print("\nProcessamento TXT concluído com sucesso!")
    except ET.ParseError as e:
        print(f"Erro ao interpretar o arquivo XML: {e}")
    except Exception as e:
        print(f"Ocorreu um erro inesperado: {e}")

if __name__ == "__main__":
    main()
