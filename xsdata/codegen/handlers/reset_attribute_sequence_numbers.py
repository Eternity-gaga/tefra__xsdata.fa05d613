from collections import defaultdict

from xsdata.codegen.mixins import RelativeHandlerInterface
from xsdata.codegen.models import Class


class ResetAttributeSequenceNumbers(RelativeHandlerInterface):
    """
    Reset attributes sequence numbers.

    Until now all sequence numbers point to the id of sequence class!!!
    """
    __slots__ = ()

    def process(self, target: Class):
        """Process the target class and reset all attribute sequence numbers."""
        used_numbers = set()
        for attr in target.attrs:
            if attr.sequence is not None:
                used_numbers.add(attr.sequence)

        next_seq = 1
        for attr in target.attrs:
            if attr.sequence is not None:
                while next_seq in used_numbers:
                    next_seq += 1
                attr.sequence = next_seq
                next_seq += 1

    def find_next_sequence_number(self, target: Class) -> int:
        """Find the next available sequence number for the target class."""
        used_numbers = {attr.sequence for attr in target.attrs if attr.sequence is not None}
        next_seq = 1
        while next_seq in used_numbers:
            next_seq += 1
        return next_seq
