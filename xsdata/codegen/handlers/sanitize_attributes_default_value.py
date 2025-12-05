from xsdata.codegen.mixins import RelativeHandlerInterface
from xsdata.codegen.models import Attr, AttrType, Class
from xsdata.formats.converter import converter
from xsdata.logger import logger
from xsdata.models.enums import DataType


class SanitizeAttributesDefaultValue(RelativeHandlerInterface):
    """
    Sanitize attributes default values.

    Cases:
        1. Ignore enumerations.
        2. List fields can not have a default value
        3. Optional choice/sequence fields can not have a default value
        4. xsi:type fields are ignored, mark them as optional
        5. Convert string literal default value for enum fields.
    """
    __slots__ = ()

    def process(self, target: Class):
        """Process all attributes of the target class to sanitize their default values."""
        for attr in target.attrs:
            self.process_attribute(target, attr)

    def process_attribute(self, target: Class, attr: Attr):
        """Process a single attribute to sanitize its default value."""
        if self.should_reset_default(attr):
            attr.default = None
            if self.should_reset_required(attr):
                attr.restrictions.min_occurs = 0

        if attr.default is not None:
            if not self.is_valid_native_value(target, attr):
                attr.default = None
            elif self.is_valid_enum_type(target, attr):
                self.process_types(target, attr)

    def process_types(self, target: Class, attr: Attr):
        """Process attribute types to handle enum default values."""
        for attr_type in attr.types:
            if attr_type.datatype == DataType.ENUM:
                if self.is_valid_external_value(target, attr):
                    attr.default = f"@enum@{attr_type.qname}::{attr.default}"
            elif not attr_type.native and self.is_valid_inner_type(target, attr, attr_type):
                type_class = self.find_type(target, attr_type)
                if type_class is not None:
                    attr.default = f"@class@{attr_type.qname}::{attr.default}"

    def is_valid_external_value(self, target: Class, attr: Attr) -> bool:
        """Return whether the default value of the given attr can be mapped to
        user defined type like an enumeration or an inner complex content class."""
        if attr.default is None:
            return False

        for attr_type in attr.types:
            if attr_type.datatype == DataType.ENUM:
                return True
            if not attr_type.native and self.find_type(target, attr_type) is not None:
                return True
        return False

    def find_type(self, target: Class, attr_type: AttrType) -> Class:
        """Find and return the class corresponding to the attribute type."""
        if attr_type.native or attr_type.datatype == DataType.ENUM:
            return None
        return self.container.find(attr_type.qname)

    @classmethod
    def is_valid_inner_type(cls, source: Class, attr: Attr, attr_type: AttrType) -> bool:
        """Return whether the inner class can inherit the attr default value and swap them as well."""
        return attr.default is not None and not attr_type.native

    @classmethod
    def is_valid_enum_type(cls, source: Class, attr: Attr) -> bool:
        """
        Convert string literal default values to enumeration members placeholders and return result.
        """
        if attr.default is None:
            return False
        return any(attr_type.datatype == DataType.ENUM for attr_type in attr.types)

    @classmethod
    def is_valid_native_value(cls, target: Class, attr: Attr) -> bool:
        """
        Return whether the default value of the given attribute can be converted successfully to and from xml.
        """
        if attr.default is None:
            return False

        if attr.is_list:
            return False

        if any(not attr_type.native for attr_type in attr.types):
            return True

        try:
            for attr_type in attr.types:
                if attr_type.native:
                    converted = converter.deserialize(attr.default, attr_type.qname)
                    reserialized = converter.serialize(converted, attr_type.qname)
                    if reserialized != attr.default:
                        return False
            return True
        except (ValueError, TypeError):
            return False

    @classmethod
    def should_reset_required(cls, attr: Attr) -> bool:
        """
        Return whether the min occurrences for the attr needs to be reset.
        """
        return attr.is_xsi_type or (attr.is_choice and attr.restrictions.min_occurs == 1)

    @classmethod
    def should_reset_default(cls, attr: Attr) -> bool:
        """
        Return whether we should unset the default value of the attribute.
        """
        return (attr.default is None or 
                attr.is_xsi_type or 
                attr.is_choice or 
                attr.is_list or 
                attr.restrictions.min_occurs == 0)

    @classmethod
    def reset_attribute_types(cls, attr: Attr):
        """Reset attribute types if needed."""
        if attr.is_xsi_type:
            attr.restrictions.min_occurs = 0
