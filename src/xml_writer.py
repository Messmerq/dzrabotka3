"""Serialize evaluated values as a structured XML document."""
from decimal import Decimal
from xml.etree import ElementTree as element_tree

from language import TranslationError, format_value


def add_value(parent, value):
    """Append a typed value, recursively serializing nested arrays."""
    if isinstance(value, list):
        node = element_tree.SubElement(parent, 'array')
        for item in value:
            add_value(element_tree.SubElement(node, 'item'), item)
    elif isinstance(value, Decimal):
        element_tree.SubElement(parent, 'number').text = format_value(value)
    elif isinstance(value, str):
        element_tree.SubElement(parent, 'string').text = value
    else:
        raise TranslationError('неподдерживаемый тип значения')


def render_xml(statements):
    """Produce UTF-8 XML containing constants and standalone values."""
    root = element_tree.Element('config')
    for kind, name, value in statements:
        node = element_tree.SubElement(root, kind)
        if name is not None:
            node.set('name', name)
        add_value(node, value)
    element_tree.indent(root, space='  ')
    xml = element_tree.tostring(root, encoding='unicode',
                                xml_declaration=True)
    return xml + '\n'
