import sys
import os
import xml.etree.ElementTree as ET
import json
import copy

class NdbCounter:
    """Classe para gerenciar o ID autoincremental das tags __ndb__"""
    def __init__(self, start_id=1):
        self.current_id = start_id

    def get_next(self):
        val = self.current_id
        self.current_id += 1
        return str(val)

def extract_element_data(e_node):
    """Extrai os dados de uma tag <e> ignorando o __ndb__ interno."""
    data = {}
    
    for attr, val in e_node.attrib.items():
        data[attr] = val
        
    if data.get("ctype") == "imageURL":
        data["type"] = "image"
    else:
        data["type"] = "text"
        
    return data

def xml_to_json(xml_file_path, json_file_path):
    """Converte o XML da mesa para um JSON limpo e amigável para IA."""
    tree = ET.parse(xml_file_path)
    root = tree.getroot()
    
    def process_node(node):
        result = {"tag": node.tag}
        
        if node.attrib:
            result["attributes"] = {k: v for k, v in node.attrib.items() if not k.startswith("t_")}
            
        children = []
        for child in node:
            if child.tag == "__ndb__":
                continue
                
            if child.tag == "e":
                children.append(extract_element_data(child))
            elif child.tag == "txt":
                txt_content = []
                for p in child.findall("p"):
                    p_data = {"tag": "p", "elements": []}
                    if "align" in p.attrib:
                        p_data["align"] = p.attrib["align"]
                    for e in p.findall("e"):
                        p_data["elements"].append(extract_element_data(e))
                    txt_content.append(p_data)
                result["conteudo"] = txt_content
            else:
                children.append(process_node(child))
                
        if children and node.tag != "txt":
            result["children"] = children
            
        return result

    json_data = process_node(root)
    
    with open(json_file_path, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
    print(f"[Sucesso] Convertido de XML para JSON: {json_file_path}")

def json_to_xml(json_file_path, xml_file_path):
    """Reconstrói o XML a partir do JSON, gerando os IDs do __ndb__."""
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    ndb_counter = NdbCounter(start_id=1)
    
    def add_ndb(parent_element, extras=None):
        ndb_attrs = {"id": ndb_counter.get_next(), "t_i": "6", "t_t": "S"}
        if extras:
            ndb_attrs.update(extras)
        ET.SubElement(parent_element, "__ndb__", attrib=ndb_attrs)

    def build_node(parent, json_node):
        tag = json_node.get("tag")
        if not tag: return
        
        element = ET.SubElement(parent, tag)
        if "attributes" in json_node:
            for k, v in json_node["attributes"].items():
                element.set(k, str(v))
                
        if "conteudo" in json_node:
            txt_element = ET.SubElement(element, "txt")
            i_counter = 0
            for p_data in json_node["conteudo"]:
                p_attr = {"i": str(i_counter), "t": "t"}
                if "align" in p_data:
                    p_attr["align"] = p_data["align"]
                    
                p_element = ET.SubElement(txt_element, "p", attrib=p_attr)
                
                e_counter = 0
                for e_data in p_data.get("elements", []):
                    e_attr = copy.deepcopy(e_data)
                    e_attr.pop("type", None) 
                    e_attr["i"] = str(e_counter)
                    
                    e_element = ET.SubElement(p_element, "e", attrib=e_attr)
                    
                    ndb_extras = {}
                    if e_data.get("type") == "image":
                        ndb_extras = {"t_ctype": "S", "t_height": "I", "t_url": "S", "t_width": "I"}
                    else:
                        ndb_extras = {"t_color": "S", "t_family": "S", "t_size": "I", "t_text": "S"}
                        if "style" in e_attr: ndb_extras["t_style"] = "S"
                        
                    add_ndb(e_element, ndb_extras)
                    e_counter += 1
                
                p_ndb_extras = {"t_align": "S"} if "align" in p_data else {}
                add_ndb(p_element, p_ndb_extras)
                i_counter += 1
                
            add_ndb(txt_element)
            
        if "children" in json_node:
            for child in json_node["children"]:
                build_node(element, child)
                
        ndb_extras = {}
        if tag == "item": ndb_extras = {"t_nome_aba": "S"}
        elif tag == "ficha": ndb_extras = {"t_backgroundColor": "S", "t_fontColor": "S", "t_fontSize": "6", "t_global": "B"}
        elif tag == "file": ndb_extras = {"t_dataType": "S", "t_nome": "S"}
        elif tag == "dir": ndb_extras = {"t_nome": "S"}
        
        if tag not in ["database", "abas"]:
            add_ndb(element, ndb_extras)

    root = ET.Element(data["tag"])
    if "children" in data:
        for child in data["children"]:
            build_node(root, child)

    tree = ET.ElementTree(root)
    with open(xml_file_path, "wb") as f:
        f.write(b'<?xml version="1.0" encoding="UTF-8"?>\n')
        tree.write(f, encoding="utf-8")
        
    print(f"[Sucesso] Convertido de JSON para XML: {xml_file_path}")

# ==========================================
# LÓGICA DE EXECUÇÃO VIA TERMINAL (CLI)
# ==========================================
if __name__ == "__main__":
    # Verifica se o usuário passou um arquivo como parâmetro
    if len(sys.argv) < 2:
        print("Uso incorreto.")
        print("Digite: python converter.py <caminho_do_arquivo>")
        sys.exit(1)

    input_filepath = sys.argv[1]

    # Verifica se o arquivo realmente existe
    if not os.path.exists(input_filepath):
        print(f"[Erro] O arquivo '{input_filepath}' não foi encontrado.")
        sys.exit(1)

    # Separa o nome do arquivo da extensão
    base_name, extension = os.path.splitext(input_filepath)
    extension = extension.lower()

    if extension == ".xml":
        # Se for XML, o destino será o mesmo nome com a extensão .json
        output_filepath = base_name + ".json"
        print(f"Identificado arquivo XML. Iniciando extração para JSON...")
        xml_to_json(input_filepath, output_filepath)
        
    elif extension == ".json":
        # Se for JSON, o destino será o mesmo nome com a extensão .xml
        output_filepath = base_name + ".xml"
        print(f"Identificado arquivo JSON. Iniciando reconstrução para XML...")
        json_to_xml(input_filepath, output_filepath)
        
    else:
        print(f"[Erro] Formato '{extension}' não suportado.")
        print("O arquivo deve terminar em '.xml' ou '.json'.")
        sys.exit(1)