from dataclasses import dataclass
from typing import Any, List, Optional

from xsdata.codegen.parsers.schema import SchemaParser
from xsdata.formats.bindings import T
from xsdata.formats.dataclass.parsers.bases import Parsed
from xsdata.formats.dataclass.parsers.mixins import XmlNode
from xsdata.models import wsdl


@dataclass
class DefinitionsParser(SchemaParser):
    """A simple parser to convert a wsdl to an easy to handle data structure
    based on dataclasses."""

    def end(self, queue: List[XmlNode], objects: List[Parsed], qname: str,
        text: Optional[str], tail: Optional[str]) -> Any:
        """Override parent method to set element location."""
        result = super().end(queue, objects, qname, text, tail)
        if isinstance(result, wsdl.Definitions):
            result.location = self.location
        return result

    def end_import(self, obj: T):
        """Process a WSDL import element."""
        if isinstance(obj, wsdl.Import):
            if obj.location:
                self.process_import(obj.location)
