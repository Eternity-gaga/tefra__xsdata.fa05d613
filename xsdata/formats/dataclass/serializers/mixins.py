from typing import Any, Dict, Generator, List, Optional, TextIO, Tuple
from xml.etree.ElementTree import QName
from xml.sax.handler import ContentHandler

from xsdata.exceptions import XmlWriterError
from xsdata.formats.converter import converter
from xsdata.formats.dataclass.serializers.config import SerializerConfig
from xsdata.models.enums import DataType, Namespace, QNames
from xsdata.utils.constants import EMPTY_MAP
from xsdata.utils.namespaces import generate_prefix, prefix_exists, split_qname

XSI_NIL = (Namespace.XSI.uri, "nil")


class XmlWriterEvent:
    START = "start"
    ATTR = "attr"
    DATA = "data"
    END = "end"


class XmlWriter:
    """
    A consistency wrapper for sax content handlers.

    - Implements a custom sax-like event api with separate start
      element/attribute events.
    - Buffers events until all content has been received or a child
      element is starting in order to build the current element's
      namespace context correctly.
    - Prepares values for serialization.

    :param config: Configuration instance
    :param output: Output text stream
    :param ns_map: User defined namespace prefix-URI map
    """
    __slots__ = ('config', 'output', 'ns_map', 'handler', 'in_tail', 'tail',
        'attrs', 'ns_context', 'pending_tag', 'pending_prefixes')

    def __init__(self, config: SerializerConfig, output: TextIO, ns_map: Dict):
        self.config = config
        self.output = output
        self.ns_map = ns_map
        self.handler = ContentHandler()
        self.in_tail = False
        self.tail = None
        self.attrs = {}
        self.ns_context = []
        self.pending_tag = None
        self.pending_prefixes = []

    def write(self, events: Generator):
        for event in events:
            event_type, *args = event
            if event_type == XmlWriterEvent.START:
                self.start_tag(args[0])
            elif event_type == XmlWriterEvent.ATTR:
                self.add_attribute(args[0], args[1])
            elif event_type == XmlWriterEvent.DATA:
                self.set_data(args[0])
            elif event_type == XmlWriterEvent.END:
                self.end_tag(args[0])

    def start_document(self):
        self.handler.startDocument()

    def start_tag(self, qname: str):
        self.flush_start()
        self.ns_context.append({})
        self.pending_tag = qname
        self.attrs = {}

    def add_attribute(self, key: str, value: Any, check_pending: bool = True):
        if check_pending and self.pending_tag is None:
            raise XmlWriterError("No element is pending start")

        if self.is_xsi_type(key, value):
            value = QName(value).text
        else:
            value = self.encode_data(value)

        self.attrs[key] = value

    def add_namespace(self, uri: Optional[str]):
        if not uri or uri in self.ns_context[-1].values():
            return

        prefix = prefix_exists(uri, self.ns_map)
        if prefix is None:
            prefix = generate_prefix(uri, self.ns_map)

        self.ns_context[-1][prefix] = uri

    def set_data(self, data: Any):
        if self.in_tail:
            self.tail = self.encode_data(data)
        else:
            self.flush_start(False)
            encoded = self.encode_data(data)
            if encoded is not None:
                self.handler.characters(encoded)
                self.in_tail = True

    def end_tag(self, qname: str):
        self.flush_start()
        if self.tail is not None:
            self.handler.characters(self.tail)
            self.tail = None
        self.handler.endElement(qname)
        self.start_namespaces()
        self.ns_context.pop()
        self.in_tail = False

    def flush_start(self, is_nil: bool = True):
        if self.pending_tag is None:
            return

        if not is_nil and XSI_NIL in self.attrs:
            self.attrs.pop(XSI_NIL)

        self.reset_default_namespace()
        self.start_namespaces()
        self.handler.startElement(self.pending_tag, self.attrs)
        self.pending_tag = None
        self.attrs = {}

    def start_namespaces(self):
        if not self.ns_context:
            return

        current = self.ns_context[-1]
        for prefix, uri in current.items():
            self.handler.startPrefixMapping(prefix, uri)
            self.pending_prefixes.append(prefix)

    def reset_default_namespace(self):
        if not self.ns_context or "" not in self.ns_context[-1]:
            return

        if ":" not in self.pending_tag:
            self.ns_context[-1].pop("")

    @classmethod
    def is_xsi_type(cls, key: str, value: Any) -> bool:
        return key == QNames.XSI_TYPE and isinstance(value, QName)

    def encode_data(self, data: Any) -> Optional[str]:
        if data is None:
            return None

        if isinstance(data, str):
            return data

        if isinstance(data, DataType):
            return data.encode()

        return converter.serialize(data)
