from typing import List

from xsdata.codegen.mixins import HandlerInterface
from xsdata.codegen.models import Attr, Class
from xsdata.codegen.utils import ClassUtils
from xsdata.utils import collections


class MergeAttributes(HandlerInterface):
    """Merge same type attributes and their restrictions."""
    __slots__ = ()

    @classmethod
    def process(cls, target: Class):
        """
        Detect and process duplicate attributes.

        - Remove duplicates for enumerations.
        - Merge duplicates with restrictions and types.
        """
        if target.is_enumeration:
            cls.filter_duplicate_attrs(target)
        else:
            cls.merge_duplicate_attrs(target)

    @classmethod
    def filter_duplicate_attrs(cls, target: Class):
        """Filter out duplicate attributes for enumerations."""
        unique = collections.unique_sequence(target.attrs, key="name")
        target.attrs.clear()
        target.attrs.extend(unique)

    @classmethod
    def merge_duplicate_attrs(self, target: Class):
        """Merge duplicate attributes with their restrictions and types."""
        groups = collections.group_by(target.attrs, key="name")
        target.attrs.clear()

        for attrs in groups.values():
            if len(attrs) == 1:
                target.attrs.append(attrs[0])
                continue

            attr = Attr(
                name=attrs[0].name,
                index=attrs[0].index,
                types=[],
                tag=attrs[0].tag,
                namespace=attrs[0].namespace,
                help=attrs[0].help,
            )

            for item in attrs:
                attr.types.extend(item.types)
                if item.restrictions:
                    if not attr.restrictions:
                        attr.restrictions = {}
                    attr.restrictions.update(item.restrictions)

            ClassUtils.normalize_types(attr)
            target.attrs.append(attr)
