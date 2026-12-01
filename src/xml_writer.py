"""Serialize evaluated values as a structured XML document."""
from decimal import Decimal
from xml.etree import ElementTree as ET

from language import TranslationError, format_value


def add_value(parent, value):
    """Append a typed value, recursively serializing nested arrays."""
    if isinstance(value, list):
        node = ET.SubElement(parent, 'array')
        for item in value:
            add_value(ET.SubElement(node, 'item'), item)
    elif isinstance(value, Decimal):
        ET.SubElement(parent, 'number').text = format_value(value)
    elif isinstance(value, str):
        ET.SubElement(parent, 'string').text = value
    else:
        raise TranslationError('неподдерживаемый тип значения')


def render_xml(statements):
    """Produce UTF-8 XML containing constants and standalone values."""
    root = ET.Element('config')
    for kind, name, value in statements:
        node = ET.SubElement(root, kind)
        if name is not None:
            node.set('name', name)
        add_value(node, value)
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='unicode', xml_declaration=True) + '\n'
