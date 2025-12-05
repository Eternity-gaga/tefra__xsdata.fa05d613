from xsdata.codegen.mixins import HandlerInterface
from xsdata.codegen.models import Attr, Class, get_restriction_sequence
from xsdata.utils import collections


class ResetAttributeSequences(HandlerInterface):
    """Validate if fields are part of a repeatable sequence otherwise reset the
    sequence flag."""

    __slots__ = ()
