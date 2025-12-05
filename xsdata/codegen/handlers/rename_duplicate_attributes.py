from xsdata.codegen.mixins import HandlerInterface
from xsdata.codegen.models import Attr, Class
from xsdata.codegen.utils import ClassUtils
from xsdata.utils.collections import group_by
from xsdata.utils.constants import DEFAULT_ATTR_NAME


def attr_group_name(x: Attr) -> str:
    return x.slug or DEFAULT_ATTR_NAME


class RenameDuplicateAttributes(HandlerInterface):
    """Resolve attribute name conflicts defined in the class."""
    __slots__ = ()

    def process(self, target: Class):
        """Sanitize duplicate attribute names that might exist by applying to
        rename strategies."""
        groups = group_by(target.attrs, attr_group_name)
        
        for name, group in groups.items():
            if len(group) > 1:
                for index, attr in enumerate(group[1:], 1):
                    new_name = f"{name}_{index}"
                    attr.rename(new_name)
