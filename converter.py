import xml.etree.ElementTree as ET
import os
import sys
import re
import html  # Necessário para escapar caracteres especiais do HTML

# Template base do HTML com o estilo visual do RRPG
HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset='utf-8'>
<title>{titulo}</title>
<style>
  body {{ background-color: #1e1e22; color: #dcdcdc; font-family: 'Roboto', sans-serif; padding: 20px; }}
  .chat-line {{ margin-bottom: 5px; line-height: 1.4; word-wrap: break-word; }}
  img {{ vertical-align: middle; border-radius: 4px; max-width: 100%; }}
  h2 {{ color: #fff; border-bottom: 1px solid #444; padding-bottom: 5px; }}
  h3 {{ color: #bfbfbf; margin-top: 25px; border-bottom: 1px dashed #444; padding-bottom: 5px; }}
  hr {{ border: 0; height: 1px; background: #333; margin: 25px 0; }}
</style>
</head>
<body>
<div style='max-width: 800px; margin: 0 auto;'>
<h2>{titulo}</h2>
{conteudo}
</div>
</body>
</html>"""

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

def converter_cor(cor_firecast):
    """Converte o $AARRGGBB do Firecast para o #RRGGBB do CSS"""
    if not cor_firecast or len(cor_firecast) < 9:
        return "#DCDCDC"
    return "#" + cor_firecast[3:9]

def extrair_conteudo_html(txt_element):
    """Lê as tags <p> e <e> e converte para HTML estruturado."""
    if txt_element is None:
        return ""
    
    linhas_html = []
    for p_tag in txt_element.findall('p'):
        linhas_html.append('  <div class="chat-line">')
        for e_tag in p_tag.findall('e'):
            ctype = e_tag.get('ctype')
            
            if ctype == 'imageURL':
                url = e_tag.get('url', '')
                w = e_tag.get('width', '')
                h = e_tag.get('height', '')
                w_attr = f" width='{w}'" if w else ""
                h_attr = f" height='{h}'" if h else ""
                
                # Trata imagens nativas do Firecast substituindo por um pixel transparente
                if url.startswith("res://"):
                    url = "data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs="
                
                linhas_html.append(f"    <img src='{url}'{w_attr}{h_attr} />")
            else:
                texto = e_tag.get('text', '')
                if not texto: continue
                
                # Escapa caracteres HTML e converte quebras de linha
                texto = html.escape(texto).replace('\n', '<br>')
                
                cor = e_tag.get('color')
                style = e_tag.get('style', '')
                size = e_tag.get('size')
                
                css = ""
                if cor: css += f"color: {converter_cor(cor)}; "
                if size: css += f"font-size: {size}px; "
                
                span = f"<span style='{css.strip()}'>{texto}</span>"
                if 'b' in style: span = f"<b>{span}</b>"
                if 'i' in style: span = f"<i>{span}</i>"
                
                linhas_html.append(f"    {span}")
                
        linhas_html.append('  </div>')
    return "\n".join(linhas_html)

def criar_arquivo_html(file_element, caminho_atual):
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
        caminho_completo_arquivo = os.path.join(caminho_atual, f"{nome_base_sanitizado}.html")
        print(f"  > Gerando arquivo HTML unificado para Multiabas: '{caminho_completo_arquivo}'")

        conteudo_total_abas = []

        for item_element in abas_element.findall('item'):
            nome_aba_original = item_element.get('nome_aba')
            if not nome_aba_original: continue
            
            txt_element = item_element.find('txt')
            conteudo_html = extrair_conteudo_html(txt_element)
            
            # Adiciona o título da aba e seu conteúdo na lista
            conteudo_total_abas.append(f"<h3>Aba: {nome_aba_original}</h3>\n{conteudo_html}")
            
        # Junta todas as abas separadas por uma linha horizontal
        conteudo_final = "\n<hr>\n".join(conteudo_total_abas)
        
        html_final = HTML_TEMPLATE.format(titulo=nome_base_arquivo_original, conteudo=conteudo_final)
        
        with open(caminho_completo_arquivo, 'w', encoding='utf-8') as f:
            f.write(html_final)
            
    else:
        caminho_completo_arquivo = os.path.join(caminho_atual, f"{nome_base_sanitizado}.html")
        txt_element = ficha_element.find('txt')
        
        conteudo_html = extrair_conteudo_html(txt_element)
        html_final = HTML_TEMPLATE.format(titulo=nome_base_arquivo_original, conteudo=conteudo_html)
        
        with open(caminho_completo_arquivo, 'w', encoding='utf-8') as f:
            f.write(html_final)
        print(f"  > Escrevendo arquivo HTML: '{caminho_completo_arquivo}'")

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
            criar_arquivo_html(filho, caminho_pai)

def main():
    if len(sys.argv) < 2:
        print("Erro: Nenhum arquivo XML foi fornecido.")
        print(f"Uso: python {sys.argv[0]} <nome_do_arquivo.xml>")
        sys.exit(1)

    arquivo_xml = sys.argv[1]
    if not os.path.exists(arquivo_xml):
        print(f"Erro: O arquivo '{arquivo_xml}' não foi encontrado.")
        sys.exit(1)

    pasta_saida = os.path.splitext(os.path.basename(arquivo_xml))[0]
    os.makedirs(pasta_saida, exist_ok=True)
    print(f"Iniciando processamento de '{arquivo_xml}'.\nA saída HTML será gerada na pasta: '{pasta_saida}'")

    try:
        arvore = ET.parse(arquivo_xml)
        raiz = arvore.getroot()
        processar_elementos(raiz, pasta_saida)
        print("\nProcessamento HTML concluído com sucesso!")
    except ET.ParseError as e:
        print(f"Erro ao interpretar o arquivo XML: {e}")
    except Exception as e:
        print(f"Ocorreu um erro inesperado: {e}")

if __name__ == "__main__":
    main()