import shlex
import subprocess
from typing import TYPE_CHECKING, Any, Dict, List, Tuple

from docutils import nodes
from docutils.nodes import Element, Node
from docutils.parsers.rst import directives  # type: ignore
from sphinx.directives.code import container_wrapper
from sphinx.locale import __
from sphinx.util import logging, parselinenos
from sphinx.util.docutils import SphinxDirective
from sphinx.util.typing import OptionSpec

if TYPE_CHECKING:
    from sphinx.application import Sphinx

logger = logging.getLogger(__name__)


class CLI(SphinxDirective):
    has_content = False
    required_arguments = 1
    optional_arguments = 0
    final_argument_whitespace = True
    option_spec: OptionSpec = {
        "force": directives.flag,
        "language": directives.unchanged_required,
        "lines": directives.unchanged_required,
        "caption": directives.unchanged,
        "class": directives.class_option,
        "name": directives.unchanged,
    }

    def run(self) -> List[Node]:
        """Execute a command and display its output in a code block."""
        text = self.execute()
        location = (self.env.docname, self.lineno)
        text = self.lines_filter(text, location)

        node = nodes.literal_block(text, text)
        node['language'] = self.options.get('language', 'text')
        node['force'] = 'force' in self.options
        if 'caption' in self.options:
            node = container_wrapper(self, node, self.options['caption'])

        self.add_name(node)
        if 'class' in self.options:
            node['classes'].extend(self.options['class'])

        return [node]

    def execute(self) -> str:
        args = shlex.split(self.arguments[0])
        out, err = subprocess.Popen(
            args,
            shell=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        ).communicate()
        return out.decode()

    def lines_filter(self, text: str, location: Tuple[str, int] = None) -> str:
        linespec = self.options.get("lines")
        if linespec:
            lines = text.splitlines(True)
            linelist = parselinenos(linespec, len(lines))
            if any(i >= len(lines) for i in linelist):
                logger.warning(
                    __("line number spec is out of range(1-%d): %r")
                    % (len(lines), linespec),
                    location=location,
                )

            text = "".join(lines[n] for n in linelist if n < len(lines))

        return text


def setup(app: "Sphinx") -> Dict[str, Any]:
    directives.register_directive("cli", CLI)

    return {
        "version": "builtin",
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
