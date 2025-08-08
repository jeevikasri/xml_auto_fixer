from lxml import etree

def auto_close_unclosed_tags(xml_text):
    if "<" not in xml_text:
        return ""
    cleaned = xml_text[xml_text.index("<"):]
    return cleaned

def load_xml(xml_path):
    with open(xml_path, 'r', encoding='utf-8') as f:
        raw = f.read()

    cleaned = auto_close_unclosed_tags(raw)
    parser = etree.XMLParser(recover=True, huge_tree=True)
    tree = etree.fromstring(cleaned.encode('utf-8'), parser)
    return etree.ElementTree(tree), tree
